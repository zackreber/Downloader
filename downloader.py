"""Source and frozen entry point, kept compatible with existing launch commands."""

import sys
from pathlib import Path

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from media_downloader import __version__ as APP_VERSION  # noqa: E402, F401
from media_downloader.app import main  # noqa: E402

if __name__ == "__main__":
    main()
