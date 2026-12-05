from unittest.mock import patch

import pytest

from lazympy.backend import Backend
from lazympy.device import capacity, parse_metrics


def test_parse_metrics():
    assert parse_metrics('noise\nLAZYMPY:{"free": 42}\n') == {"free": 42}


def test_missing_metrics():
    with pytest.raises(ValueError):
        parse_metrics("noise")


@pytest.mark.parametrize("used,total", [(None, 100), (101, 100), (0, 0), (-1, 100)])
def test_unknown_capacity(used, total):
    assert capacity(used, total) == ("Unavailable", 0)


def test_capacity():
    assert capacity(25, 100) == ("25 / 100 bytes used (25.0%)", 25)


@pytest.mark.parametrize("kind,command", [("soft", "soft-reset"), ("hard", "reset")])
def test_explicit_reset(kind, command):
    with patch.object(Backend, "_run", return_value="") as run:
        Backend().device_operation("COM4", kind)
    run.assert_called_once_with("COM4", command, timeout=20)


def test_unknown_operation():
    with patch.object(Backend, "_run") as run, pytest.raises(ValueError):
        Backend().device_operation("COM4", "bad")
    run.assert_not_called()
