from unittest.mock import patch

import pytest

from lazympy.backend import Backend
from lazympy.plugins.maxarm import MAXARM, render_status
from lazympy.plugins.registry import registered_plugins


def test_registry():
    assert MAXARM in registered_plugins()
    assert len({p.identifier for p in registered_plugins()}) == len(registered_plugins())


@pytest.mark.parametrize("active,requested,expected", [
    (True, True, "Request matches boot state"),
    (False, False, "Request matches boot state"),
    (True, False, "REBOOT REQUIRED"),
    (False, True, "REBOOT REQUIRED"),
])
def test_status(active, requested, expected):
    payload = f'LAZYMPY_PLUGIN:{{"active":{str(active).lower()},'
    payload += f'"requested":{str(requested).lower()}}}'
    assert expected in render_status(payload)


def test_actions_require_confirmation():
    read, enable, disable = MAXARM.actions
    assert not read.warning
    assert enable.warning and disable.warning
    assert "enter_maintenance()" in enable.command
    assert "exit_maintenance()" in disable.command
    for action in MAXARM.actions:
        assert "import main" not in action.command
        assert "machine.reset" not in action.command


def test_missing_status():
    with pytest.raises(ValueError):
        render_status("unrelated output")


def test_plugin_transport():
    with patch.object(Backend, "_run", return_value="ok") as run:
        assert Backend().plugin_command("COM4", "print(42)") == "ok"
    run.assert_called_once_with("COM4", "exec", "exec('print(42)')", timeout=30)
