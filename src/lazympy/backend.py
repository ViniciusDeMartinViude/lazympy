"""Explicit, serialized mpremote operations."""
import hashlib
import os
import subprocess
import sys
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock

from serial.tools import list_ports

from .comparison import text_diff
from .device import GC_CODE, METRICS_CODE, parse_metrics
from .editor import LIMIT
from .execution import execute_script
from .filesystem import remote_entries
from .mutations import remote_mutation_code


def discover():
    return sorted(
        ((p.device, p.description) for p in list_ports.comports()),
        key=lambda item: item[0],
    )


class Backend:
    def __init__(self):
        self._lock = RLock()

    def _run(self, port: str, *args: str, timeout=20) -> str:
        if not port or port.startswith("-"):
            raise ValueError("Select a valid serial port.")
        command = [sys.executable, "-m", "mpremote", "connect", port, "resume", *args]
        with self._lock:
            result = subprocess.run(
                command, capture_output=True, text=True, errors="replace", timeout=timeout,
                check=False,
            )
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "mpremote failed")
        return result.stdout

    def repl(self, port: str) -> int:
        """Hand the real terminal to mpremote for an exclusive REPL session."""
        if not port or port.startswith("-"):
            raise ValueError("Select a valid serial port.")
        command = [sys.executable, "-m", "mpremote", "connect", port, "resume", "repl"]
        with self._lock:
            result = subprocess.run(command, check=False)
        return result.returncode

    def run_script(self, port, data, stop=None, output=None):
        with self._lock:
            return execute_script(port, data, stop, output)

    def plugin_command(self, port, code):
        return self._run(port, "exec", f"exec({code!r})", timeout=30)

    def device_operation(self, port, operation):
        if operation == "metrics":
            return parse_metrics(self._run(port, "exec", f"exec({METRICS_CODE!r})", timeout=30))
        if operation == "gc":
            return self._run(port, "exec", f"exec({GC_CODE!r})", timeout=30)
        if operation == "memory":
            return self._run(port, "exec", "import micropython; micropython.mem_info()")
        if operation == "storage":
            return self._run(port, "exec", "import os; print(os.statvfs('/'))")
        if operation in ("soft", "hard"):
            command = "soft-reset" if operation == "soft" else "reset"
            try:
                self._run(port, command, timeout=20)
            except (RuntimeError, subprocess.TimeoutExpired, OSError) as exc:
                raise RuntimeError(
                    "Reset outcome unknown. Inspect the device before refreshing."
                ) from exc
            return "Reset command returned. Verify safe device state before refreshing."
        raise ValueError("Unknown device operation.")

    def info(self, port: str) -> str:
        return self._run(
            port, "exec",
            "import sys, os, gc; print(sys.implementation); print(os.uname()); "
            "print('Free RAM:', gc.mem_free())",
        )

    def files(self, port: str) -> str:
        return self._run(port, "fs", "ls", "/")

    def directory(self, port: str, path: str):
        code = (
            "import os, ujson; "
            f"print('LAZYMPY:' + ujson.dumps(["
            f"(e[0], e[1], os.stat({path!r}.rstrip('/') + '/' + e[0])[6]) "
            f"for e in os.ilistdir({path!r})]))"
        )
        return remote_entries(self._run(port, "exec", code))

    def preview(self, port: str, path: str):
        code = (
            "import ubinascii; "
            f"f=open({path!r}, 'rb'); "
            "data=f.read(8193); f.close(); "
            "print('LAZYMPY:' + ubinascii.hexlify(data).decode())"
        )
        output = self._run(port, "exec", code)
        for line in reversed(output.splitlines()):
            if line.startswith("LAZYMPY:"):
                return bytes.fromhex(line.removeprefix("LAZYMPY:"))
        raise ValueError("Remote preview response missing.")


    def upload(self, port, source, destination):
        # Stage on both hosts; verify bytes before publishing the final remote name.
        source = Path(source)
        if not source.is_file():
            raise ValueError("Source is not a regular file.")
        stage = destination + ".lazympy-" + uuid.uuid4().hex
        with self._lock, TemporaryDirectory() as directory:
            snapshot = Path(directory) / "source.bin"
            snapshot.write_bytes(source.read_bytes())
            expected = file_hash(snapshot)
            check = Path(directory) / "verify.bin"
            self._ensure_missing(port, destination)
            self._run(port, "fs", "cp", str(snapshot), ":" + stage, timeout=120)
            self._run(port, "fs", "cp", ":" + stage, str(check), timeout=120)
            if file_hash(check) != expected:
                raise RuntimeError(f"Verification failed; staged file retained: {stage}")
            code = (
                "import os\n"
                f"if {destination.rsplit('/', 1)[1]!r} in "
                f"os.listdir({destination.rsplit('/', 1)[0] or '/'!r}):\n"
                " raise OSError('Destination exists')\n"
                f"os.rename({stage!r}, {destination!r})"
            )
            self._run(port, "exec", code)
        return f"Upload verified: {destination} | SHA256 {expected}"

    def _ensure_missing(self, port, path):
        parent, name = path.rsplit("/", 1)
        if any(entry.name.casefold() == name.casefold()
               for entry in self.directory(port, parent or "/")):
            raise ValueError("Destination exists. Overwrite is disabled.")

    def download(self, port, source, destination):
        destination = Path(destination)
        if destination.exists() or destination.is_symlink():
            raise ValueError("Destination exists. Overwrite is disabled.")
        with self._lock, TemporaryDirectory(dir=destination.parent) as directory:
            first = Path(directory) / "first.bin"
            second = Path(directory) / "second.bin"
            self._run(port, "fs", "cp", ":" + source, str(first), timeout=120)
            self._run(port, "fs", "cp", ":" + source, str(second), timeout=120)
            expected = file_hash(first)
            if file_hash(second) != expected:
                raise RuntimeError("Download verification failed; destination unchanged.")
            # Atomic, no-replace publication on the same filesystem.
            os.link(first, destination)
        return f"Download verified: {destination} | SHA256 {expected}"

    def editor_read(self, port, path):
        with self._lock, TemporaryDirectory() as directory:
            copy = Path(directory) / "editor.bin"
            self._run(port, "fs", "cp", ":" + path, str(copy), timeout=120)
            with copy.open("rb") as stream:
                return stream.read(LIMIT + 1)

    def compare_file(self, port, local, remote, show_diff=False):
        # Temporary host-only copy avoids requiring hashlib on older firmware.
        local = Path(local)
        if local.is_symlink() or not local.is_file():
            raise ValueError("Select a regular local file.")
        with self._lock, TemporaryDirectory() as directory:
            copy = Path(directory) / "remote.bin"
            self._run(port, "fs", "cp", ":" + remote, str(copy), timeout=120)
            state = "=" if file_hash(local) == file_hash(copy) else "!"
            report = f"SHA-256 comparison: {local.name} | {state}"
            if show_diff:
                limit = 65536
                if max(local.stat().st_size, copy.stat().st_size) > limit:
                    raise ValueError("Text diff limited to 64 KiB per file.")
                report += "\n" + text_diff(local.read_bytes(), copy.read_bytes())
            return state, report

    def mutate(self, port, operation, parent, name, value):
        code = remote_mutation_code(operation, parent, name, value)
        # Send a single physical line to the raw REPL; retain device-side guards.
        with self._lock:
            try:
                return self._run(port, "exec", f"exec({code!r})", timeout=60)
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError(
                    f"Remote {operation} timed out after 60 seconds. Outcome unknown; "
                    "refresh the remote directory before attempting another modification."
                ) from exc


def file_hash(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()
