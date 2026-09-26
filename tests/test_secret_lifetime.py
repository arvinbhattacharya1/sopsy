"""Exercise secret handling through real SOPS operations."""

import logging
import tempfile
from pathlib import Path

import pytest

from sopsy import Sops
from sopsy import SopsyCommandFailedError
from sopsy import SopsyInputSource


def test_stdin_rules_and_secret_logs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Use a logical path without logging plaintext or copying config."""
    monkeypatch.delenv("SOPS_AGE_RECIPIENTS")
    config = tmp_path / ".sops.yaml"
    config.write_text(
        "creation_rules:\n"
        "  - path_regex: ^secrets/mobile\\.enc\\.json$\n"
        "    encrypted_regex: .*\n"
        "    age: age13q0ur562d70500mmsnxlhnmpu0cemanf9muk7tyeum0r88gnfa2scrus0l\n"
    )
    plaintext = '{"UX_CAM_KEY":"synthetic-private-input"}'
    caplog.set_level(logging.DEBUG)
    encrypted = Sops(
        plaintext,
        config=config,
        input_source=SopsyInputSource.STDIN,
        input_type="json",
        filename_override=str(tmp_path / "secrets/mobile.enc.json"),
    ).encrypt(to_dict=False)
    assert isinstance(encrypted, str)
    assert "synthetic-private-input" not in encrypted
    decrypted = Sops(
        encrypted,
        config=config,
        input_source=SopsyInputSource.STDIN,
        input_type="json",
    ).decrypt()
    assert decrypted == {"UX_CAM_KEY": "synthetic-private-input"}
    assert "synthetic-private-input" not in caplog.text
    assert config.is_file()


def test_temporary_configuration_cleanup_and_failure_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Clean owned files after success and suppress secret-bearing errors."""
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    caplog.set_level(logging.DEBUG)
    operation = Sops(
        '{"key":"synthetic-private-input"}',
        config_dict={"creation_rules": [{"encrypted_regex": ".*"}]},
        input_source=SopsyInputSource.STDIN,
        input_type="json",
    )
    assert isinstance(operation.encrypt(to_dict=False), str)
    assert not list(tmp_path.glob("sopsy-*"))
    operation.file = "synthetic-private-input: invalid json"
    with pytest.raises(SopsyCommandFailedError) as error:
        operation.encrypt(to_dict=False)
    assert not list(tmp_path.glob("sopsy-*"))
    assert "synthetic-private-input" not in str(error.value)
    assert "synthetic-private-input" not in caplog.text
