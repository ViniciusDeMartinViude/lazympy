"""Generic plugin menu and explicit action execution."""
from subprocess import SubprocessError
from typing import ClassVar

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Label, ListItem, ListView, RichLog

from .registry import registered_plugins


class PluginConfirm(ModalScreen):
    CSS = """
    PluginConfirm { align: center middle; }
    #plugin-confirm { width: 80%; height: auto; border: round $warning;
                      background: $surface; padding: 1 2; }
    #plugin-confirm Label, #plugin-confirm Horizontal { height: auto; }
    """
    BINDINGS: ClassVar = [("escape", "cancel", "Cancel")]

    def __init__(self, port, action):
        super().__init__()
        self.port = port
        self.operation = action

    def compose(self) -> ComposeResult:
        with Vertical(id="plugin-confirm"):
            yield Label(f"{self.operation.title} | {self.port}", markup=False)
            yield Label(self.operation.warning, markup=False)
            with Horizontal():
                yield Button("Cancel", id="cancel")
                yield Button("Confirm", variant="warning", id="confirm")

    def on_mount(self):
        self.query_one("#cancel", Button).focus()

    def action_cancel(self):
        self.dismiss(False)

    def on_button_pressed(self, event: Button.Pressed):
        self.dismiss(event.button.id == "confirm")


class PluginManager(ModalScreen):
    CSS = """
    PluginManager { align: center middle; }
    #plugins { width: 90%; height: 90%; padding: 1 2;
               border: round $accent; background: $surface; }
    #plugins Label { height: auto; }
    #plugin-list { height: 5; }
    #plugin-actions { height: auto; max-height: 45%; }
    #plugin-output { height: 1fr; border: round $primary; }
    """
    BINDINGS: ClassVar = [("escape", "close", "Close")]

    def __init__(self, port, backend):
        super().__init__()
        self.port = port
        self.backend = backend
        self.plugins = registered_plugins()
        self.selected_plugin = None
        self.running = False

    def compose(self) -> ComposeResult:
        with Vertical(id="plugins"):
            yield Label(f"PLUGINS | {self.port}", markup=False)
            yield Label("Select an installed extension. Serial access can interrupt firmware.",
                        markup=False)
            yield ListView(*(ListItem(Label(p.title)) for p in self.plugins), id="plugin-list")
            yield Label("Select a plugin with Enter.", id="plugin-description", markup=False)
            yield VerticalScroll(id="plugin-actions")
            yield RichLog(id="plugin-output", markup=False, wrap=True, max_lines=200)
            yield Label("Idle | Esc closes", id="plugin-state", markup=False)

    async def on_list_view_selected(self, event: ListView.Selected):
        if self.running or event.list_view.id != "plugin-list":
            return
        index = event.list_view.index
        if index is None:
            return
        self.selected_plugin = self.plugins[index]
        self.query_one("#plugin-description", Label).update(self.selected_plugin.description)
        panel = self.query_one("#plugin-actions", VerticalScroll)
        await panel.remove_children()
        for i, action in enumerate(self.selected_plugin.actions):
            await panel.mount(Button(f"{action.key.upper()} — {action.title}", id=f"op-{i}"))
        self.query_one("#plugin-output", RichLog).clear()

    def on_key(self, event):
        if self.running or self.selected_plugin is None:
            return
        for action in self.selected_plugin.actions:
            if event.key == action.key:
                event.stop()
                self._choose(action)
                return

    def on_button_pressed(self, event: Button.Pressed):
        if self.selected_plugin is not None and event.button.id.startswith("op-"):
            index = int(event.button.id.removeprefix("op-"))
            self._choose(self.selected_plugin.actions[index])

    def _choose(self, action):
        if self.running:
            return
        if action.warning:
            self.app.push_screen(
                PluginConfirm(self.port, action),
                lambda accepted: self._start(action) if accepted else None,
            )
        else:
            self._start(action)

    def _start(self, action):
        if self.running:
            return
        self.running = True
        self.query_one("#plugin-state", Label).update(f"{action.title} in progress")
        plugin = self.selected_plugin
        self.run_worker(lambda: self._work(plugin, action), thread=True)

    def _work(self, plugin, action):
        try:
            result = plugin.render(self.backend.plugin_command(self.port, action.command))
        except (OSError, RuntimeError, ValueError, SubprocessError) as exc:
            self.app.call_from_thread(self._finished, f"Failed; state unknown: {exc}")
        else:
            self.app.call_from_thread(self._finished, result)

    def _finished(self, result):
        self.running = False
        self.query_one("#plugin-output", RichLog).clear()
        self.query_one("#plugin-output", RichLog).write(result)
        self.query_one("#plugin-state", Label).update("Idle | No automatic reboot")

    def action_close(self):
        if not self.running:
            self.dismiss()
