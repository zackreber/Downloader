"""Prepare ignored local build tools. Aria2 remains optional; FFmpeg is bundled."""

import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg

from media_downloader.binaries import hidden_process_options, portable_binary_path

root = Path(__file__).resolve().parents[1]
(root / "bin").mkdir(exist_ok=True)
ffmpeg = root / "bin" / "ffmpeg.exe"
if not ffmpeg.exists():
    shutil.copy2(imageio_ffmpeg.get_ffmpeg_exe(), ffmpeg)
    print("Prepared FFmpeg from imageio-ffmpeg.")
for name in ("aria2c", "node"):
    source = shutil.which(name)
    target = root / "bin" / f"{name}.exe"
    if source and not target.exists():
        shutil.copy2(portable_binary_path(Path(source)), target)
        print(f"Prepared {name} from PATH.")
    if target.exists():
        subprocess.run(
            [str(target), "--version"],
            check=True,
            capture_output=True,
            timeout=10,
            **hidden_process_options(),
        )
