"""Exclusive native script execution with an immutable host snapshot."""
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from typing import ClassVar

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Label

from .editor import decode_text, read_local
from .mutations import PROTECTED


def script_snapshot(path):
    path = Path(path)
    if path.suffix.lower() != ".py" or path.name.casefold() in PROTECTED:
        raise ValueError("Select a non-protected Python script.")
    data = read_local(path)
    decode_text(data)
    return data


@dataclass(frozen=True)
class ExecutionResult:
    returncode: int | None
    elapsed: float
    interrupted: bool = False


def execute_script(port, data):
    if not port or port.startswith("-"):
        raise ValueError("Select a valid serial port.")
    decode_text(data)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "script.py"
        path.write_bytes(data)
        command = [sys.executable, "-m", "mpremote", "connect", port,
                   "resume", "run", str(path)]
        started = monotonic()
        try:
            result = subprocess.run(command, check=False)
        except KeyboardInterrupt:
            return ExecutionResult(None, monotonic() - started, True)
        return ExecutionResult(result.returncode, monotonic() - started)


class RunConfirmation(ModalScreen):
    CSS = """
    RunConfirmation { align: center middle; }
    #run-confirm { width: 75%; max-width: 90; height: auto;
                   padding: 1 2; border: round $accent; background: $surface; }
    #run-confirm Label { height: auto; }
    #run-confirm Horizontal { height: auto; align-horizontal: right; }
    """
    BINDINGS: ClassVar = [("escape", "cancel", "Cancel")]

    def __init__(self, port, filename, digest):
        super().__init__()
        self.port = port
        self.filename = filename
        self.digest = digest

    def compose(self) -> ComposeResult:
        with Vertical(id="run-confirm"):
            yield Label(f"Run {self.filename} on {self.port}?", markup=False)
            yield Label(f"SHA256: {self.digest}", markup=False)
            yield Label(
                "Disconnect actuators or make the hardware safe. This script can move "
                "hardware, change files or reset the board. No script upload is performed.",
                markup=False,
            )
            yield Label("Live output in native terminal. Ctrl+C attempts interruption.",
                        markup=False)
            with Horizontal():
                yield Button("Cancel", id="cancel")
                yield Button("Run script", variant="warning", id="run-script")

    def on_mount(self):
        self.query_one("#cancel", Button).focus()

    def action_cancel(self):
        self.dismiss(False)

    def on_button_pressed(self, event: Button.Pressed):
        self.dismiss(event.button.id == "run-script")
