"""Explicit confirmation for filesystem mutations."""
from typing import ClassVar

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label


class FileDialog(ModalScreen):
    CSS = """
    FileDialog { align: center middle; }
    #file-dialog { width: 70%; max-width: 90; height: auto;
                   padding: 1 2; border: round $accent; background: $surface; }
    #file-dialog Label { height: auto; }
    #file-dialog Horizontal { height: auto; align-horizontal: right; }
    """
    BINDINGS: ClassVar = [("escape", "cancel", "Cancel")]

    def __init__(self, operation, location, name):
        super().__init__()
        self.operation = operation
        self.location = location
        self.entry_name = name

    def compose(self) -> ComposeResult:
        with Vertical(id="file-dialog"):
            yield Label(f"{self.operation.upper()} | {self.location}", markup=False)
            if self.operation == "delete":
                yield Label(f"Permanently delete {self.entry_name}? Empty directories only.",
                            markup=False)
            else:
                yield Input(value=self.entry_name if self.operation == "rename" else "",
                            placeholder="New name", id="new-name")
            with Horizontal():
                yield Button("Cancel", id="cancel")
                yield Button("Confirm", variant="warning", id="confirm")

    def on_mount(self):
        self.query_one("#cancel", Button).focus()

    def action_cancel(self):
        self.dismiss(None)

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "cancel":
            self.dismiss(None)
        elif self.operation == "delete":
            self.dismiss("")
        else:
            self.dismiss(self.query_one(Input).value)
