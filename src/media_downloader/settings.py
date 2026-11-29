"""Read old settings once without modifying the legacy file."""

from pathlib import Path

from media_downloader.storage import read_json


def load_settings(directory: Path, legacy: Path | None = None) -> dict:
    settings = read_json(directory / "settings.json", {})
    if not isinstance(settings, dict):
        settings = {}
    if "folder" not in settings:
        old = read_json(legacy or Path.home() / ".media_downloader_config.json", {})
        if isinstance(old, dict) and isinstance(old.get("save_dir"), str):
            settings["folder"] = old["save_dir"]
    settings.setdefault("folder", str(Path.home() / "Downloads"))
    return settings
