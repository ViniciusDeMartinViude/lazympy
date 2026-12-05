"""Terminal interface for the first development increment."""
from subprocess import SubprocessError
from typing import ClassVar

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer, Header, Label, ListItem, ListView, RichLog

from .backend import Backend, discover


class LazyMPY(App):
    TITLE = "LazyMPY"
    CSS = """
    #devices { width: 35%; border: round $accent; }
    #output { width: 65%; border: round $primary; }
    ListView { height: 1fr; }
    RichLog { height: 1fr; }
    """
    BINDINGS: ClassVar = [
        ("r", "scan", "Rescan"),
        ("i", "inspect", "Device info"),
        ("f", "files", "Remote files"),
        ("q", "quit", "Quit"),
    ]

    def __init__(self):
        super().__init__()
        self.backend = Backend()
        self.ports = []
        self.busy = False

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal():
            with Vertical(id="devices"):
                yield Label("Serial devices")
                yield ListView(id="ports")
            with Vertical(id="output"):
                yield Label("Device output")
                yield RichLog(id="log", markup=False, wrap=True)
        yield Footer()

    async def on_mount(self):
        self.query_one(RichLog).write(
            "No automatic connection. Put hardware in a safe maintenance state "
            "before pressing i or f. Running firmware may be interrupted."
        )
        await self.action_scan()

    async def action_scan(self):
        if self.busy:
            return
        view = self.query_one(ListView)
        await view.clear()
        self.ports = discover()
        for port, description in self.ports:
            await view.append(ListItem(Label(f"{port} | {description}", markup=False)))
        if self.ports:
            view.index = 0
        view.focus()

    def action_inspect(self):
        self._start("info")

    def action_files(self):
        self._start("files")

    def _start(self, operation):
        log = self.query_one(RichLog)
        index = self.query_one(ListView).index
        if self.busy:
            log.write("Operation already in progress.")
            return
        if index is None or not 0 <= index < len(self.ports):
            log.write("Select a serial device first.")
            return
        self.busy = True
        port = self.ports[index][0]
        log.write(f"{port}: {operation}")
        self.run_worker(lambda: self._execute(operation, port), thread=True)

    def _execute(self, operation, port):
        try:
            output = getattr(self.backend, operation)(port)
        except (OSError, SubprocessError, RuntimeError, ValueError) as exc:
            output = f"Error: {exc}"
        self.call_from_thread(self._finish, output)

    def _finish(self, output):
        self.query_one(RichLog).write(output)
        self.busy = False

    def action_quit(self):
        if self.busy:
            self.query_one(RichLog).write("Wait for the current command to finish.")
        else:
            self.exit()


def main():
    LazyMPY().run()
