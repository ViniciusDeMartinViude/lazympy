import pytest

from lazympy.filesystem import local_entries, preview_text, remote_entries, remote_join


def test_local_entries(tmp_path):
    (tmp_path / "z").mkdir()
    (tmp_path / "a.py").write_bytes(b"123")
    entries = local_entries(tmp_path)
    assert [e.name for e in entries] == ["z", "a.py"]
    assert entries[1].size == 3


def test_remote_entries():
    entries = remote_entries('noise\nLAZYMPY:[["a.py",32768,3],["lib",16384,0]]\n')
    assert entries[0].directory
    assert entries[1].size == 3


def test_remote_missing_payload():
    with pytest.raises(ValueError):
        remote_entries("noise")


def test_remote_paths():
    assert remote_join("/", "..") == "/"
    assert remote_join("/lib", "..") == "/"
    assert remote_join("/lib", "a.py") == "/lib/a.py"
    with pytest.raises(ValueError):
        remote_join("/", "../bad")


def test_preview():
    assert preview_text(b"hello") == "hello"
    assert "Binary" in preview_text(b"\x00")
    assert len(preview_text(b"a" * 9000)) == 8192
