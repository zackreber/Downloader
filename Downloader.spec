"""Single-file Windows build, including runtime tools and the existing app assets."""

import shutil
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

root = Path(SPECPATH)
ydl_data, ydl_bins, ydl_imports = collect_all("yt_dlp")
ejs_data, ejs_bins, ejs_imports = collect_all("yt_dlp_ejs")
tools = []
for name in ("ffmpeg.exe", "ffprobe.exe", "aria2c.exe", "node.exe"):
    candidate = root / "bin" / name
    if not candidate.exists():
        candidate = root / name
    if not candidate.exists():
        found = shutil.which(name)
        candidate = Path(found) if found else candidate
    if candidate.exists():
        tools.append((str(candidate), "bin"))
if not any(Path(path).name == "ffmpeg.exe" for path, _ in tools):
    raise SystemExit("FFmpeg is required for a standalone build; put it in bin/ first.")

assets = [
    (str(root / name), ".")
    for name in (
        "app_icon.ico",
        "taskbar_icon.ico",
        "info_icon.ico",
        "info_icon.png",
        "CHANGELOG.md",
        "THIRD_PARTY.md",
    )
]
license_directory = root / "licenses"
if not license_directory.is_dir():
    raise SystemExit("Run scripts/collect_licenses.py before building.")
assets.append((str(license_directory), "licenses"))
a = Analysis(
    [str(root / "downloader.py")],
    pathex=[str(root / "src")],
    binaries=ydl_bins + ejs_bins + tools,
    datas=ydl_data + ejs_data + assets,
    hiddenimports=ydl_imports + ejs_imports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["pytest", "PIL"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="downloader",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(root / "app_icon.ico"),
)
