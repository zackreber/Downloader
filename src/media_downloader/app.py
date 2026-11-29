from __future__ import annotations

import sys


def main() -> None:
    # Keep the frozen child free of UI imports and windows. Console streams are absent
    # in a windowed executable; reattach to the inherited pipes for yt-dlp's protocol.
    if len(sys.argv) > 1 and sys.argv[1] == "--yt-dlp-worker":
        if sys.platform == "win32" and getattr(sys, "frozen", False):
            import ctypes
            import msvcrt
            import os
            from ctypes import wintypes

            get_handle = ctypes.windll.kernel32.GetStdHandle
            get_handle.argtypes = [wintypes.DWORD]
            get_handle.restype = wintypes.HANDLE

            for name, handle_id, flags in (
                ("stdout", -11, os.O_WRONLY),
                ("stderr", -12, os.O_WRONLY),
            ):
                handle = get_handle(handle_id)
                if handle not in (0, -1):
                    descriptor = msvcrt.open_osfhandle(handle, flags)
                    setattr(sys, name, os.fdopen(descriptor, "w", encoding="utf-8", buffering=1))
        import yt_dlp

        yt_dlp.main(sys.argv[2:])
        return
    import tkinter as tk
    from tkinter import messagebox

    from media_downloader.instance import InstanceLock
    from media_downloader.storage import data_directory
    from media_downloader.ui.window import MainWindow

    if sys.platform == "win32":
        import ctypes

        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "zackreber.downloader.app"
            )
        except OSError:
            pass
    root = tk.Tk()
    lock = InstanceLock(data_directory() / "app.lock")
    if not lock.acquire():
        root.withdraw()
        messagebox.showinfo("Downloader", "Приложение уже запущено.", parent=root)
        root.destroy()
        lock.close()
        return
    try:
        MainWindow(root)
        root.mainloop()
    finally:
        lock.close()
