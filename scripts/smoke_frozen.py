"""Launch the actual Windows build with isolated settings, then close its own window."""

import ctypes
import json
import os
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes
from pathlib import Path

import psutil

from media_downloader.binaries import hidden_process_options


def main():
    executable = Path(sys.argv[1]).resolve()
    user32 = ctypes.windll.user32
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    with tempfile.TemporaryDirectory(prefix="vd-frozen-ui-") as directory:
        environment = dict(os.environ, MEDIA_DOWNLOADER_DATA_DIR=directory)
        process = subprocess.Popen([str(executable)], env=environment, **hidden_process_options())
        try:
            windows = []

            @callback_type
            def visit(hwnd, _):
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value in {
                    process.pid,
                    *(p.pid for p in psutil.Process(process.pid).children(recursive=True)),
                }:
                    title = ctypes.create_unicode_buffer(256)
                    user32.GetWindowTextW(hwnd, title, 256)
                    if "Downloader" in title.value:
                        windows.append(hwnd)
                return True

            deadline = time.monotonic() + 45
            while not windows and time.monotonic() < deadline:
                assert process.poll() is None, "Executable exited before opening its window"
                user32.EnumWindows(visit, 0)
                time.sleep(0.1)
            assert windows, "No main window found"
            user32.PostMessageW(windows[0], 0x0010, 0, 0)  # WM_CLOSE to this process only.
            assert process.wait(timeout=15) == 0
            assert json.loads((Path(directory) / "queue.json").read_text(encoding="utf-8")) == []
            assert (Path(directory) / "settings.json").is_file()
            print("Frozen UI check passed: main window, queue persistence, clean exit")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=10)


if __name__ == "__main__":
    main()
