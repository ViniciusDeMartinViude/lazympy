"""Bounded UTF-8 editor with guarded local publication."""
import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import ClassVar

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, TextArea

from .mutations import PROTECTED

LIMIT = 262144


def decode_text(data):
    if len(data) > LIMIT or b"\x00" in data:
        raise ValueError("Editor supports UTF-8 text up to 256 KiB.")
    return data.decode("utf-8")


def read_local(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Select a regular file.")
    with path.open("rb") as stream:
        return stream.read(LIMIT + 1)


def save_local(path, original, text):
    if path.name.casefold() in PROTECTED:
        raise ValueError("Protected file: editing disabled.")
    data = text.encode("utf-8")
    decode_text(data)
    if read_local(path) != original:
        raise ValueError("File changed outside the editor; save blocked.")
    mode = stat.S_IMODE(path.stat().st_mode)
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.chmod(mode)
        if read_local(path) != original:
            raise ValueError("File changed outside the editor; save blocked.")
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return data


class EditorScreen(ModalScreen):
    CSS = """
    EditorScreen { align: center middle; }
    #editor-panel { width: 100%; height: 100%; padding: 0 1; }
    #editor-title, #editor-message, #editor-keys { height: 1; }
    #editor-text { height: 1fr; }
    #editor-find { height: 3; }
    #editor-confirm { height: 3; display: none; }
    """
    BINDINGS: ClassVar = [
        Binding("ctrl+s", "save", "Save", priority=True),
        Binding("ctrl+f", "find", "Find", priority=True),
        Binding("escape", "close", "Close", priority=True),
    ]

    def __init__(self, filename, data, local_path=None):
        super().__init__()
        self.filename = filename
        self.original = data
        self.initial_text = decode_text(data).replace("\r\n", "\n").replace("\r", "\n")
        self.newline = "\r\n" if b"\r\n" in data and b"\n" not in data.replace(
            b"\r\n", b""
        ) else "\n"
        self.local_path = local_path
        self.read_only = local_path is None or Path(filename).name.casefold() in PROTECTED
        self.saved = False

    def compose(self) -> ComposeResult:
        language = "python" if self.filename.lower().endswith(".py") else None
        with Vertical(id="editor-panel"):
            yield Label(self.filename, id="editor-title", markup=False)
            yield TextArea(self.initial_text, language=language, show_line_numbers=True,
                           read_only=self.read_only, id="editor-text")
            yield Input(placeholder="Find text (Enter = next)", id="editor-find")
            with Horizontal(id="editor-confirm"):
                yield Button("Keep editing", id="keep")
                yield Button("Discard changes", id="discard", variant="warning")
            yield Label("", id="editor-message", markup=False)
            yield Label("Ctrl+S Save | Ctrl+F Find | Ctrl+Z Undo | Ctrl+Y Redo | Esc Close",
                        id="editor-keys", markup=False)

    def on_mount(self):
        self.query_one("#editor-find").display = False
        self.query_one("#editor-text").focus()
        self.update_title()

    def update_title(self):
        area = self.query_one(TextArea)
        state = "READ ONLY" if self.read_only else (
            "MODIFIED" if area.text != self.initial_text else "Saved"
        )
        self.query_one("#editor-title", Label).update(f"{self.filename} | {state}")

    def on_text_area_changed(self, event: TextArea.Changed):
        self.update_title()

    def message(self, value):
        self.query_one("#editor-message", Label).update(value)

    def action_save(self):
        if self.read_only:
            self.message("Read-only file. Use the file manager to download remote files.")
            return
        area = self.query_one(TextArea)
        if area.text == self.initial_text:
            self.message("No changes.")
            return
        try:
            self.original = save_local(
                self.local_path, self.original, area.text.replace("\n", self.newline)
            )
        except (OSError, ValueError) as exc:
            self.message(f"Save blocked: {exc}")
            return
        self.initial_text = area.text
        self.saved = True
        self.update_title()
        self.message("Saved locally.")

    def action_find(self):
        field = self.query_one("#editor-find", Input)
        field.display = True
        field.focus()

    def on_input_submitted(self, event: Input.Submitted):
        area = self.query_one(TextArea)
        needle = event.value
        if not needle:
            return
        row, col = area.cursor_location
        lines = area.text.split("\n")
        start = sum(len(line) + 1 for line in lines[:row]) + col
        found = area.text.find(needle, start + 1)
        if found < 0:
            found = area.text.find(needle)
        if found < 0:
            self.message("Not found.")
            return
        prefix = area.text[:found]
        area.move_cursor((prefix.count("\n"), len(prefix.rsplit("\n", 1)[-1])))
        self.message("Match found.")

    def action_close(self):
        field = self.query_one("#editor-find", Input)
        if field.display:
            field.display = False
            self.query_one(TextArea).focus()
            return
        if self.query_one(TextArea).text != self.initial_text:
            self.query_one("#editor-confirm").display = True
            self.query_one("#keep", Button).focus()
            self.message("Unsaved changes. Save or discard explicitly.")
        else:
            self.dismiss(self.saved)

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "discard":
            self.dismiss(self.saved)
        elif event.button.id == "keep":
            self.query_one("#editor-confirm").display = False
            self.query_one(TextArea).focus()
