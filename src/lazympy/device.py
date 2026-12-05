"""On-demand device metrics and explicitly confirmed maintenance operations."""
import json
from subprocess import SubprocessError
from typing import ClassVar

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Label, ProgressBar, RichLog

METRICS_CODE = """import sys, os, gc
import ujson
d = {}
d['platform'] = sys.platform
d['version'] = sys.version
try:
 d['uname'] = str(os.uname())
except Exception:
 pass
try:
 import machine
 d['frequency'] = machine.freq()
 if isinstance(d['frequency'], tuple):
  d['frequency'] = d['frequency'][0]
except Exception:
 pass
try:
 d['allocated'] = gc.mem_alloc()
 d['free'] = gc.mem_free()
except Exception:
 pass
try:
 s = os.statvfs('/')
 d['storage_total'] = s[1] * s[2]
 d['storage_free'] = s[1] * s[3]
except Exception:
 pass
try:
 import esp
 d['flash'] = esp.flash_size()
except Exception:
 pass
print('LAZYMPY:' + ujson.dumps(d))
"""

GC_CODE = """import gc
print('Free before:', gc.mem_free())
gc.collect()
print('Free after:', gc.mem_free())
"""


def parse_metrics(output):
    for line in reversed(output.splitlines()):
        if line.startswith("LAZYMPY:"):
            result = json.loads(line[8:])
            if isinstance(result, dict):
                return result
    raise ValueError("Device metrics response missing.")


def capacity(used, total):
    if not isinstance(used, int) or not isinstance(total, int) or not 0 <= used <= total:
        return "Unavailable", 0
    if total == 0:
        return "Unavailable", 0
    return f"{used:,} / {total:,} bytes used ({used / total:.1%})", used / total * 100


class ResetConfirmation(ModalScreen):
    CSS = """
    ResetConfirmation { align: center middle; }
    #reset-confirm { width: 75%; max-width: 85; height: auto;
                     border: round $warning; background: $surface; padding: 1 2; }
    #reset-confirm Label { height: auto; }
    #reset-confirm Horizontal { height: auto; }
    """
    BINDINGS: ClassVar = [("escape", "cancel", "Cancel")]

    def __init__(self, port, kind):
        super().__init__()
        self.port = port
        self.kind = kind

    def compose(self) -> ComposeResult:
        with Vertical(id="reset-confirm"):
            yield Label(f"{self.kind.upper()} RESET | {self.port}", markup=False)
            yield Label(
                "Startup firmware may run and move actuators. Disconnect actuators "
                "before resetting. RAM state will be lost. No automatic retry.",
                markup=False,
            )
            with Horizontal():
                yield Button("Cancel", id="cancel")
                yield Button("Reset device", id="confirm-reset", variant="error")

    def on_mount(self):
        self.query_one("#cancel", Button).focus()

    def action_cancel(self):
        self.dismiss(False)

    def on_button_pressed(self, event: Button.Pressed):
        self.dismiss(event.button.id == "confirm-reset")


