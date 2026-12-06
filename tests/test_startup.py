"""Step 0 check: starting Fauna without config.toml gives a plain-language error."""

from fauna import __main__ as start


def test_missing_config_prints_plain_error(tmp_path, monkeypatch, capsys):
    """Point Fauna at an empty folder, so config.toml is missing, and check what she says."""
    monkeypatch.setattr(start, "CONFIG_PATH", tmp_path / "config.toml")

    exit_code = start.main()

    # Exit code 1 means "stopped because of a problem".
    assert exit_code == 1
    message = capsys.readouterr().err
    assert "settings file is missing" in message
    assert "config.example.toml" in message
