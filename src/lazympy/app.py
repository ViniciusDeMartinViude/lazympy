"""Keyboard-driven local and remote filesystem browser."""
from pathlib import Path
from subprocess import SubprocessError
from typing import ClassVar

from rich.syntax import Syntax
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer, Header, Label, ListItem, ListView, RichLog

from .backend import Backend, discover
from .filesystem import Entry, local_entries, preview_text, remote_join


class LazyMPY(App):
    TITLE = "LazyMPY"
    CSS = """
    #devices { height: 7; border: round $accent; }
    #panes { height: 1fr; }
    #local-pane, #remote-pane { width: 1fr; border: round $primary; }
    #output { height: 40%; border: round $primary; }
    ListView { height: 1fr; }
    RichLog { height: 1fr; }
    Label { width: 1fr; }
    """
    BINDINGS: ClassVar = [
        ("r", "scan", "Rescan devices"),
        ("i", "inspect", "Device info"),
        ("f", "files", "Remote root"),
        ("l", "local_refresh", "Local refresh"),
        ("v", "preview", "Preview"),
        ("q", "quit", "Quit"),
    ]

    def __init__(self):
        super().__init__()
        self.backend = Backend()
        self.ports = []
        self.busy = False
        self.local_path = Path.cwd()
        self.remote_path = "/"
        self.remote_port = None
        self.local_items = []
        self.remote_items = []

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(id="devices"):
            yield Label("Serial devices")
            yield ListView(id="ports")
        with Horizontal(id="panes"):
            with Vertical(id="local-pane"):
                yield Label("Local", id="local-label", markup=False)
                yield ListView(id="local")
            with Vertical(id="remote-pane"):
                yield Label("Remote: press f to open", id="remote-label", markup=False)
                yield ListView(id="remote")
        with Vertical(id="output"):
            yield Label("Output / Preview")
            yield RichLog(id="log", markup=False, wrap=True)
        yield Footer()

    async def on_mount(self):
        self.log_message(
            "No automatic connection. Put hardware in a safe maintenance state "
            "before remote operations. Running firmware may be interrupted."
        )
        await self.action_local_refresh()
        await self.action_scan()

    def log_message(self, message):
        self.query_one(RichLog).write(message)

    async def _populate(self, selector, entries):
        view = self.query_one(selector, ListView)
        await view.clear()
        for entry in entries:
            size = "/" if entry.directory else f"  {entry.size} B"
            await view.append(ListItem(Label(entry.name + size, markup=False)))
        if entries:
            view.index = 0

    async def action_local_refresh(self):
        try:
            items = local_entries(self.local_path)
        except OSError as exc:
            self.log_message(f"Local error: {exc}")
            return
        self.local_items = [Entry("..", True), *items]
        self.query_one("#local-label", Label).update(str(self.local_path))
        await self._populate("#local", self.local_items)

    async def _clear_remote(self):
        self.remote_port = None
        self.remote_path = "/"
        self.remote_items = []
        self.query_one("#remote-label", Label).update("Remote: press f to open")
        await self.query_one("#remote", ListView).clear()

    async def action_scan(self):
        if self.busy:
            return
        await self._clear_remote()
        view = self.query_one("#ports", ListView)
        await view.clear()
        self.ports = discover()
        for port, description in self.ports:
            await view.append(ListItem(Label(f"{port} | {description}", markup=False)))
        if self.ports:
            view.index = 0
        view.focus()

    def _selected_port(self):
        index = self.query_one("#ports", ListView).index
        if index is not None and 0 <= index < len(self.ports):
            return self.ports[index][0]
        return None

    def action_inspect(self):
        self._start("info", self._selected_port())

    def action_files(self):
        self._start("directory", self._selected_port(), "/")

    def _start(self, operation, port, *args):
        if self.busy:
            self.log_message("Operation already in progress.")
            return
        if not port:
            self.log_message("Select a serial device first.")
            return
        self.busy = True
        self.log_message(f"{port}: {operation}")
        self.run_worker(lambda: self._execute(operation, port, args), thread=True)

    def _execute(self, operation, port, args):
        try:
            output = getattr(self.backend, operation)(port, *args)
        except (OSError, SubprocessError, RuntimeError, ValueError) as exc:
            self.call_from_thread(self._finish_error, str(exc))
        else:
            self.call_from_thread(self._finish, operation, port, args, output)

    def _finish_error(self, error):
        self.busy = False
        self.log_message(f"Error: {error}")

    async def _finish(self, operation, port, args, output):
        try:
            if operation == "directory":
                self.remote_port = port
                self.remote_path = args[0]
                self.remote_items = [Entry("..", True), *output]
                self.query_one("#remote-label", Label).update(f"{port}:{self.remote_path}")
                await self._populate("#remote", self.remote_items)
                self.query_one("#remote", ListView).focus()
                self.log_message("Remote directory loaded.")
            elif operation == "preview":
                self._show_preview(args[0], output)
            else:
                self.log_message(output)
        finally:
            self.busy = False

    def _show_preview(self, name, data):
        log = self.query_one(RichLog)
        log.clear()
        log.write(name)
        lexer = {".py": "python", ".json": "json", ".toml": "toml",
                 ".md": "markdown", ".yaml": "yaml", ".yml": "yaml"}
        log.write(Syntax(preview_text(data), lexer.get(Path(name).suffix, "text"),
                         line_numbers=True, word_wrap=True))
        if len(data) > 8192:
            log.write("[Preview limited to 8192 bytes]")

    async def on_list_view_selected(self, event: ListView.Selected):
        view = event.list_view
        if view.id == "ports" or self.busy:
            return
        items = self.local_items if view.id == "local" else self.remote_items
        index = view.index
        if index is None or not 0 <= index < len(items):
            return
        entry = items[index]
        if not entry.directory:
            self.action_preview()
        elif view.id == "local":
            old = self.local_path
            self.local_path = old.parent if entry.name == ".." else old / entry.name
            try:
                local_entries(self.local_path)
            except OSError as exc:
                self.local_path = old
                self.log_message(f"Local error: {exc}")
                return
            await self.action_local_refresh()
        elif view.id == "remote":
            self._start("directory", self.remote_port,
                        remote_join(self.remote_path, entry.name))

    def action_preview(self):
        view = self.focused
        if not isinstance(view, ListView) or view.id not in ("local", "remote"):
            self.log_message("Focus a file pane first.")
            return
        if self.busy:
            return
        items = self.local_items if view.id == "local" else self.remote_items
        index = view.index
        if index is None or not 0 <= index < len(items) or items[index].directory:
            return
        entry = items[index]
        if view.id == "remote":
            self._start("preview", self.remote_port, remote_join(self.remote_path, entry.name))
        else:
            try:
                with (self.local_path / entry.name).open("rb") as stream:
                    self._show_preview(entry.name, stream.read(8193))
            except OSError as exc:
                self.log_message(f"Local error: {exc}")

    def action_quit(self):
        if self.busy:
            self.log_message("Wait for the current command to finish.")
        else:
            self.exit()


def main():
    LazyMPY().run()
