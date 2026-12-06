"""Keyboard-driven local and remote filesystem browser."""
from hashlib import sha256
from pathlib import Path
from subprocess import SubprocessError
from threading import Event
from typing import ClassVar

from rich.syntax import Syntax
from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Header, Label, ListItem, ListView, RichLog

from .backend import Backend, discover
from .comparison import compare_entries, excluded, sync_plan
from .device import DeviceDashboard
from .dialogs import FileDialog
from .editor import EditorScreen, decode_text, read_local
from .execution import RunConfirmation, script_snapshot
from .filesystem import Entry, local_entries, preview_text, remote_join, safe_local_name
from .mutations import local_mutation, validate_name
from .plugins.screen import PluginManager
from .repl import ReplConfirmation
from .shortcuts import ShortcutScreen

COMPARISON_COLORS = {
    "=": "#78dbab",
    "!": "#fbbf24",
    "L": "#60a5fa",
    "R": "#c4b5fd",
    "?": "#94a3b8",
    "X": "#f87171",
    "/": "#94a3b8",
}


def comparison_line(state, remainder):
    line = Text()
    line.append(state, style=COMPARISON_COLORS.get(state, "default"))
    line.append(remainder)
    return line


class LazyMPY(App):
    TITLE = "LazyMPY"
    CSS = """
    #devices { height: 6; border: round $accent; }
    #panes { height: 1fr; }
    #local-pane, #remote-pane { width: 1fr; border: round $primary; }
    #output { height: 35%; }
    #preview-pane, #log-pane { width: 1fr; border: round $primary; }
    #devices:focus-within, #local-pane:focus-within, #remote-pane:focus-within,
    #preview-pane:focus-within, #log-pane:focus-within { border: round $accent; }
    #status, #shortcut-bar { height: 1; }
    #shortcut-bar { background: $panel; color: $text; }
    ListView { height: 1fr; }
    RichLog { height: 1fr; }
    Label { width: 1fr; }
    """
    BINDINGS: ClassVar = [
        ("f1", "shortcuts", "All shortcuts"),
        ("f3", "editor", "Editor"),
        ("r", "scan", "Rescan devices"),
        ("i", "inspect", "Device info"),
        ("f", "files", "Remote root"),
        ("l", "local_refresh", "Local refresh"),
        ("v", "preview", "Preview"),
        ("1", "focus_panel('ports')", "Devices"),
        ("2", "focus_panel('local')", "Local"),
        ("3", "focus_panel('remote')", "Remote"),
        ("4", "focus_panel('preview')", "Preview pane"),
        ("5", "focus_panel('log')", "Logs"),
        ("u", "upload", "Upload new"),
        ("d", "download", "Download new"),
        ("f2", "rename_entry", "Rename"),
        ("f7", "mkdir_entry", "New dir"),
        ("delete", "delete_entry", "Delete"),
        ("f5", "refresh_panel", "Refresh"),
        ("c", "compare", "Compare"),
        ("h", "verify_hash", "Hash"),
        ("x", "show_diff", "Diff"),
        ("s", "sync_plan", "Plan"),
        ("f4", "repl", "REPL"),
        ("f6", "run_script", "Run local script"),
        ("f8", "stop_script", "Interrupt script"),
        ("f9", "run_result", "Last execution result"),
        ("f10", "device_dashboard", "Device management"),
        ("f12", "plugins", "Plugins"),
        Binding("ctrl+c", "stop_script", "Interrupt script", show=False, priority=True),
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
        self.comparison = {}
        self.last_execution = None
        self.run_stop = None
        self.run_output = ""

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(id="devices"):
            yield Label("[1] Serial devices", markup=False)
            yield ListView(id="ports")
        with Horizontal(id="panes"):
            with Vertical(id="local-pane"):
                yield Label("Local", id="local-label", markup=False)
                yield ListView(id="local")
            with Vertical(id="remote-pane"):
                yield Label("Remote: press f to open", id="remote-label", markup=False)
                yield ListView(id="remote")
        with Horizontal(id="output"):
            with Vertical(id="preview-pane"):
                yield Label("[4] Preview", markup=False)
                yield RichLog(id="preview", markup=False, wrap=True)
            with Vertical(id="log-pane"):
                yield Label("[5] Operation log", markup=False)
                yield RichLog(id="log", markup=False, wrap=True)
        yield Label("Ready | no active serial session", id="status", markup=False)
        yield Label("F1 Keys | F3 Edit | F4 REPL | F6 Run | F8 Stop | F10 Device | F12 Plugins",
                    id="shortcut-bar", markup=False)

    async def on_mount(self):
        self.log_message(
            "No automatic connection. Put hardware in a safe maintenance state "
            "before remote operations. Running firmware may be interrupted."
        )
        await self.action_local_refresh()
        await self.action_scan()

    def log_message(self, message):
        self.query_one("#log", RichLog).write(message)

    async def _populate(self, selector, entries):
        view = self.query_one(selector, ListView)
        await view.clear()
        for entry in entries:
            size = "<DIR>" if entry.directory else f"{entry.size:,} B"
            state = self.comparison.get(entry.name, " ")
            line = comparison_line(state, f" {entry.name:<32} {size:>12}")
            await view.append(ListItem(Label(line, markup=False)))
        if entries:
            view.index = 0

    async def action_local_refresh(self):
        try:
            items = local_entries(self.local_path)
        except OSError as exc:
            self.log_message(f"Local error: {exc}")
            return
        self.comparison = {}
        self.local_items = [Entry("..", True), *items]
        self.query_one("#local-label", Label).update(f"[2] {self.local_path}")
        await self._populate("#local", self.local_items)
        await self._populate("#remote", self.remote_items)

    async def _clear_remote(self):
        self.comparison = {}
        self.remote_port = None
        self.remote_path = "/"
        self.remote_items = []
        self.query_one("#remote-label", Label).update("[3] Remote: press f to open")
        await self.query_one("#remote", ListView).clear()
        await self._populate("#local", self.local_items)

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
        self.query_one("#status", Label).update(f"{port} | {operation} in progress")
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
        self.query_one("#status", Label).update("Last operation failed | no active serial session")
        self.log_message(f"Error: {error}")

    async def _finish(self, operation, port, args, output):
        try:
            if operation == "directory":
                self.comparison = {}
                await self._populate("#local", self.local_items)
                self.remote_port = port
                self.remote_path = args[0]
                self.remote_items = [Entry("..", True), *output]
                self.query_one("#remote-label", Label).update(f"[3] {port}:{self.remote_path}")
                await self._populate("#remote", self.remote_items)
                self.query_one("#remote", ListView).focus()
                self.log_message("Remote directory loaded.")
            elif operation == "editor_read":
                try:
                    decode_text(output)
                    self.push_screen(EditorScreen(args[0], output))
                except ValueError as exc:
                    self.log_message(f"Editor error: {exc}")
            elif operation == "preview":
                self._show_preview(args[0], output)
            elif operation == "compare_file":
                state, report = output
                self.comparison[args[0].name] = state
                await self._render_comparison()
                preview = self.query_one("#preview", RichLog)
                preview.clear()
                preview.write(report)
                self.log_message(f"Hash comparison completed: {args[0].name} {state}")
            elif operation == "upload":
                self.log_message(output)
                self.comparison = {}
                await self._populate("#local", self.local_items)
                self.remote_items = []
                await self.query_one("#remote", ListView).clear()
                self.query_one("#remote-label", Label).update("[3] Uploaded: press f to refresh")
            elif operation == "mutate":
                self.log_message("Remote operation completed.")
                self.comparison = {}
                await self._populate("#local", self.local_items)
                self.remote_items = []
                await self.query_one("#remote", ListView).clear()
                self.query_one("#remote-label", Label).update("[3] Changed: F5 to refresh")
            elif operation == "download":
                self.log_message(output)
                await self.action_local_refresh()
            else:
                self.log_message(output)
        finally:
            self.busy = False
            self.query_one("#status", Label).update(f"{port} | idle; no active serial session")

    def _show_preview(self, name, data):
        log = self.query_one("#preview", RichLog)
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

    def action_focus_panel(self, panel):
        self.query_one(f"#{panel}").focus()

    def _chosen_file(self, panel, items):
        index = self.query_one(f"#{panel}", ListView).index
        if index is None or not 0 <= index < len(items) or items[index].directory:
            self.log_message("Select a regular file first.")
            return None
        return items[index]

    def action_upload(self):
        if self.busy or not self.remote_port or not self.remote_items:
            self.log_message("Open a remote directory first; no other operation may be active.")
            return
        entry = self._chosen_file("local", self.local_items)
        if entry is None:
            return
        if any(item.name.casefold() == entry.name.casefold() for item in self.remote_items):
            self.log_message("Destination exists. Overwrite is disabled.")
            return
        self._start("upload", self.remote_port, self.local_path / entry.name,
                    remote_join(self.remote_path, entry.name))

    def action_download(self):
        if self.busy or not self.remote_port:
            return
        entry = self._chosen_file("remote", self.remote_items)
        if entry is None:
            return
        try:
            name = safe_local_name(entry.name)
        except ValueError as exc:
            self.log_message(str(exc))
            return
        self._start("download", self.remote_port, remote_join(self.remote_path, entry.name),
                    self.local_path / name)

    async def action_refresh_panel(self):
        if self.busy:
            return
        if self.focused is self.query_one("#local"):
            await self.action_local_refresh()
        elif self.focused is self.query_one("#remote"):
            self._start("directory", self.remote_port, self.remote_path)
        else:
            self.log_message("Focus a filesystem panel first.")

    def action_rename_entry(self):
        self._mutation_dialog("rename")

    def action_mkdir_entry(self):
        self._mutation_dialog("mkdir")

    def action_delete_entry(self):
        self._mutation_dialog("delete")

    def _mutation_dialog(self, operation):
        if self.busy:
            return
        view = self.focused
        if not isinstance(view, ListView) or view.id not in ("local", "remote"):
            self.log_message("Focus a filesystem panel first.")
            return
        remote = view.id == "remote"
        if remote and not self.remote_port:
            self.log_message("Open a remote directory first.")
            return
        parent = self.remote_path if remote else self.local_path
        port = self.remote_port if remote else None
        items = self.remote_items if remote else self.local_items
        index = view.index
        name = ""
        if operation != "mkdir":
            if index is None or not 0 <= index < len(items):
                return
            name = items[index].name
            try:
                validate_name(name)
            except ValueError as exc:
                self.log_message(str(exc))
                return
        location = f"{port}:{parent}" if remote else str(parent)

        async def complete(value):
            if value is None:
                return
            try:
                if operation != "delete":
                    validate_name(value)
                if remote:
                    self._start("mutate", port, operation, parent, name, value)
                else:
                    local_mutation(operation, parent, name, value)
                    self.log_message(f"Local {operation} completed.")
                    await self.action_local_refresh()
            except (OSError, ValueError) as exc:
                self.log_message(f"Error: {exc}")

        self.push_screen(FileDialog(operation, location, name), complete)

    async def _render_comparison(self):
        for panel, items in (("local", self.local_items), ("remote", self.remote_items)):
            view = self.query_one(f"#{panel}", ListView)
            index = view.index
            await self._populate(f"#{panel}", items)
            if index is not None and 0 <= index < len(items):
                view.index = index

    async def action_compare(self):
        if self.busy or not self.remote_items:
            self.log_message("Open a remote directory first.")
            return
        self.comparison = compare_entries(self.local_items, self.remote_items)
        await self._render_comparison()
        self.log_message("Directory snapshot compared; ? means hash not verified.")
        self.action_sync_plan()

    def _compare_selected(self, show_diff):
        if self.busy or not self.remote_items:
            return
        view = self.focused
        if not isinstance(view, ListView) or view.id not in ("local", "remote"):
            self.log_message("Focus a file pane first.")
            return
        items = self.local_items if view.id == "local" else self.remote_items
        entry = self._chosen_file(view.id, items)
        if entry is None:
            return
        if excluded(entry.name):
            self.log_message("Excluded or protected filename; comparison blocked.")
            return
        if not all(any(e.name == entry.name and not e.directory for e in side)
                   for side in (self.local_items, self.remote_items)):
            self.log_message("A matching file is required in both directories.")
            return
        try:
            name = safe_local_name(entry.name)
        except ValueError as exc:
            self.log_message(str(exc))
            return
        if not self.comparison:
            self.comparison = compare_entries(self.local_items, self.remote_items)
        self._start("compare_file", self.remote_port, self.local_path / name,
                    remote_join(self.remote_path, name), show_diff)

    def action_verify_hash(self):
        self._compare_selected(False)

    def action_show_diff(self):
        self._compare_selected(True)

    def action_sync_plan(self):
        if self.busy or not self.comparison:
            self.log_message("Press c to compare directory snapshots first.")
            return
        preview = self.query_one("#preview", RichLog)
        preview.clear()
        preview.write("READ-ONLY PLAN | cached directory snapshots | no changes applied")
        for line in sync_plan(self.comparison).splitlines():
            preview.write(comparison_line(line[:1], line[1:]))

    def action_shortcuts(self):
        if self.busy:
            return
        self.push_screen(ShortcutScreen(self.BINDINGS))

    def action_editor(self):
        if self.busy:
            return
        view = self.focused
        if not isinstance(view, ListView) or view.id not in ("local", "remote"):
            self.log_message("Focus a file pane first.")
            return
        items = self.local_items if view.id == "local" else self.remote_items
        entry = self._chosen_file(view.id, items)
        if entry is None:
            return
        if view.id == "remote":
            if excluded(entry.name):
                self.log_message("Sensitive or protected remote file: editor blocked.")
                return
            self._start("editor_read", self.remote_port,
                        remote_join(self.remote_path, entry.name))
            return
        path = self.local_path / entry.name
        try:
            data = read_local(path)
            decode_text(data)
        except (OSError, ValueError) as exc:
            self.log_message(f"Editor error: {exc}")
            return

        async def closed(saved):
            if saved:
                await self.action_local_refresh()

        self.push_screen(EditorScreen(entry.name, data, path), closed)

    def action_run_script(self):
        if self.busy:
            self.log_message("Operation already in progress.")
            return
        if self.focused is not self.query_one("#local"):
            self.log_message("Focus the local file pane first.")
            return
        entry = self._chosen_file("local", self.local_items)
        port = self._selected_port()
        if entry is None or not port:
            self.log_message("Select a local script and serial device.")
            return
        try:
            data = script_snapshot(self.local_path / entry.name)
        except (OSError, ValueError) as exc:
            self.log_message(f"Run blocked: {exc}")
            return
        digest = sha256(data).hexdigest()

        def confirmed(accepted):
            if not accepted or self.busy:
                return
            self.busy = True
            self.last_execution = None
            self.run_output = ""
            self.run_stop = Event()
            self.query_one("#status", Label).update(f"{port} | running | F8 or Ctrl+C to stop")
            self.query_one("#preview", RichLog).clear()
            self.query_one("#preview", RichLog).focus()
            self.run_worker(
                lambda: self._run_script_worker(port, entry.name, data, digest),
                thread=True,
            )

        self.push_screen(RunConfirmation(port, entry.name, digest), confirmed)

    def _run_script_worker(self, port, filename, data, digest):
        try:
            result = self.backend.run_script(
                port, data, self.run_stop,
                lambda text: self.call_from_thread(self._script_output, text),
            )
            if not result.confirmed:
                state = "Device completion unconfirmed; inspect device"
            elif result.interrupted:
                state = "Interrupt requested; script returned"
            elif result.returncode == 0:
                state = "Completed (exit 0)"
            else:
                state = f"Script error (exit {result.returncode})"
            summary = f"{state}\\nElapsed: {result.elapsed:.2f}s"
        except (OSError, RuntimeError, ValueError) as exc:
            summary = f"Execution error; device state unknown: {exc}"
        self.call_from_thread(
            self._script_finished, f"{filename} | {port}\\n{summary}\\nSHA256: {digest}"
        )

    def _script_output(self, text):
        self.run_output = (self.run_output + text)[-65536:]
        self.query_one("#preview", RichLog).write(Text(text))

    async def _script_finished(self, summary):
        self.last_execution = summary
        try:
            await self._clear_remote()
        finally:
            self.run_stop = None
            self.busy = False
            self.query_one("#status", Label).update("Execution ended | F9 result | f refresh")
        self.action_run_result()

    def check_action(self, action, parameters):
        if action == "stop_script" and self.run_stop is None:
            return False
        return super().check_action(action, parameters)

    def action_stop_script(self):
        if self.run_stop is not None:
            self.run_stop.set()
            self.query_one("#status", Label).update("Interrupt requested | awaiting device")

    def action_run_result(self):
        if self.busy:
            return
        preview = self.query_one("#preview", RichLog)
        preview.clear()
        preview.write(self.last_execution or "No execution results yet.")
        if self.last_execution and self.run_output:
            preview.write(Text(self.run_output))
        preview.focus()

    def action_plugins(self):
        if self.busy:
            return
        port = self._selected_port()
        if not port:
            self.log_message("Select a serial device first.")
            return
        self.busy = True

        async def closed(_result):
            try:
                await self._clear_remote()
            finally:
                self.busy = False
                self.query_one("#status", Label).update("Plugins closed | f refresh")

        self.push_screen(PluginManager(port, self.backend), closed)

    def action_device_dashboard(self):
        if self.busy:
            self.log_message("Operation already in progress.")
            return
        port = self._selected_port()
        if not port:
            self.log_message("Select a serial device first.")
            return
        self.busy = True

        async def closed(_reset_attempted):
            try:
                await self._clear_remote()
            finally:
                self.busy = False
                self.query_one("#status", Label).update("Device dashboard closed | f refresh")

        self.push_screen(DeviceDashboard(port, self.backend), closed)

    def action_repl(self):
        if self.busy:
            self.log_message("Operation already in progress.")
            return
        port = self._selected_port()
        if not port:
            self.log_message("Select a serial device first.")
            return

        async def confirmed(accepted):
            if not accepted or self.busy:
                return
            self.busy = True
            self.query_one("#status", Label).update(f"{port} | exclusive REPL")
            try:
                with self.suspend():
                    self.backend.repl(port)
                self.log_message("REPL session ended.")
            except KeyboardInterrupt:
                self.log_message("REPL interrupted.")
            except (OSError, SubprocessError, RuntimeError, ValueError) as exc:
                self.log_message(f"REPL error: {exc}")
            finally:
                try:
                    await self._clear_remote()
                finally:
                    self.busy = False
                    self.query_one("#status", Label).update(
                        "REPL closed | refresh remote filesystem"
                    )

        self.push_screen(ReplConfirmation(port), confirmed)

    def action_quit(self):
        if self.busy:
            self.log_message("Wait for the current command to finish.")
        else:
            self.exit()


def main():
    LazyMPY().run()
