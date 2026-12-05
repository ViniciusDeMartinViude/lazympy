from unittest.mock import MagicMock, patch

import pytest

from lazympy.execution import execute_script, script_snapshot


def test_run_output():
    transport = MagicMock()
    transport.serial.in_waiting = 10
    transport.serial.read.return_value = b"42\r\n\x04\x04"
    output = []
    with patch("lazympy.execution.SerialTransport", return_value=transport):
        result = execute_script("COM4", b"print(42)", output=output.append)
    assert result.returncode == 0
    assert result.confirmed
    assert "".join(output) == "42\r\n"
    transport.enter_raw_repl.assert_called_once_with(soft_reset=False)
    transport.exec_raw_no_follow.assert_called_once_with(b"print(42)")
    transport.close.assert_called_once()


def test_interrupted_run():
    from threading import Event

    stop = Event()
    transport = MagicMock()
    transport.exec_raw_no_follow.side_effect = lambda data: stop.set()
    transport.serial.in_waiting = 20
    transport.serial.read.return_value = b"\x04KeyboardInterrupt\x04"
    with patch("lazympy.execution.SerialTransport", return_value=transport):
        result = execute_script("COM4", b"print(42)", stop=stop)
    assert result.interrupted
    assert result.confirmed
    transport.serial.write.assert_called_with(b"\x03")
    transport.close.assert_called_once()


@pytest.mark.parametrize("name", ["boot.py", "main.py", "test.txt"])
def test_blocked_script(tmp_path, name):
    path = tmp_path / name
    path.write_bytes(b"print(42)")
    with pytest.raises(ValueError):
        script_snapshot(path)


def test_invalid_port():
    with patch("lazympy.execution.SerialTransport") as transport, pytest.raises(ValueError):
        execute_script("-bad", b"print(42)")
    transport.assert_not_called()
