"""Exercise the real desktop window and optionally save a screenshot of our window."""

import argparse
import ctypes
import tempfile
import time
import tkinter as tk
from pathlib import Path

from PIL import ImageGrab

from media_downloader.models import MODE_LABELS, Mode
from media_downloader.storage import load_jobs
from media_downloader.ui.window import MainWindow


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshot", type=Path)
    args = parser.parse_args()
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    with tempfile.TemporaryDirectory(prefix="vd-ui-check-") as directory:
        root = tk.Tk()
        errors = []
        root.report_callback_exception = lambda *error: errors.append(error)
        app = MainWindow(root, Path(directory))
        root.update()
        tags = app.form.urls.bindtags()
        assert tags.index("DownloaderEdit") < tags.index("Text")
        app.form.folder.set(r"D:\Видео")
        app.form.urls.insert("1.0", "https://example.org/first\nhttps://example.org/second")
        jobs = app.add_jobs()
        assert len(jobs) == 2
        app.form.mode.set(MODE_LABELS[Mode.AUDIO])
        app.form.mode_changed()
        assert str(app.form.quality_combo.cget("state")) == "disabled"
        assert jobs[0].options.mode == Mode.ORIGINAL
        app.form.mode.set(MODE_LABELS[Mode.PROGRESSIVE])
        app.form.mode_changed()
        assert app.form.quality.get() == "720p · HD"
        assert "2160p" not in str(app.form.quality_combo.cget("values"))
        app.form.mode.set(MODE_LABELS[Mode.ORIGINAL])
        app.form.mode_changed()
        app.form.urls.insert("1.0", "https://www.youtube.com/watch?v=…")
        app._save()
        assert len(load_jobs(Path(directory) / "queue.json")) == 2
        for _ in range(10):
            root.update()
            time.sleep(0.03)
        assert app.queue.tree.winfo_height() >= 100, "Queue must remain visible"
        if args.screenshot:
            root.lift()
            root.update()
            args.screenshot.parent.mkdir(parents=True, exist_ok=True)
            x, y = root.winfo_rootx(), root.winfo_rooty()
            ImageGrab.grab(bbox=(x, y, x + root.winfo_width(), y + root.winfo_height())).save(
                args.screenshot
            )
        app.close()
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            try:
                if not root.winfo_exists():
                    break
                root.update()
                time.sleep(0.02)
            except tk.TclError:
                break
        assert not errors, errors
        assert app.controller.stopped
        print("UI smoke check passed: batch, isolated settings, modes, persistence, clean shutdown")


if __name__ == "__main__":
    main()
