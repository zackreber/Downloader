import contextlib
from pathlib import Path
from unittest.mock import patch

from app import APP_VERSION
from app.config import load_config, parse_changelog, resource_path, save_config


def test_load_save_config(tmp_path):
    cfg_file = tmp_path / "config.json"
    data = {"save_dir": str(tmp_path)}
    success, error_msg = save_config(data, cfg_file)
    assert success is True
    assert error_msg is None
    loaded = load_config(cfg_file)
    assert loaded == data


def test_load_config_missing(tmp_path):
    cfg_file = tmp_path / "nonexistent.json"
    assert load_config(cfg_file) == {}


def test_save_config_success_returns_tuple(tmp_path):
    cfg_file = tmp_path / "config.json"
    success, error_msg = save_config({"a": 1}, cfg_file)
    assert success is True
    assert error_msg is None


def test_save_config_oserror_returns_error_message(tmp_path):
    cfg_file = tmp_path / "config.json"
    with patch("builtins.open", side_effect=OSError("Disk full")):
        success, error_msg = save_config({"a": 1}, cfg_file)
        assert success is False
        assert error_msg is not None
        assert "Не удалось сохранить" in error_msg


def test_save_config_permission_error(tmp_path):
    cfg_file = tmp_path / "config.json"
    # Создаём файл без прав на запись (работает только на Unix)
    if hasattr(cfg_file, "write_text") and "mode" in str(cfg_file.write_text.__code__.co_varnames):
        with contextlib.suppress(TypeError):
            cfg_file.write_text("x", mode=0o444)
    else:
        cfg_file.write_text("x")

    with patch("builtins.open", side_effect=PermissionError()):
        success, error_msg = save_config({"a": 1}, cfg_file)
        assert success is False
        assert error_msg is not None
        # Проверяем, что сообщение содержит информацию об ошибке
        assert (
            "permission" in error_msg.lower()
            or "права" in error_msg.lower()
            or "denied" in error_msg.lower()
        )


def test_save_config_unexpected_error(tmp_path):
    cfg_file = tmp_path / "config.json"
    with patch("builtins.open", side_effect=Exception("Unexpected")):
        success, error_msg = save_config({"a": 1}, cfg_file)
        assert success is False
        assert error_msg is not None


def test_resource_path():
    p = resource_path("CHANGELOG.md")
    assert isinstance(p, str)
    assert "CHANGELOG.md" in p


def test_parse_changelog(tmp_path):
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(
        "## v1.0.1.12 (2026-11-29)\n- Bug fix 1\n## v1.0.1.11\n- Bug fix 2\n",
        encoding="utf-8",
    )
    parsed = parse_changelog(changelog)
    assert "v1.0.1.12" in parsed
    assert "Bug fix 1" in parsed["v1.0.1.12"]
    assert "v1.0.1.11" in parsed


def test_version_consistency():
    # Check pyproject.toml version
    root_dir = Path(__file__).resolve().parent.parent.parent
    pyproject_path = root_dir / "pyproject.toml"
    pyproject_version = None
    with open(pyproject_path, encoding="utf-8") as f:
        for line in f:
            if line.strip().startswith("version ="):
                pyproject_version = line.split("=")[1].strip().strip('"').strip("'")
                break

    assert pyproject_version == APP_VERSION
    assert APP_VERSION == "1.0.2.3"

    # Check CHANGELOG.md contains header for APP_VERSION
    changelog_path = root_dir / "CHANGELOG.md"
    parsed = parse_changelog(changelog_path)
    assert f"v{APP_VERSION}" in parsed
