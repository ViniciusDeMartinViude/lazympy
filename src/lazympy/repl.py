"""Explicit consent before opening an interactive serial console."""
from typing import ClassVar

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Label


class ReplConfirmation(ModalScreen):
    CSS = """
    ReplConfirmation { align: center middle; }
    #repl-confirm { width: 70%; max-width: 85; height: auto;
                    padding: 1 2; border: round $accent; background: $surface; }
    #repl-confirm Label { height: auto; }
    #repl-confirm Horizontal { height: auto; align-horizontal: right; }
    """
    BINDINGS: ClassVar = [("escape", "cancel", "Cancel")]

    def __init__(self, port):
        super().__init__()
        self.port = port

    def compose(self) -> ComposeResult:
        with Vertical(id="repl-confirm"):
            yield Label(f"Interactive REPL | {self.port}", markup=False)
            yield Label(
                "Put the hardware in a safe maintenance state. Serial attachment may "
                "interrupt firmware. REPL commands can bypass file protections and "
                "move actuators. LazyMPY requests no automatic reset.",
                markup=False,
            )
            yield Label("Ctrl-] exits mpremote. Ctrl+C interrupts device code.", markup=False)
            with Horizontal():
                yield Button("Cancel", id="cancel")
                yield Button("Open REPL", variant="warning", id="open-repl")

    def on_mount(self):
        self.query_one("#cancel", Button).focus()

    def action_cancel(self):
        self.dismiss(False)

    def on_button_pressed(self, event: Button.Pressed):
        self.dismiss(event.button.id == "open-repl")
