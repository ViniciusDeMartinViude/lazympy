import asyncio
from unittest.mock import patch

import pytest
from textual.app import App
from textual.widgets import Button

from lazympy.backend import Backend
from lazympy.repl import ReplConfirmation


def test_native_repl_inherits_terminal():
    with patch("lazympy.backend.subprocess.run") as run:
        run.return_value.returncode = 0
        assert Backend().repl("COM4") == 0
    assert run.call_args.args[0][3:] == ["connect", "COM4", "resume", "repl"]
    assert run.call_args.kwargs == {"check": False}


def test_invalid_repl_port():
    with patch("lazympy.backend.subprocess.run") as run, pytest.raises(ValueError):
        Backend().repl("-bad")
    run.assert_not_called()


@pytest.mark.parametrize("accept", [False, True])
def test_repl_confirmation(accept):
    async def exercise():
        app = App()
        async with app.run_test() as pilot:
            results = []
            dialog = ReplConfirmation("COM4")
            app.push_screen(dialog, results.append)
            await pilot.pause()
            assert dialog.query_one("#cancel", Button).has_focus
            if accept:
                await pilot.click("#open-repl")
            else:
                await pilot.press("escape")
            await pilot.pause()
            assert results == [accept]

    asyncio.run(exercise())
