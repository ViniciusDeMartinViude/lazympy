"""Explicit, serialized mpremote operations."""
import subprocess
import sys
from threading import Lock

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
