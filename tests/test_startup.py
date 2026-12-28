"""Start-up checks: what Fauna says when a needed file is missing or wrong."""

from fauna import __main__ as start


def test_missing_settings_files_print_a_plain_error(tmp_path, monkeypatch, capsys):
    """With no settings files, Fauna explains what to do and stops with exit code 1."""
    monkeypatch.setattr(start, "CONFIG_PATH", tmp_path / "config.toml")
    assert start.main() == 1
    message = capsys.readouterr().err
    for name in ("config.toml", "server.toml", "token.toml"):
        assert f"{name} is missing" in message
    assert not (tmp_path / "logs").exists()


def test_wrong_materials_file_stops_and_asks(tmp_path, monkeypatch, config_path, capsys):
    """With a materials.csv that has the wrong columns, Fauna stops and asks for a correct file."""
    bad_csv = tmp_path / "materials.csv"
    bad_csv.write_text("ticker,name\nRAT,Basic Rations\n", encoding="utf-8")
    monkeypatch.setattr(start, "CONFIG_PATH", config_path)
    monkeypatch.setattr(start, "MATERIALS_PATH", bad_csv)
    monkeypatch.setattr(start, "LOG_PATH", tmp_path / "logs" / "errors.log")
    assert start.main() == 1
    message = capsys.readouterr().err
    assert "expected columns" in message
    assert "ask Tartarus" in message


def test_placeholder_token_stops_with_plain_message(monkeypatch, config_path, tmp_path, capsys):
    """With the example's placeholder token, Fauna explains and does not try to connect."""
    monkeypatch.setattr(start, "CONFIG_PATH", config_path)
    monkeypatch.setattr(start, "LOG_PATH", tmp_path / "logs" / "errors.log")
    monkeypatch.setattr(start, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(start, "PRICES_PATH", tmp_path / "prices.json")
    assert start.main() == 1
    assert "token.toml still has the placeholder token" in capsys.readouterr().err
