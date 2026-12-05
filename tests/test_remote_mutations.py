import subprocess
from unittest.mock import patch

import pytest

from lazympy.backend import Backend


def test_mutation_single_line():
    with patch.object(Backend, "_run", return_value="") as run:
        Backend().mutate("COM4", "rename", "/", "a.txt", "b.txt")
    port, command, payload = run.call_args.args
    assert (port, command) == ("COM4", "exec")
    assert "\n" not in payload
    assert "os.rename" in payload
    assert "Destination exists" in payload
    assert run.call_args.kwargs["timeout"] == 60


def test_mutation_timeout_no_retry():
    with (
        patch.object(Backend, "_run", side_effect=subprocess.TimeoutExpired("mpremote", 60)) as run,
        pytest.raises(RuntimeError, match="Outcome unknown"),
    ):
        Backend().mutate("COM4", "rename", "/", "a.txt", "b.txt")
    run.assert_called_once()
