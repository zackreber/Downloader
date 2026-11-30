import json
import os
import re
import sys
from pathlib import Path
from typing import Any

CONFIG_FILE = Path(os.path.expanduser("~")) / ".media_downloader_config.json"


def resource_path(relative_path: str = "") -> str:
    """Get absolute path to resource, works for dev and for PyInstaller."""
    try:
        base_path = Path(sys._MEIPASS)  # type: ignore[attr-defined]
    except Exception:
        base_path = Path(__file__).resolve().parent.parent
    if relative_path:
        return str(base_path / relative_path)
    return str(base_path)


def load_config(config_path: Path = CONFIG_FILE) -> dict[str, Any]:
    try:
        if config_path.exists():
            with open(config_path, encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {}


def save_config(data: dict[str, Any], config_path: Path = CONFIG_FILE) -> bool:
    try:
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        return True
    except (OSError, Exception) as e:
        print(f"Ошибка сохранения конфигурации: {e}")
        return False


def get_ffmpeg_dir() -> str:
    return resource_path("")


def get_changelog_path() -> str:
    return resource_path("CHANGELOG.md")


def parse_changelog(changelog_path: str | Path | None = None) -> dict[str, str]:
    path = Path(get_changelog_path()) if changelog_path is None else Path(changelog_path)

    versions_data: dict[str, str] = {}
    if path.exists():
        try:
            with open(path, encoding="utf-8") as f:
                lines = f.readlines()

            current_ver: str | None = None
            current_lines: list[str] = []

            for line in lines:
                match = re.match(r"^##\s+(v[0-9]+\.[0-9]+\.[0-9]+(?:\.[0-9]+)?)", line.strip())
                if match:
                    if current_ver:
                        versions_data[current_ver] = "".join(current_lines).strip()
                    current_ver = match.group(1)
                    current_lines = [line]
                elif current_ver:
                    current_lines.append(line)

            if current_ver:
                versions_data[current_ver] = "".join(current_lines).strip()
        except Exception:
            pass
    return versions_data
