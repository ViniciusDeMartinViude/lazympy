"""Scrollable shortcut reference sourced from application bindings."""
from typing import ClassVar

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Label


class ShortcutScreen(ModalScreen):
    CSS = """
    ShortcutScreen { align: center middle; }
    #shortcut-reference { width: 65%; height: 85%; border: round $accent;
                          background: $surface; padding: 1 2; }
    #shortcut-reference Label { height: auto; }
    """
    BINDINGS: ClassVar = [("escape", "close", "Close"), ("f1", "close", "Close")]

    def __init__(self, bindings):
        super().__init__()
        self.shortcuts = bindings

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="shortcut-reference"):
            yield Label("ALL SHORTCUTS | Esc closes", markup=False)
            yield Label("Tab / arrows / Enter   Navigate and select", markup=False)
            for key, _, description in self.shortcuts:
                yield Label(f"{key.upper():<12} {description}", markup=False)

    def on_mount(self):
        self.query_one(VerticalScroll).focus()

    def action_close(self):
        self.dismiss()
