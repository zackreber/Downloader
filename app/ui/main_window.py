import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from app import APP_VERSION
from app.config import load_config, resource_path, save_config
from app.core.engine import DOWNLOAD_OPTIONS, DownloadResult, MediaDownloadEngine
from app.core.patterns import validate_url
from app.core.workers import start_download_thread
from app.ui.dialogs import SuccessDialog, WhatNewDialog
from app.ui.hotkeys import bind_entry_shortcuts


class DownloaderApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(f"Multi-Platform Downloader v{APP_VERSION}")
        self.root.geometry("700x650")
        self.root.minsize(650, 600)
        self.center_window()

        try:
            ico = resource_path("taskbar_icon.ico")
            if os.path.exists(ico):
                self.root.iconbitmap(ico)
        except Exception:
            pass

        style = ttk.Style()
        style.theme_use("clam")

        self.config = load_config()
        self.engine = MediaDownloadEngine()
        self.create_widgets()

    def center_window(self) -> None:
        """Place the main window at the center of the available screen."""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = max(0, (screen_width - width) // 2)
        y = max(0, (screen_height - height) // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def create_widgets(self) -> None:
        main_frame = ttk.Frame(self.root, padding=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(anchor=tk.W, pady=(0, 15), fill=tk.X)

        title_label = ttk.Label(
            title_frame,
            text="📥 Загрузчик медиа (YouTube, Instagram, Threads, Twitter)",
            font=("Segoe UI", 13, "bold"),
        )
        title_label.pack(side=tk.LEFT)

        version_btn = None
        try:
            icon_png_path = resource_path("info_icon.png")
            if os.path.exists(icon_png_path):
                raw_img = tk.PhotoImage(file=icon_png_path)
                w, h = raw_img.width(), raw_img.height()
                factor = max(1, w // 18, h // 18)
                self.info_icon_img = raw_img.subsample(factor, factor)
                version_btn = tk.Button(
                    title_frame,
                    image=self.info_icon_img,
                    bg="#ffffff",
                    relief=tk.FLAT,
                    command=self.open_what_new,
                    cursor="hand2",
                )
        except Exception:
            pass

        if version_btn is None:
            version_btn = tk.Button(
                title_frame,
                text="ℹ",
                bg="#3498db",
                fg="white",
                font=("Segoe UI", 10, "bold"),
                relief=tk.FLAT,
                command=self.open_what_new,
                padx=10,
            )
        version_btn.pack(side=tk.RIGHT)

        lbl_service = ttk.Label(main_frame, text="Выберите сервис:", font=("Segoe UI", 9, "bold"))
        lbl_service.pack(anchor=tk.W, pady=(0, 3))

        self.service_var = tk.StringVar(value="YouTube / Instagram")
        self.service_combo = ttk.Combobox(
            main_frame, textvariable=self.service_var, state="readonly", font=("Segoe UI", 10)
        )
        self.service_combo["values"] = ("YouTube / Instagram", "Threads", "Twitter (X)")
        self.service_combo.pack(fill=tk.X, pady=(0, 10))
        bind_entry_shortcuts(self.service_combo)

        lbl_url = ttk.Label(main_frame, text="🔗 Ссылка на медиа:", font=("Segoe UI", 9, "bold"))
        lbl_url.pack(anchor=tk.W, pady=(0, 3))

        url_frame = ttk.Frame(main_frame)
        url_frame.pack(fill=tk.X, pady=(0, 10))

        self.url_var = tk.StringVar()
        self.url_entry = tk.Entry(
            url_frame, textvariable=self.url_var, font=("Segoe UI", 10), bd=1, relief=tk.SOLID
        )
        self.url_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), ipady=3)
        bind_entry_shortcuts(self.url_entry)

        btn_paste = ttk.Button(
            url_frame, text="📋 Вставить", command=lambda: self.paste_from_clipboard(self.url_var)
        )
        btn_paste.pack(side=tk.RIGHT)

        lbl_dir = ttk.Label(main_frame, text="📁 Папка сохранения:", font=("Segoe UI", 9, "bold"))
        lbl_dir.pack(anchor=tk.W, pady=(0, 3))

        dir_frame = ttk.Frame(main_frame)
        dir_frame.pack(fill=tk.X, pady=(0, 10))

        self.dir_var = tk.StringVar(
            value=self.config.get("save_dir", os.path.expanduser("~/Downloads"))
        )
        self.dir_entry = tk.Entry(
            dir_frame, textvariable=self.dir_var, font=("Segoe UI", 10), bd=1, relief=tk.SOLID
        )
        self.dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), ipady=3)
        bind_entry_shortcuts(self.dir_entry)

        btn_browse = ttk.Button(dir_frame, text="📁 Обзор...", command=self.select_directory)
        btn_browse.pack(side=tk.RIGHT)

        options_frame = ttk.Frame(main_frame)
        options_frame.pack(fill=tk.X, pady=(0, 10))

        opt_f = ttk.Frame(options_frame)
        opt_f.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(opt_f, text="Вариант скачивания:", font=("Segoe UI", 9, "bold")).pack(
            anchor=tk.W, pady=(0, 3)
        )
        self.option_var = tk.StringVar(value=DOWNLOAD_OPTIONS[0])
        self.option_combo = ttk.Combobox(
            opt_f,
            textvariable=self.option_var,
            values=DOWNLOAD_OPTIONS,
            state="readonly",
            font=("Segoe UI", 10),
        )
        self.option_combo.pack(fill=tk.X)
        bind_entry_shortcuts(self.option_combo)

        self.download_btn = tk.Button(
            main_frame,
            text="⬇ СКАЧАТЬ",
            bg="#27ae60",
            fg="white",
            font=("Segoe UI", 12, "bold"),
            relief=tk.FLAT,
            command=self.start_download,
        )
        self.download_btn.pack(fill=tk.X, pady=(10, 10), ipady=6)

        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))

        ttk.Label(main_frame, text="Лог выполнения:", font=("Segoe UI", 9, "bold")).pack(
            anchor=tk.W, pady=(0, 3)
        )
        log_f = ttk.Frame(main_frame)
        log_f.pack(fill=tk.BOTH, expand=True)
        self.log_text = tk.Text(log_f, wrap=tk.WORD, font=("Consolas", 9), bg="#f8f9fa")
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(log_f, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        bind_entry_shortcuts(self.log_text)

    def open_what_new(self) -> None:
        WhatNewDialog(self.root)

    def paste_from_clipboard(self, var: tk.StringVar) -> None:
        try:
            clipboard = self.root.clipboard_get()
            if clipboard:
                var.set(clipboard.strip())
                self.log("📋 Ссылка вставлена.")
        except Exception:
            messagebox.showinfo("Буфер обмена", "Буфер обмена пуст.")

    def select_directory(self) -> None:
        d = filedialog.askdirectory(initialdir=self.dir_var.get())
        if d:
            self.dir_var.set(d)
            self.config["save_dir"] = d
            save_config(self.config)

    def log(self, msg: str) -> None:
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)

    def start_download(self) -> None:
        url = self.url_var.get().strip()
        service = self.service_var.get()
        if not url:
            messagebox.showwarning("Внимание", "Введите ссылку!")
            return
        if not validate_url(url, service):
            messagebox.showerror(
                "Ошибка валидации",
                f"Введенная ссылка не соответствует выбранному сервису: '{service}'."
                "\nПроверьте правильность выбранного сервиса или ссылки.",
            )
            return

        save_path = self.dir_var.get().strip()
        if not os.path.isdir(save_path):
            messagebox.showwarning("Внимание", "Выбранный путь не является доступной папкой!")
            return

        self.config["save_dir"] = save_path
        save_config(self.config)
        self.download_btn.config(state=tk.DISABLED, bg="#bdc3c7")
        self.progress_var.set(0)
        self.log(f"--- Начало загрузки ({service}): {url} ---")

        start_download_thread(
            self.engine,
            url=url,
            save_path=save_path,
            option=self.option_var.get(),
            service=service,
            on_progress=lambda p: self.root.after(0, lambda val=p: self.progress_var.set(val)),
            on_log=lambda m: self.root.after(0, lambda msg=m: self.log(msg)),
            on_success=lambda res: self.root.after(0, lambda r=res: self.on_download_success(r)),
            on_error=lambda err: self.root.after(0, lambda e=err: self.on_download_error(e)),
        )

    def on_download_success(self, result: DownloadResult) -> None:
        self.progress_var.set(100)
        self.log(f"✅ {result.message}")
        self.download_btn.config(state=tk.NORMAL, bg="#27ae60")
        SuccessDialog(self.root, result.message, result.save_path, result.downloaded_file)

    def on_download_error(self, err_msg: str) -> None:
        self.log(f"❌ Ошибка: {err_msg}")
        self.download_btn.config(state=tk.NORMAL, bg="#27ae60")
        messagebox.showerror("Ошибка загрузки", err_msg)
