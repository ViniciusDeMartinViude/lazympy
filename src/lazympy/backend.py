"""Explicit, serialized mpremote operations."""
import subprocess
import sys
from threading import Lock

from .filesystem import remote_entries

from serial.tools import list_ports


def discover():
    return sorted(
        ((p.device, p.description) for p in list_ports.comports()),
        key=lambda item: item[0],
    )


class Backend:
    def __init__(self):
        self._lock = Lock()

    def _run(self, port: str, *args: str) -> str:
        if not port or port.startswith("-"):
            raise ValueError("Select a valid serial port.")
        command = [sys.executable, "-m", "mpremote", "connect", port, "resume", *args]
        with self._lock:
            result = subprocess.run(
                command, capture_output=True, text=True, errors="replace", timeout=20,
                check=False,
            )
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "mpremote failed")
        return result.stdout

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
