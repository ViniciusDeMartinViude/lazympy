"""Exclusive native script execution with an immutable host snapshot."""
import codecs
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from time import monotonic
from typing import ClassVar

from mpremote.transport import TransportError
from mpremote.transport_serial import SerialTransport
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
    confirmed: bool = True


def execute_script(port, data, stop=None, output=None):
    if not port or port.startswith("-"):
        raise ValueError("Select a valid serial port.")
    decode_text(data)
    stop = stop if stop is not None else Event()
    output = output if output is not None else lambda text: None
    started = monotonic()
    if stop.is_set():
        return ExecutionResult(None, 0, True, False)
    transport = None
    completed = False
    interrupted = False
    decoder = codecs.getincrementaldecoder("utf-8")("replace")
    try:
        transport = SerialTransport(port)
        transport.serial.timeout = 1
        transport.serial.write_timeout = 5
        transport.enter_raw_repl(soft_reset=False)
        if stop.is_set():
            transport.exit_raw_repl()
            return ExecutionResult(None, monotonic() - started, True, False)
        transport.exec_raw_no_follow(data)
        transport.serial.timeout = 0.1
        deadline = None
        eof = 0
        error = False
        pending = ""
        last_emit = monotonic()
        while eof < 2:
            if stop.is_set() and not interrupted:
                transport.serial.write(b"\x03")
                interrupted = True
                deadline = monotonic() + 5
            if deadline is not None and monotonic() >= deadline:
                break
            chunk = transport.serial.read(min(4096, transport.serial.in_waiting or 1))
            for part in chunk.split(b"\x04")[:-1]:
                if eof == 1 and part:
                    error = True
                pending += decoder.decode(part, final=True)
                decoder.reset()
                eof += 1
                if eof == 2:
                    break
            if eof < 2:
                tail = chunk.split(b"\x04")[-1]
                if eof == 1 and tail:
                    error = True
                pending += decoder.decode(tail)
            if pending and (len(pending) >= 4096 or monotonic() - last_emit >= 0.1 or eof == 2):
                output(pending)
                pending = ""
                last_emit = monotonic()
        if pending:
            output(pending)
        completed = eof == 2
        if completed:
            transport.exit_raw_repl()
        return ExecutionResult(
            (1 if error else 0) if completed else None,
            monotonic() - started, interrupted, completed,
        )
    except TransportError as exc:
        raise RuntimeError(f"Serial execution failed; device state unknown: {exc}") from exc
    finally:
        if transport is not None:
            transport.close()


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
            yield Label("Live output in LazyMPY. F8 or Ctrl+C requests interruption.",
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
