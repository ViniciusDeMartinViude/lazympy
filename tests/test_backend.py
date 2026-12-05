from unittest.mock import patch

import pytest

from lazympy.backend import Backend


@patch("lazympy.backend.subprocess.run")
def test_explicit_port_and_resume(run):
    run.return_value.returncode = 0
    run.return_value.stdout = "files"
    assert Backend().files("COM4") == "files"
    args = run.call_args.args[0]
    assert args[3:] == ["connect", "COM4", "resume", "fs", "ls", "/"]
    assert run.call_args.kwargs["timeout"] == 20


@patch("lazympy.backend.subprocess.run")
def test_failure(run):
    run.return_value.returncode = 1
    run.return_value.stderr = "busy"
    with pytest.raises(RuntimeError, match="busy"):
        Backend().info("COM4")


@patch("lazympy.backend.subprocess.run")
def test_invalid_port(run):
    with pytest.raises(ValueError):
        Backend().files("-bad")
    run.assert_not_called()
