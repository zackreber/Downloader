import contextlib
import ctypes
import tkinter as tk

from app.ui.main_window import DownloaderApp


def main() -> None:
    # Инициализация Tkinter для PyInstaller/cx_Freeze
    try:
        root = tk.Tk()
        # Исправление путей к DLL для PyInstaller
        tk.tclappinitfix()
        root.tk.call("tk", "console")  # Отладочный вывод
    except Exception as e:
        print(f"Tkinter инициализация: {e}")

    with contextlib.suppress(Exception):
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("zackreber.downloader.app")

    DownloaderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