class DeviceDashboard(ModalScreen):
    CSS = """
    DeviceDashboard { align: center middle; }
    #device-dashboard { width: 95%; height: 95%; border: round $accent;
                        background: $surface; padding: 0 2; }
    #device-dashboard Label { height: auto; }
    #device-dashboard ProgressBar { height: 1; }
    #device-details { height: 1fr; }
    #device-diagnostics { height: 1fr; min-height: 5; border: round $primary; }
    """
    BINDINGS: ClassVar = [
        ("r", "refresh", "Refresh"),
        ("g", "collect", "Collect garbage"),
        ("m", "memory", "Memory diagnostics"),
        ("s", "storage", "Storage diagnostics"),
        ("b", "reset_soft", "Soft reset"),
        ("h", "reset_hard", "Hard reset"),
        ("escape", "close", "Close"),
    ]

    def __init__(self, port, backend):
        super().__init__()
        self.port = port
        self.backend = backend
        self.running = False
        self.reset_attempted = False

    def compose(self) -> ComposeResult:
        with Vertical(id="device-dashboard"):
            yield Label(f"DEVICE MANAGEMENT | {self.port}", markup=False)
            yield Label("Maintenance only: serial inspection can interrupt firmware.",
                        markup=False)
            with VerticalScroll(id="device-details"):
                yield Label("Press R to request metrics.", id="device-info", markup=False)
                yield Label("RAM heap", markup=False)
                yield ProgressBar(total=100, show_eta=False, id="ram-bar")
                yield Label("Unavailable", id="ram-label", markup=False)
                yield Label("Root filesystem", markup=False)
                yield ProgressBar(total=100, show_eta=False, id="storage-bar")
                yield Label("Unavailable", id="storage-label", markup=False)
                yield Label("Diagnostics / operation results", markup=False)
                yield RichLog(id="device-diagnostics", markup=False, wrap=True, max_lines=500)
            yield Label("R Refresh | G GC | M Memory | S Storage | B Soft | H Hard | Esc Close",
                        markup=False)
            yield Label("Idle", id="device-state", markup=False)

    def _start(self, operation):
        if self.running:
            return
        self.running = True
        self.query_one("#device-state", Label).update(f"{operation} in progress")
        self.run_worker(lambda: self._work(operation), thread=True)

    def _work(self, operation):
        try:
            result = self.backend.device_operation(self.port, operation)
        except (OSError, RuntimeError, ValueError, SubprocessError) as exc:
            self.app.call_from_thread(self._finished, operation, None, str(exc))
        else:
            self.app.call_from_thread(self._finished, operation, result, None)

    def _finished(self, operation, result, error):
        self.running = False
        log = self.query_one("#device-diagnostics", RichLog)
        if error:
            log.write(f"Error: {error}")
            self.query_one("#device-state", Label).update("Operation failed; inspect device")
            return
        if operation == "metrics":
            self._show_metrics(result)
        else:
            log.write(str(result))
        self.query_one("#device-state", Label).update("Idle | R requests fresh metrics")

    def _show_metrics(self, data):
        frequency = data.get("frequency")
        freq = f"{frequency / 1000000:g} MHz" if isinstance(frequency, int) else "Unavailable"
        flash = data.get("flash")
        flash_text = f"{flash:,} bytes" if isinstance(flash, int) else "Unavailable"
        self.query_one("#device-info", Label).update(
            f"Platform: {data.get('platform', 'Unavailable')}\n"
            f"Firmware: {data.get('version', 'Unavailable')}\n"
            f"Board: {data.get('uname', 'Unavailable')}\n"
            f"CPU: {freq} | Physical flash: {flash_text}"
        )
        allocated, free = data.get("allocated"), data.get("free")
        total = allocated + free if isinstance(allocated, int) and isinstance(free, int) else None
        ram_label, ram_pct = capacity(allocated, total)
        total, free = data.get("storage_total"), data.get("storage_free")
        used = total - free if isinstance(total, int) and isinstance(free, int) else None
        storage_label, storage_pct = capacity(used, total)
        for prefix, label, percent in (("ram", ram_label, ram_pct),
                                       ("storage", storage_label, storage_pct)):
            self.query_one(f"#{prefix}-label", Label).update(label)
            self.query_one(f"#{prefix}-bar", ProgressBar).update(progress=percent)

    def action_refresh(self):
        self._start("metrics")

    def action_collect(self):
        self._start("gc")

    def action_memory(self):
        self._start("memory")

    def action_storage(self):
        self._start("storage")

    def _confirm_reset(self, kind):
        if self.running:
            return

        def confirmed(accepted):
            if accepted:
                self.reset_attempted = True
                self.query_one("#device-info", Label).update("Metrics invalidated by reset.")
                for prefix in ("ram", "storage"):
                    self.query_one(f"#{prefix}-label", Label).update("Unavailable")
                    self.query_one(f"#{prefix}-bar", ProgressBar).update(progress=0)
                self._start(kind)

        self.app.push_screen(ResetConfirmation(self.port, kind), confirmed)

    def action_reset_soft(self):
        self._confirm_reset("soft")

    def action_reset_hard(self):
        self._confirm_reset("hard")

    def action_close(self):
        if not self.running:
            self.dismiss(self.reset_attempted)
