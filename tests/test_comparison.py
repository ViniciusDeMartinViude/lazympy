import pytest

from lazympy.comparison import compare_entries, excluded, sync_plan, text_diff
from lazympy.filesystem import Entry


def test_directory_states():
    local = [Entry("a", False, 1), Entry("b", False, 2), Entry("c", False, 3)]
    remote = [Entry("a", False, 1), Entry("b", False, 3), Entry("d", False, 1)]
    assert compare_entries(local, remote) == {"a": "?", "b": "!", "c": "L", "d": "R"}


def test_protected_and_directories():
    entries = [Entry("main.py", False), Entry("lib", True), Entry("..", True)]
    assert compare_entries(entries, entries) == {"lib": "/", "main.py": "X"}
    assert excluded("wifi_config.py")
    assert excluded("custom.txt", ("custom*",))


def test_plan_is_advisory():
    plan = sync_plan({"a": "L", "b": "!", "c": "="})
    assert "review for upload" in plan
    assert "replacement disabled" in plan
    assert "no action" in plan


def test_diff_redaction():
    diff = text_diff(b"password = 'secret1'\nx=1", b"password = 'secret2'\nx=2")
    assert "secret1" not in diff
    assert "secret2" not in diff
    assert "-x=1" in diff
    assert "+x=2" in diff


def test_binary_diff():
    with pytest.raises(ValueError):
        text_diff(b"\x00", b"text")
