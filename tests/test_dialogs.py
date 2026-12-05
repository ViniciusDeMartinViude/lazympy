import asyncio

import pytest
from textual.app import App
from textual.widgets import Button, Input

from lazympy.dialogs import FileDialog


@pytest.mark.parametrize("operation", ["mkdir", "rename", "delete"])
def test_dialog_creation_and_cancel(operation):
    async def exercise():
        app = App()
        async with app.run_test() as pilot:
            results = []
            dialog = FileDialog(operation, "/test", "sample.txt")
            app.push_screen(dialog, results.append)
            await pilot.pause()
            assert dialog.entry_name == "sample.txt"
            assert dialog.query_one("#cancel", Button).has_focus
            if operation == "rename":
                assert dialog.query_one(Input).value == "sample.txt"
            await pilot.press("escape")
            await pilot.pause()
            assert results == [None]

    asyncio.run(exercise())
