import pytest

from lazympy.editor import decode_text, read_local, save_local


def test_save_local(tmp_path):
    path = tmp_path / "demo.py"
    path.write_bytes(b"x=1\r\n")
    original = read_local(path)
    assert save_local(path, original, "x=2\r\n") == b"x=2\r\n"
    assert path.read_bytes() == b"x=2\r\n"


def test_external_change(tmp_path):
    path = tmp_path / "demo.py"
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="outside"):
        save_local(path, b"original", "new")
    assert path.read_bytes() == b"changed"


def test_protected_save(tmp_path):
    path = tmp_path / "main.py"
    path.write_bytes(b"original")
    with pytest.raises(ValueError, match="Protected"):
        save_local(path, b"original", "new")


@pytest.mark.parametrize("data", [b"\x00", b"\xff", b"x" * 262145])
def test_invalid_text(data):
    with pytest.raises(ValueError):
        decode_text(data)
