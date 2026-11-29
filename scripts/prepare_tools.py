"""Prepare ignored local build tools. Aria2 remains optional; FFmpeg is bundled."""

import shutil
from pathlib import Path

import imageio_ffmpeg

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
        shutil.copy2(source, target)
        print(f"Prepared {name} from PATH.")
