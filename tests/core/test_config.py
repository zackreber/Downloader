from app.config import load_config, parse_changelog, resource_path, save_config


def test_load_save_config(tmp_path):
    cfg_file = tmp_path / "config.json"
    data = {"save_dir": str(tmp_path)}
    save_config(data, cfg_file)
    loaded = load_config(cfg_file)
    assert loaded == data


def test_load_config_missing(tmp_path):
    cfg_file = tmp_path / "nonexistent.json"
    assert load_config(cfg_file) == {}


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
