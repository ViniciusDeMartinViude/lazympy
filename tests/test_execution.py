from pathlib import Path
from unittest.mock import patch

import pytest

from lazympy.execution import execute_script, script_snapshot


def test_run_uses_snapshot():
    def fake_run(command, **kwargs):
        assert command[3:7] == ["connect", "COM4", "resume", "run"]
        assert Path(command[-1]).read_bytes() == b"print(42)"
        assert kwargs == {"check": False}
        return type("Result", (), {"returncode": 0})()

    with patch("lazympy.execution.subprocess.run", side_effect=fake_run):
        result = execute_script("COM4", b"print(42)")
    assert result.returncode == 0
    assert result.elapsed >= 0


def test_interrupted_run():
    with patch("lazympy.execution.subprocess.run", side_effect=KeyboardInterrupt):
        result = execute_script("COM4", b"print(42)")
    assert result.interrupted
    assert result.returncode is None


@pytest.mark.parametrize("name", ["boot.py", "main.py", "test.txt"])
def test_blocked_script(tmp_path, name):
    path = tmp_path / name
    path.write_bytes(b"print(42)")
    with pytest.raises(ValueError):
        script_snapshot(path)


def test_invalid_port():
    with patch("lazympy.execution.subprocess.run") as run, pytest.raises(ValueError):
        execute_script("-bad", b"print(42)")
    run.assert_not_called()
