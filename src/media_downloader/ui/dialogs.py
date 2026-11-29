"""Application dialogs and OS file actions."""

import os
import re
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from media_downloader.binaries import project_directory


def resource_path(name: str) -> Path:
    root = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else project_directory()
    return root / name


def center(window: tk.Toplevel, parent: tk.Misc, width: int, height: int) -> None:
    parent.update_idletasks()
    x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - height) // 2
    window.geometry(f"{width}x{height}+{x}+{y}")
    window.transient(parent)
    window.update_idletasks()
    # Tk geometry positions the frame; winfo_root* measures the client area.
    frame_x = window.winfo_rootx() - window.winfo_x()
    frame_y = window.winfo_rooty() - window.winfo_y()
    window.geometry(f"{width}x{height}+{x - frame_x}+{y - frame_y}")
    try:
        window.iconbitmap(str(resource_path("taskbar_icon.ico")))
    except tk.TclError:
        pass


def reveal_file(filename: str) -> None:
    path = Path(filename).resolve()
    if not path.is_file():
        raise OSError("Файл больше не существует.")
    if sys.platform == "win32":
        subprocess.Popen(["explorer.exe", "/select,", str(path)])
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path.parent)])


def open_directory(folder: Path) -> None:
    if not folder.is_dir():
        raise OSError("Папка ещё не создана.")
    if sys.platform == "win32":
        os.startfile(folder)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(folder)])


def parse_changelog(content: str) -> dict[str, str]:
    sections = re.split(r"(?m)^##\s+(v\d+\.\d+\.\d+(?:\.\d+)?)[^\n]*\n", content)
    return {sections[index]: sections[index + 1].strip() for index in range(1, len(sections), 2)}


class WhatNewDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Что нового")
        center(self, parent, 680, 460)
        try:
            versions = parse_changelog(resource_path("CHANGELOG.md").read_text(encoding="utf-8"))
        except OSError:
            versions = {}
        selected = tk.StringVar(value=next(iter(versions), "Нет записей"))
        selector = ttk.Combobox(
            self, textvariable=selected, values=list(versions), state="readonly"
        )
        selector.pack(fill="x", padx=16, pady=12)
        area = tk.Text(self, wrap="word", padx=16, pady=12)
        area.pack(fill="both", expand=True)
        scroll = ttk.Scrollbar(area, command=area.yview)
        scroll.pack(side="right", fill="y")
        area.configure(yscrollcommand=scroll.set)

        def show(_=None):
            area.configure(state="normal")
            area.delete("1.0", "end")
            area.insert("1.0", versions.get(selected.get(), "История изменений недоступна."))
            area.configure(state="disabled")

        selector.bind("<<ComboboxSelected>>", show)
        show()
        ttk.Button(self, text="Закрыть", command=self.destroy).pack(pady=12)


class SuccessDialog(tk.Toplevel):
    def __init__(self, parent, outputs: list[str], folder: Path):
        super().__init__(parent)
        self.title("Загрузка завершена")
        center(self, parent, 520, 200)
        ttk.Label(self, text=f"Сохранено файлов: {len(outputs)}", padding=20).pack()
        error = tk.StringVar()

        def action(callback):
            try:
                callback()
            except OSError as exc:
                error.set(str(exc))

        buttons = ttk.Frame(self)
        buttons.pack(pady=8)
        if outputs:
            ttk.Button(
                buttons,
                text="Показать файл",
                command=lambda: action(lambda: reveal_file(outputs[-1])),
            ).pack(side="left", padx=6)
        ttk.Button(
            buttons, text="Открыть папку", command=lambda: action(lambda: open_directory(folder))
        ).pack(side="left", padx=6)
        ttk.Button(buttons, text="Закрыть", command=self.destroy).pack(side="left", padx=6)
        ttk.Label(self, textvariable=error, wraplength=480).pack(padx=16)
