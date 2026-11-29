import ctypes
import tkinter as tk

from app.ui.main_window import DownloaderApp


def main() -> None:
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "zackreber.downloader.app"
        )
    except Exception:
        pass

    root = tk.Tk()
    DownloaderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()