import os
import sys
import json
import re
import threading
import ctypes
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import yt_dlp

# Set AppUserModelID so Windows displays the correct taskbar icon instead of python default
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("zackreber.downloader.app")
except Exception:
    pass

APP_VERSION = "1.0.1.12"
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".media_downloader_config.json")

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

def load_config():
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception:
        pass
    return {}

def save_config(data):
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception:
        pass

def get_ffmpeg_dir():
    return resource_path("")

def get_changelog_path():
    return resource_path("CHANGELOG.md")

def parse_changelog():
    changelog_path = get_changelog_path()
    versions_data = {}
    if os.path.exists(changelog_path):
        try:
            with open(changelog_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            current_ver = None
            current_lines = []
            
            for line in lines:
                match = re.match(r'^##\s+(v[0-9]+\.[0-9]+\.[0-9]+(?:\.[0-9]+)?)', line.strip())
                if match:
                    if current_ver:
                        versions_data[current_ver] = "".join(current_lines).strip()
                    current_ver = match.group(1)
                    current_lines = [line]
                elif current_ver:
                    current_lines.append(line)
            
            if current_ver:
                versions_data[current_ver] = "".join(current_lines).strip()
        except Exception:
            pass
    return versions_data

def bind_entry_shortcuts(entry):
    """ Robust global-safe entry shortcut binding to prevent closures loss """
    def select_all(e):
        entry.select_range(0, tk.END)
        entry.icursor(tk.END)
        return "break"

    def copy_text(e):
        try:
            selected = entry.selection_get()
            entry.clipboard_clear()
            entry.clipboard_append(selected)
        except Exception:
            pass
        return "break"

    def paste_text(e):
        try:
            clipboard = entry.winfo_toplevel().clipboard_get()
            if clipboard:
                try:
                    entry.delete(tk.SEL_FIRST, tk.SEL_LAST)
                except tk.TclError:
                    pass
                entry.insert(tk.INSERT, clipboard)
        except Exception:
            pass
        return "break"

    def cut_text(e):
        try:
            selected = entry.selection_get()
            entry.clipboard_clear()
            entry.clipboard_append(selected)
            try:
                entry.delete(tk.SEL_FIRST, tk.SEL_LAST)
            except tk.TclError:
                pass
        except Exception:
            pass
        return "break"

    entry.bind("<Control-a>", select_all)
    entry.bind("<Control-A>", select_all)
    entry.bind("<Control-c>", copy_text)
    entry.bind("<Control-C>", copy_text)
    entry.bind("<Control-v>", paste_text)
    entry.bind("<Control-V>", paste_text)
    entry.bind("<Control-x>", cut_text)
    entry.bind("<Control-X>", cut_text)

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

        lbl = ttk.Label(top_frame, text="Выберите версию:", font=('Segoe UI', 10, 'bold'))
        lbl.pack(side=tk.LEFT, padx=(0, 10))

        self.versions_data = parse_changelog()
        self.version_list = list(self.versions_data.keys())
        if not self.version_list:
            self.version_list = [f"v{APP_VERSION}"]
            self.versions_data[f"v{APP_VERSION}"] = "CHANGELOG.md не найден или пуст."

        self.selected_version = tk.StringVar(value=self.version_list[0])
        self.version_combo = ttk.Combobox(top_frame, textvariable=self.selected_version, values=self.version_list, state="readonly", font=('Segoe UI', 10), width=15)
        self.version_combo.pack(side=tk.LEFT)
        self.version_combo.bind("<<ComboboxSelected>>", self.on_version_selected)

        text_frame = ttk.Frame(frame)
        text_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))

        self.text_area = tk.Text(text_frame, wrap=tk.WORD, font=('Consolas', 10), bg="#ffffff")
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
            font=('Segoe UI', 10, 'bold'),
            relief=tk.FLAT,
            command=self.destroy,
            padx=20, pady=5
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

        msg_label = ttk.Label(frame, text=message, font=('Segoe UI', 10), wraplength=360)
        msg_label.pack(pady=(0, 15))

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X)

        if self.downloaded_file and os.path.exists(self.downloaded_file):
            focus_btn = tk.Button(
                btn_frame, 
                text="🎯 Показать файл", 
                bg="#e67e22", 
                fg="white", 
                font=('Segoe UI', 9, 'bold'),
                relief=tk.FLAT,
                command=self.focus_file,
                padx=8, pady=5
            )
            focus_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))

        open_btn = tk.Button(
            btn_frame, 
            text="📁 Папка", 
            bg="#3498db", 
            fg="white", 
            font=('Segoe UI', 9, 'bold'),
            relief=tk.FLAT,
            command=self.open_folder,
            padx=8, pady=5
        )
        open_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(3, 3))

        ok_btn = tk.Button(
            btn_frame, 
            text="ОК", 
            bg="#27ae60", 
            fg="white", 
            font=('Segoe UI', 9, 'bold'),
            relief=tk.FLAT,
            command=self.destroy,
            padx=8, pady=5
        )
        ok_btn.pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(3, 0))

    def open_folder(self):
        try:
            if os.path.exists(self.folder_path):
                os.startfile(self.folder_path)
        except Exception:
            pass
        self.destroy()

    def focus_file(self):
        try:
            if self.downloaded_file and os.path.exists(self.downloaded_file):
                # /select, <filepath> highlights the file in Windows Explorer
                import subprocess
                subprocess.run(f'explorer /select,"{os.path.normpath(self.downloaded_file)}"')
            elif os.path.exists(self.folder_path):
                os.startfile(self.folder_path)
        except Exception:
            pass
        self.destroy()

class DownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"Multi-Platform Downloader v{APP_VERSION}")
        self.root.geometry("700x700")
        self.root.minsize(650, 650)

        try:
            icon_path = resource_path("taskbar_icon.ico")
            if os.path.exists(icon_path):
                self.root.iconbitmap(icon_path)
        except Exception:
            pass

        style = ttk.Style()
        style.theme_use('clam')

        self.config = load_config()
        self.create_widgets()

    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(anchor=tk.W, pady=(0, 15), fill=tk.X)

        title_label = ttk.Label(title_frame, text="📥 Загрузчик медиа (YouTube, Instagram, Threads, Twitter)", font=('Segoe UI', 13, 'bold'))
        title_label.pack(side=tk.LEFT)

        try:
            icon_png_path = resource_path("info_icon.png")
            if os.path.exists(icon_png_path):
                raw_img = tk.PhotoImage(file=icon_png_path)
                w, h = raw_img.width(), raw_img.height()
                factor = max(1, w // 18, h // 18)
                self.info_icon_img = raw_img.subsample(factor, factor)
                version_btn = tk.Button(title_frame, image=self.info_icon_img, bg="#ffffff", relief=tk.FLAT, command=self.open_what_new, cursor="hand2")
            else:
                version_btn = tk.Button(title_frame, text="ℹ", bg="#3498db", fg="white", font=('Segoe UI', 10, 'bold'), relief=tk.FLAT, command=self.open_what_new, padx=10)
        except Exception:
            version_btn = tk.Button(title_frame, text="ℹ", bg="#3498db", fg="white", font=('Segoe UI', 10, 'bold'), relief=tk.FLAT, command=self.open_what_new, padx=10)
        version_btn.pack(side=tk.RIGHT)

        lbl_service = ttk.Label(main_frame, text="Выберите сервис:", font=('Segoe UI', 9, 'bold'))
        lbl_service.pack(anchor=tk.W, pady=(0, 3))
        
        self.service_var = tk.StringVar(value="YouTube / Instagram")
        self.service_combo = ttk.Combobox(main_frame, textvariable=self.service_var, state="readonly", font=('Segoe UI', 10))
        self.service_combo['values'] = ("YouTube / Instagram", "Threads", "Twitter (X)")
        self.service_combo.pack(fill=tk.X, pady=(0, 10))
        bind_entry_shortcuts(self.service_combo)

        lbl_url = ttk.Label(main_frame, text="🔗 Ссылка на медиа:", font=('Segoe UI', 9, 'bold'))
        lbl_url.pack(anchor=tk.W, pady=(0, 3))

        url_frame = ttk.Frame(main_frame)
        url_frame.pack(fill=tk.X, pady=(0, 10))

        self.url_var = tk.StringVar()
        self.url_entry = tk.Entry(url_frame, textvariable=self.url_var, font=('Segoe UI', 10), bd=1, relief=tk.SOLID)
        self.url_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), ipady=3)
        bind_entry_shortcuts(self.url_entry)

        btn_paste = ttk.Button(url_frame, text="📋 Вставить", command=lambda: self.paste_from_clipboard(self.url_var))
        btn_paste.pack(side=tk.RIGHT)

        lbl_dir = ttk.Label(main_frame, text="📁 Папка сохранения:", font=('Segoe UI', 9, 'bold'))
        lbl_dir.pack(anchor=tk.W, pady=(0, 3))

        dir_frame = ttk.Frame(main_frame)
        dir_frame.pack(fill=tk.X, pady=(0, 10))

        self.dir_var = tk.StringVar(value=self.config.get("save_dir", os.path.expanduser("~/Downloads")))
        self.dir_entry = tk.Entry(dir_frame, textvariable=self.dir_var, font=('Segoe UI', 10), bd=1, relief=tk.SOLID)
        self.dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), ipady=3)
        bind_entry_shortcuts(self.dir_entry)

        btn_browse = ttk.Button(dir_frame, text="📁 Обзор...", command=self.select_directory)
        btn_browse.pack(side=tk.RIGHT)

        options_frame = ttk.Frame(main_frame)
        options_frame.pack(fill=tk.X, pady=(0, 10))

        mode_f = ttk.Frame(options_frame); mode_f.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        ttk.Label(mode_f, text="Режим обработки:", font=('Segoe UI', 9, 'bold')).pack(anchor=tk.W, pady=(0, 3))
        self.mode_var = tk.StringVar(value="Стандартный")
        self.mode_combo = ttk.Combobox(mode_f, textvariable=self.mode_var, values=("Стандартный", "Плейлист / Пакетный", "Только информация"), state="readonly", font=('Segoe UI', 10))
        self.mode_combo.pack(fill=tk.X)
        bind_entry_shortcuts(self.mode_combo)

        opt_f = ttk.Frame(options_frame); opt_f.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(10, 0))
        ttk.Label(opt_f, text="Вариант скачивания:", font=('Segoe UI', 9, 'bold')).pack(anchor=tk.W, pady=(0, 3))
        self.option_var = tk.StringVar(value="Лучшее качество (Видео+Аудио)")
        self.option_combo = ttk.Combobox(opt_f, textvariable=self.option_var, values=("Лучшее качество (Видео+Аудио)", "1080p (Full HD)", "720p (HD)", "Только видео (без звука)", "Только аудио (MP3)", "Фото / Обложка"), state="readonly", font=('Segoe UI', 10))
        self.option_combo.pack(fill=tk.X)
        bind_entry_shortcuts(self.option_combo)

        self.download_btn = tk.Button(main_frame, text="⬇ СКАЧАТЬ", bg="#27ae60", fg="white", font=('Segoe UI', 12, 'bold'), relief=tk.FLAT, command=self.start_download)
        self.download_btn.pack(fill=tk.X, pady=(10, 10), ipady=6)

        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))

        ttk.Label(main_frame, text="Лог выполнения:", font=('Segoe UI', 9, 'bold')).pack(anchor=tk.W, pady=(0, 3))
        log_f = ttk.Frame(main_frame)
        log_f.pack(fill=tk.BOTH, expand=True)
        self.log_text = tk.Text(log_f, wrap=tk.WORD, font=('Consolas', 9), bg="#f8f9fa")
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(log_f, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        bind_entry_shortcuts(self.log_text)

    def open_what_new(self): WhatNewDialog(self.root)

    def paste_from_clipboard(self, var):
        try:
            clipboard = self.root.clipboard_get()
            if clipboard: var.set(clipboard.strip()); self.log("📋 Ссылка вставлена.")
        except Exception: messagebox.showinfo("Буфер обмена", "Буфер обмена пуст.")

    def select_directory(self):
        d = filedialog.askdirectory(initialdir=self.dir_var.get())
        if d: self.dir_var.set(d); self.config["save_dir"] = d; save_config(self.config)

    def log(self, msg): self.log_text.insert(tk.END, msg + "\n"); self.log_text.see(tk.END)

    def validate_url(self, url, service):
        service_patterns = {
            "YouTube / Instagram": [r"youtube\.com", r"youtu\.be", r"instagram\.com"],
            "Threads": [r"threads\.net", r"threads\.com"],
            "Twitter (X)": [r"twitter\.com", r"x\.com", r"t\.co"]
        }
        patterns = service_patterns.get(service, [])
        for p in patterns:
            if re.search(p, url, re.IGNORECASE): return True
        return False

    def start_download(self):
        url = self.url_var.get().strip()
        service = self.service_var.get()
        if not url: messagebox.showwarning("Внимание", "Введите ссылку!"); return
        if not self.validate_url(url, service):
            messagebox.showerror("Ошибка валидации", f"Введенная ссылка не соответствует выбранному сервису: '{service}'.\nПроверьте правильность выбранного сервиса или ссылки.")
            return

        save_path = self.dir_var.get().strip()
        if not os.path.exists(save_path): messagebox.showwarning("Внимание", "Путь не существует!"); return

        self.config["save_dir"] = save_path
        save_config(self.config)
        self.download_btn.config(state=tk.DISABLED, bg="#bdc3c7")
        self.progress_var.set(0)
        self.log(f"--- Начало загрузки ({service}): {url} ---")
        
        t = threading.Thread(target=self.download_worker, args=(url, save_path, self.mode_var.get(), self.option_var.get(), service))
        t.daemon = True; t.start()

    def download_worker(self, url, save_path, mode, option, service):
        try:
            downloaded_file = None
            if service == "YouTube / Instagram":
                downloaded_file = self.download_youtube_instagram(url, save_path, mode, option)
            elif service == "Threads":
                downloaded_file = self.download_threads(url, save_path, mode, option)
            elif service == "Twitter (X)":
                downloaded_file = self.download_twitter(url, save_path, mode, option)
            else:
                raise Exception("Неизвестный сервис")
        except Exception as e:
            self.root.after(0, lambda: self.on_download_error(str(e)))

    def download_youtube_instagram(self, url, save_path, mode, option):
        ydl_opts = self.get_common_ydl_opts(save_path, mode, option)
        ydl_opts.update({'socket_timeout': 30, 'retries': 10, 'fragment_retries': 10})
        
        last_file = None
        def hook(d):
            nonlocal last_file
            self.progress_hook(d)
            if d['status'] == 'finished':
                last_file = d.get('filename')

        ydl_opts['progress_hooks'] = [hook]

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            self.root.after(0, lambda: self.log("Получение информации (YouTube / Instagram)..."))
            info = ydl.extract_info(url, download=True)
            if not last_file and info:
                if 'requested_downloads' in info and info['requested_downloads']:
                    last_file = info['requested_downloads'][0].get('filepath')
                else:
                    last_file = ydl.prepare_filename(info)

        self.root.after(0, lambda: self.on_download_success("Загрузка (YouTube / Instagram) успешно завершена!", save_path, last_file))
        return last_file

    def download_threads(self, url, save_path, mode, option):
        ydl_opts = self.get_common_ydl_opts(save_path, mode, option)
        ydl_opts.update({'socket_timeout': 30, 'retries': 10})
        
        last_file = None
        def hook(d):
            nonlocal last_file
            self.progress_hook(d)
            if d['status'] == 'finished':
                last_file = d.get('filename')

        ydl_opts['progress_hooks'] = [hook]

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            self.root.after(0, lambda: self.log("Получение информации (Threads)..."))
            info = ydl.extract_info(url, download=True)
            if not last_file and info:
                if 'requested_downloads' in info and info['requested_downloads']:
                    last_file = info['requested_downloads'][0].get('filepath')
                else:
                    last_file = ydl.prepare_filename(info)

        self.root.after(0, lambda: self.on_download_success("Загрузка (Threads) успешно завершена!", save_path, last_file))
        return last_file

    def download_twitter(self, url, save_path, mode, option):
        ydl_opts = self.get_common_ydl_opts(save_path, mode, option)
        # Twitter (X) sometimes requires special client options or bypassing Nitter/guest tokens
        ydl_opts.update({
            'socket_timeout': 30,
            'retries': 10,
            'extractor_args': {'twitter': {'api': ['graphql']}}
        })
        
        last_file = None
        def hook(d):
            nonlocal last_file
            self.progress_hook(d)
            if d['status'] == 'finished':
                last_file = d.get('filename')

        ydl_opts['progress_hooks'] = [hook]

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            self.root.after(0, lambda: self.log("Получение информации (Twitter / X)..."))
            info = ydl.extract_info(url, download=True)
            if not last_file and info:
                if 'requested_downloads' in info and info['requested_downloads']:
                    last_file = info['requested_downloads'][0].get('filepath')
                else:
                    last_file = ydl.prepare_filename(info)

        self.root.after(0, lambda: self.on_download_success("Загрузка (Twitter / X) успешно завершена!", save_path, last_file))
        return last_file

    def get_common_ydl_opts(self, save_path, mode, option):
        ydl_opts = {
            'outtmpl': os.path.join(save_path, '%(title)s.%(ext)s'),
            'progress_hooks': [self.progress_hook],
            'quiet': True, 
            'no_warnings': True,
            'nocheckcertificate': True,
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'http_headers': {'Accept-Language': 'en-US,en;q=0.9', 'Referer': 'https://www.google.com/'}
        }
        ffmpeg_dir = get_ffmpeg_dir()
        if ffmpeg_dir: ydl_opts['ffmpeg_location'] = ffmpeg_dir
        
        if mode == "Только информация": ydl_opts['simulate'] = True
        
        if "1080p" in option: ydl_opts['format'] = 'bestvideo[height<=1080]+bestaudio/best'
        elif "720p" in option: ydl_opts['format'] = 'bestvideo[height<=720]+bestaudio/best'
        elif "Только видео" in option: ydl_opts['format'] = 'bestvideo'
        elif "Только аудио" in option: 
            ydl_opts.update({'format': 'bestaudio/best', 'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192'}]})
        elif "Фото" in option: ydl_opts.update({'writethumbnail': True, 'skip_download': True})
        else: ydl_opts['format'] = 'bestvideo+bestaudio/best'
        
        return ydl_opts

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            try:
                p = float(d.get('_percent_str', '0%').replace('%', ''))
                self.root.after(0, lambda: self.progress_var.set(p))
            except: pass
        elif d['status'] == 'finished': self.root.after(0, lambda: self.log("Обработка..."))

    def on_download_success(self, msg, path, downloaded_file=None):
        self.progress_var.set(100); self.log(f"✅ {msg}")
        self.download_btn.config(state=tk.NORMAL, bg="#27ae60")
        SuccessDialog(self.root, msg, path, downloaded_file)

    def on_download_error(self, err):
        self.log(f"❌ Ошибка: {err}")
        self.download_btn.config(state=tk.NORMAL, bg="#27ae60")
        messagebox.showerror("Ошибка загрузки", err)

if __name__ == "__main__":
    root = tk.Tk(); app = DownloaderApp(root); root.mainloop()
