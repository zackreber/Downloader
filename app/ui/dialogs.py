import contextlib
import os
import platform
import subprocess
import tkinter as tk
from tkinter import ttk

from app import APP_VERSION
from app.config import parse_changelog, resource_path


def open_folder_path(path: str) -> None:
    if not os.path.exists(path):
        return
    system = platform.system()
    if system == "Windows":
        os.startfile(path)
    elif system == "Darwin":
        subprocess.run(["open", path], check=False)
    else:
        subprocess.run(["xdg-open", path], check=False)


class WhatNewDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Что нового (Changelog)")
        self.geometry("480x400")
        self.resizable(False, False)

        try:
            icon_path = resource_path("info_icon.ico")
            if os.path.exists(icon_path):
                self.iconbitmap(icon_path)
        except Exception:
            pass

        self.transient(parent)
        self.grab_set()

        dialog_w = 480
        dialog_h = 400

        parent.update_idletasks()
        parent_x = parent.winfo_rootx()
        parent_y = parent.winfo_rooty()
        parent_w = parent.winfo_width()
        parent_h = parent.winfo_height()

        x = parent_x + (parent_w - dialog_w) // 2
        y = parent_y + (parent_h - dialog_h) // 2
        self.geometry(f"{dialog_w}x{dialog_h}+{x}+{y}")

        frame = ttk.Frame(self, padding=15)
        frame.pack(fill=tk.BOTH, expand=True)

        top_frame = ttk.Frame(frame)
        top_frame.pack(fill=tk.X, pady=(0, 10))

        lbl = ttk.Label(top_frame, text="Выберите версию:", font=("Segoe UI", 10, "bold"))
        lbl.pack(side=tk.LEFT, padx=(0, 10))

        self.versions_data = parse_changelog()
        self.version_list = list(self.versions_data.keys())
        if not self.version_list:
            self.version_list = [f"v{APP_VERSION}"]
            self.versions_data[f"v{APP_VERSION}"] = "CHANGELOG.md не найден или пуст."

        self.selected_version = tk.StringVar(value=self.version_list[0])
        self.version_combo = ttk.Combobox(
            top_frame,
            textvariable=self.selected_version,
            values=self.version_list,
            state="readonly",
            font=("Segoe UI", 10),
            width=15,
        )
        self.version_combo.pack(side=tk.LEFT)
        self.version_combo.bind("<<ComboboxSelected>>", self.on_version_selected)

        text_frame = ttk.Frame(frame)
        text_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))

        self.text_area = tk.Text(text_frame, wrap=tk.WORD, font=("Consolas", 10), bg="#ffffff")
        self.text_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.text_area.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_area.configure(yscrollcommand=scrollbar.set)

        self.update_text_for_version(self.version_list[0])

        close_btn = tk.Button(
            frame,
            text="Закрыть",
            bg="#27ae60",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            command=self.destroy,
            padx=20,
            pady=5,
        )
        close_btn.pack(anchor=tk.E)

    def on_version_selected(self, event):
        ver = self.selected_version.get()
        self.update_text_for_version(ver)

    def update_text_for_version(self, ver):
        self.text_area.config(state=tk.NORMAL)
        self.text_area.delete("1.0", tk.END)
        content = self.versions_data.get(ver, "Информация о версии не найдена.")
        self.text_area.insert(tk.END, content)
        self.text_area.config(state=tk.DISABLED)


class SuccessDialog(tk.Toplevel):
    def __init__(self, parent, message, folder_path, downloaded_file=None):
        super().__init__(parent)
        self.title("Успех")
        self.resizable(False, False)
        self.folder_path = folder_path
        self.downloaded_file = downloaded_file

        try:
            icon_path = resource_path("taskbar_icon.ico")
            if os.path.exists(icon_path):
                self.iconbitmap(icon_path)
        except Exception:
            pass

        self.transient(parent)
        self.grab_set()

        dialog_w = 400
        dialog_h = 190

        parent.update_idletasks()
        parent_x = parent.winfo_rootx()
        parent_y = parent.winfo_rooty()
        parent_w = parent.winfo_width()
        parent_h = parent.winfo_height()

        x = parent_x + (parent_w - dialog_w) // 2
        y = parent_y + (parent_h - dialog_h) // 2
        self.geometry(f"{dialog_w}x{dialog_h}+{x}+{y}")

        frame = ttk.Frame(self, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        msg_label = ttk.Label(frame, text=message, font=("Segoe UI", 10), wraplength=360)
        msg_label.pack(pady=(0, 15))

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X)

        if self.downloaded_file and os.path.exists(self.downloaded_file):
            focus_btn = tk.Button(
                btn_frame,
                text="🎯 Показать файл",
                bg="#e67e22",
                fg="white",
                font=("Segoe UI", 9, "bold"),
                relief=tk.FLAT,
                command=self.focus_file,
                padx=8,
                pady=5,
            )
            focus_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))

        open_btn = tk.Button(
            btn_frame,
            text="📁 Папка",
            bg="#3498db",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            command=self.open_folder,
            padx=8,
            pady=5,
        )
        open_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(3, 3))

        ok_btn = tk.Button(
            btn_frame,
            text="ОК",
            bg="#27ae60",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            command=self.destroy,
            padx=8,
            pady=5,
        )
        ok_btn.pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(3, 0))

    def open_folder(self):
        with contextlib.suppress(Exception):
            open_folder_path(self.folder_path)
        self.destroy()

    def focus_file(self):
        with contextlib.suppress(Exception):
            if self.downloaded_file and os.path.exists(self.downloaded_file):
                if platform.system() == "Windows":
                    subprocess.run(
                        [
                            "explorer",
                            "/select",
                            os.path.normpath(self.downloaded_file),
                        ],
                        check=False,
                    )
                else:
                    open_folder_path(self.folder_path)
            elif os.path.exists(self.folder_path):
                open_folder_path(self.folder_path)
        self.destroy()
