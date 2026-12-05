import pytest

from lazympy.mutations import local_mutation, remote_mutation_code, validate_name


@pytest.mark.parametrize("name", ["..", "boot.py", "MAIN.PY", ".git", "a/b"])
def test_protected(name):
    with pytest.raises(ValueError):
        validate_name(name)


def test_local_lifecycle(tmp_path):
    local_mutation("mkdir", tmp_path, "", "test")
    local_mutation("delete", tmp_path, "test", "")
    assert not (tmp_path / "test").exists()
    (tmp_path / "a").write_bytes(b"data")
    local_mutation("rename", tmp_path, "a", "b")
    assert (tmp_path / "b").read_bytes() == b"data"
    assert not (tmp_path / "a").exists()


def test_nonempty_directory(tmp_path):
    folder = tmp_path / "test"
    folder.mkdir()
    (folder / "a").touch()
    with pytest.raises(OSError):
        local_mutation("delete", tmp_path, "test", "")
    assert (folder / "a").exists()


def test_existing_destination(tmp_path):
    (tmp_path / "a").write_bytes(b"a")
    (tmp_path / "b").write_bytes(b"b")
    with pytest.raises(ValueError):
        local_mutation("rename", tmp_path, "a", "b")
    assert (tmp_path / "b").read_bytes() == b"b"


def test_remote_code():
    code = remote_mutation_code("rename", "/", "a", "b")
    assert "os.rename('/a', '/b')" in code
    assert "Destination exists" in code
    compile(code, "<remote>", "exec")
