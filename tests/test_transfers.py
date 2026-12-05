from unittest.mock import patch

import pytest

from lazympy.backend import Backend, file_hash
from lazympy.filesystem import redact_secrets, safe_local_name


def test_secret_masking():
    assert "hidden" not in redact_secrets('WIFI_PASSWORD = "hidden"')
    assert redact_secrets("x = 1") == "x = 1"


@pytest.mark.parametrize("name", ["../x", "CON", "bad:stream", "a\\b"])
def test_unsafe_names(name):
    with pytest.raises(ValueError):
        safe_local_name(name)


def test_download_existing(tmp_path):
    target = tmp_path / "file"
    target.write_bytes(b"original")
    with patch.object(Backend, "_run") as run, pytest.raises(ValueError):
        Backend().download("COM4", "/file", target)
    run.assert_not_called()
    assert target.read_bytes() == b"original"


def test_download_verified(tmp_path):
    target = tmp_path / "file"
    with patch.object(Backend, "_run") as run:
        run.side_effect = lambda port, *args, **kw: __import__("pathlib").Path(
            args[-1]).write_bytes(b"test")
        result = Backend().download("COM4", "/file", target)
    assert file_hash(target) in result
    assert target.read_bytes() == b"test"
