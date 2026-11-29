import subprocess
import sys
import tomllib
from pathlib import Path

from media_downloader import __version__


def test_legacy_entrypoints_import_without_gui_or_missing_qt_worker():
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import tkinter,downloader,main; "
            "assert tkinter._default_root is None; "
            "assert downloader.main is main.main",
        ],
        cwd=root,
        capture_output=True,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr.decode(errors="replace")


def test_version_and_mandatory_release_assets_stay_consistent():
    root = Path(__file__).resolve().parents[1]
    config = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    assert config["project"]["version"] == __version__
    assert f"## v{__version__}" in (root / "CHANGELOG.md").read_text(encoding="utf-8")
    for name in ["app_icon.ico", "taskbar_icon.ico", "info_icon.ico", "info_icon.png"]:
        assert (root / name).is_file(), name
