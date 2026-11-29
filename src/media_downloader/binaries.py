from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


def project_directory() -> Path:
    return Path(__file__).resolve().parents[2]


def portable_binary_path(path: Path) -> Path:
    """Chocolatey's launcher needs sidecars; package the actual Aria2 executable."""
    chocolatey = Path(os.environ.get("ChocolateyInstall", "C:/ProgramData/chocolatey"))
    if (
        path.name.lower() == "aria2c.exe"
        and path.parent.resolve() == (chocolatey / "bin").resolve()
    ):
        candidates = sorted((chocolatey / "lib" / "aria2" / "tools").rglob("aria2c.exe"))
        if candidates:
            return candidates[0]
    return path


def find_binary(name: str) -> Path | None:
    filename = name + (".exe" if os.name == "nt" else "")
    roots = []
    if getattr(sys, "frozen", False):
        roots.extend([Path(sys.executable).parent, Path(sys._MEIPASS)])
    else:
        roots.append(project_directory())
    for root in roots:
        for directory in (root / "bin", root):
            candidate = directory / filename
            if candidate.is_file():
                return candidate
    found = shutil.which(name)
    return portable_binary_path(Path(found)) if found else None


@dataclass(frozen=True)
class Binaries:
    ffmpeg: Path | None
    aria2: Path | None
    js_runtime: Path | None = None

    @classmethod
    def discover(cls) -> Binaries:
        return cls(find_binary("ffmpeg"), find_binary("aria2c"), find_binary("node"))


def hidden_process_options() -> dict:
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


def probe_encoder(ffmpeg: Path) -> str:
    """A compiled encoder is not proof of installed hardware/drivers."""
    for encoder in ("h264_nvenc", "h264_qsv", "h264_amf"):
        try:
            result = subprocess.run(
                [
                    str(ffmpeg),
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=size=128x128:rate=1",
                    "-frames:v",
                    "1",
                    "-an",
                    "-c:v",
                    encoder,
                    "-f",
                    "null",
                    "-",
                ],
                capture_output=True,
                timeout=8,
                **hidden_process_options(),
            )
            if result.returncode == 0:
                return encoder
        except (OSError, subprocess.TimeoutExpired):
            continue
    return "libx264"
