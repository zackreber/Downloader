"""Collect installed runtime notices for the portable build."""

import shutil
import sys
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

root = Path(__file__).resolve().parents[1]
destination = root / "licenses"
for package in (
    "yt-dlp",
    "yt-dlp-ejs",
    "psutil",
    "requests",
    "urllib3",
    "certifi",
    "charset-normalizer",
    "idna",
    "brotli",
    "mutagen",
    "pycryptodomex",
    "websockets",
):
    try:
        dist = distribution(package)
    except PackageNotFoundError:
        continue
    for entry in dist.files or []:
        name = Path(str(entry)).name
        if not name.lower().startswith(("license", "copying", "notice")):
            continue
        source = Path(dist.locate_file(entry))
        if source.is_file():
            folder = destination / package
            folder.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, folder / name)
python_license = Path(sys.base_prefix) / "LICENSE.txt"
if python_license.is_file():
    (destination / "python").mkdir(parents=True, exist_ok=True)
    shutil.copy2(python_license, destination / "python" / "LICENSE.txt")
