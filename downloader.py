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

APP_VERSION = "1.0.1.8"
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
    def __init__(self, parent, message, folder_path):
        super().__init__(parent)
        self.title("Успех")
        self.resizable(False, False)
        self.folder_path = folder_path
        
        try:
            icon_path = resource_path("taskbar_icon.ico")
            if os.path.exists(icon_path):
                self.iconbitmap(icon_path)
        except Exception:
            pass

        self.transient(parent)
        self.grab_set()

        dialog_w = 380
        dialog_h = 180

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

        msg_label = ttk.Label(frame, text=message, font=('Segoe UI', 10), wraplength=340)
        msg_label.pack(pady=(0, 20))

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X)

        open_btn = tk.Button(
            btn_frame, 
            text="📁 Открыть папку", 
            bg="#3498db", 
            fg="white", 
            font=('Segoe UI', 10, 'bold'),
            relief=tk.FLAT,
            command=self.open_folder,
            padx=10, pady=5
        )
        open_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5))

        ok_btn = tk.Button(
            btn_frame, 
            text="ОК", 
            bg="#27ae60", 
            fg="white", 
            font=('Segoe UI', 10, 'bold'),
            relief=tk.FLAT,
            command=self.destroy,
            padx=10, pady=5
        )
        ok_btn.pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(5, 0))

    def open_folder(self):
        try:
            if os.path.exists(self.folder_path):
                os.startfile(self.folder_path)
        except Exception:
            pass
        self.destroy()

class DownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"Multi-Platform Downloader v{APP_VERSION}")
        self.root.geometry("700x750")
        self.root.minsize(650, 700)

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

        # Title with info icon image button
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(anchor=tk.W, pady=(0, 15), fill=tk.X)

        title_label = ttk.Label(title_frame, text="📥 Загрузчик медиа (YouTube, Instagram, Threads, Twitter)", font=('Segoe UI', 13, 'bold'))
        title_label.pack(side=tk.LEFT)

        try:
            icon_png_path = resource_path("info_icon.png")
            if os.path.exists(icon_png_path):
                raw_img = tk.PhotoImage(file=icon_png_path)
                w = raw_img.width()
                h = raw_img.height()
                factor_w = max(1, w // 18)
                factor_h = max(1, h // 18)
                factor = max(factor_w, factor_h)
                if factor > 1:
                    self.info_icon_img = raw_img.subsample(factor, factor)
                else:
                    self.info_icon_img = raw_img
                
                version_btn = tk.Button(
                    title_frame, 
                    image=self.info_icon_img,
                    bg="#ffffff",
                    activebackground="#f0f2f5",
                    relief=tk.FLAT,
                    command=self.open_what_new,
                    cursor="hand2",
                    padx=2, pady=2
                )
            else:
                version_btn = tk.Button(
                    title_frame, text="ℹ", bg="#3498db", fg="white", font=('Segoe UI', 10, 'bold'),
                    relief=tk.FLAT, command=self.open_what_new, padx=10, pady=2
                )
        except Exception:
            version_btn = tk.Button(
                title_frame, text="ℹ", bg="#3498db", fg="white", font=('Segoe UI', 10, 'bold'),
                relief=tk.FLAT, command=self.open_what_new, padx=10, pady=2
            )
        version_btn.pack(side=tk.RIGHT)

        # 1. YouTube & Instagram URL Input
        lbl_yt_ig = ttk.Label(main_frame, text="🔗 YouTube & Instagram (ссылка):", font=('Segoe UI', 9, 'bold'))
        lbl_yt_ig.pack(anchor=tk.W, pady=(0, 3))

        yt_ig_frame = ttk.Frame(main_frame)
        yt_ig_frame.pack(fill=tk.X, pady=(0, 10))

        self.url_yt_ig_var = tk.StringVar()
        self.url_yt_ig_entry = tk.Entry(yt_ig_frame, textvariable=self.url_yt_ig_var, font=('Segoe UI', 10), bd=1, relief=tk.SOLID)
        self.url_yt_ig_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), ipady=3)
        bind_entry_shortcuts(self.url_yt_ig_entry)

        btn_paste_yt_ig = ttk.Button(yt_ig_frame, text="📋 Вставить", command=lambda: self.paste_from_clipboard(self.url_yt_ig_var))
        btn_paste_yt_ig.pack(side=tk.RIGHT)

        # 2. Threads URL Input
        lbl_threads = ttk.Label(main_frame, text="🔗 Threads (ссылка):", font=('Segoe UI', 9, 'bold'))
        lbl_threads.pack(anchor=tk.W, pady=(0, 3))

        threads_frame = ttk.Frame(main_frame)
        threads_frame.pack(fill=tk.X, pady=(0, 10))

        self.url_threads_var = tk.StringVar()
        self.url_threads_entry = tk.Entry(threads_frame, textvariable=self.url_threads_var, font=('Segoe UI', 10), bd=1, relief=tk.SOLID)
        self.url_threads_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), ipady=3)
        bind_entry_shortcuts(self.url_threads_entry)

        btn_paste_threads = ttk.Button(threads_frame, text="📋 Вставить", command=lambda: self.paste_from_clipboard(self.url_threads_var))
        btn_paste_threads.pack(side=tk.RIGHT)

        # 3. Twitter (X) URL Input
        lbl_twitter = ttk.Label(main_frame, text="🔗 Twitter / X (ссылка):", font=('Segoe UI', 9, 'bold'))
        lbl_twitter.pack(anchor=tk.W, pady=(0, 3))

        twitter_frame = ttk.Frame(main_frame)
        twitter_frame.pack(fill=tk.X, pady=(0, 10))

        self.url_twitter_var = tk.StringVar()
        self.url_twitter_entry = tk.Entry(twitter_frame, textvariable=self.url_twitter_var, font=('Segoe UI', 10), bd=1, relief=tk.SOLID)
        self.url_twitter_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), ipady=3)
        bind_entry_shortcuts(self.url_twitter_entry)

        btn_paste_twitter = ttk.Button(twitter_frame, text="📋 Вставить", command=lambda: self.paste_from_clipboard(self.url_twitter_var))
        btn_paste_twitter.pack(side=tk.RIGHT)

        # 4. Save Directory Selection
        lbl_dir = ttk.Label(main_frame, text="📁 Папка сохранения:", font=('Segoe UI', 9, 'bold'))
        lbl_dir.pack(anchor=tk.W, pady=(0, 3))

        dir_frame = ttk.Frame(main_frame)
        dir_frame.pack(fill=tk.X, pady=(0, 10))

        default_dir = self.config.get("save_dir", os.path.expanduser("~/Downloads"))
        if not os.path.exists(default_dir):
            default_dir = os.path.expanduser("~/Downloads")

        self.dir_var = tk.StringVar(value=default_dir)
        self.dir_entry = tk.Entry(dir_frame, textvariable=self.dir_var, font=('Segoe UI', 10), bd=1, relief=tk.SOLID)
        self.dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), ipady=3)
        bind_entry_shortcuts(self.dir_entry)

        btn_browse = ttk.Button(dir_frame, text="📁 Обзор...", command=self.select_directory)
        btn_browse.pack(side=tk.RIGHT)

        # 5. Processing Modes & Download Options (Grid)
        options_frame = ttk.Frame(main_frame)
        options_frame.pack(fill=tk.X, pady=(0, 10))

        # Mode
        mode_frame = ttk.Frame(options_frame)
        mode_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        lbl_mode = ttk.Label(mode_frame, text="Режим обработки:", font=('Segoe UI', 9, 'bold'))
        lbl_mode.pack(anchor=tk.W, pady=(0, 3))
        self.mode_var = tk.StringVar(value="Стандартный")
        self.mode_combo = ttk.Combobox(mode_frame, textvariable=self.mode_var, state="readonly", font=('Segoe UI', 10))
        self.mode_combo['values'] = ("Стандартный", "Плейлист / Пакетный", "Только информация")
        self.mode_combo.pack(fill=tk.X)

        # Download Option
        option_frame = ttk.Frame(options_frame)
        option_frame.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(10, 0))
        lbl_option = ttk.Label(option_frame, text="Вариант скачивания:", font=('Segoe UI', 9, 'bold'))
        lbl_option.pack(anchor=tk.W, pady=(0, 3))
        self.option_var = tk.StringVar(value="Лучшее качество (Видео+Аудио)")
        self.option_combo = ttk.Combobox(option_frame, textvariable=self.option_var, state="readonly", font=('Segoe UI', 10))
        self.option_combo['values'] = (
            "Лучшее качество (Видео+Аудио)",
            "1080p (Full HD)",
            "720p (HD)",
            "Только видео (без звука)",
            "Только аудио (MP3)",
            "Фото / Обложка"
        )
        self.option_combo.pack(fill=tk.X)

        # 6. Custom Filename (Optional)
        lbl_filename = ttk.Label(main_frame, text="Имя файла (опционально, без расширения):", font=('Segoe UI', 9, 'bold'))
        lbl_filename.pack(anchor=tk.W, pady=(0, 3))

        self.filename_var = tk.StringVar()
        self.filename_entry = tk.Entry(main_frame, textvariable=self.filename_var, font=('Segoe UI', 10), bd=1, relief=tk.SOLID)
        self.filename_entry.pack(fill=tk.X, pady=(0, 10), ipady=3)
        bind_entry_shortcuts(self.filename_entry)

        # 7. Download Button
        self.download_btn = tk.Button(
            main_frame, 
            text="⬇ СКАЧАТЬ", 
            bg="#27ae60", 
            fg="white", 
            font=('Segoe UI', 12, 'bold'),
            relief=tk.FLAT,
            command=self.start_download
        )
        self.download_btn.pack(fill=tk.X, pady=(0, 10), ipady=6)

        # Progress Bar & Status
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))

        # Log Output Area
        lbl_log = ttk.Label(main_frame, text="Лог выполнения:", font=('Segoe UI', 9, 'bold'))
        lbl_log.pack(anchor=tk.W, pady=(0, 3))

        log_frame = ttk.Frame(main_frame)
        log_frame.pack(fill=tk.BOTH, expand=True)

        self.log_text = tk.Text(log_frame, wrap=tk.WORD, font=('Consolas', 9), bg="#f8f9fa")
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.configure(yscrollcommand=scrollbar.set)

    def open_what_new(self):
        WhatNewDialog(self.root)

    def paste_from_clipboard(self, var):
        try:
            clipboard_content = self.root.clipboard_get()
            if isinstance(clipboard_content, str) and clipboard_content.strip():
                var.set(clipboard_content.strip())
                self.log("📋 Ссылка успешно вставлена из буфера обмена.")
        except Exception:
            messagebox.showinfo("Буфер обмена", "В буфере обмена нет текстовых данных.")

    def select_directory(self):
        dir_path = filedialog.askdirectory(initialdir=self.dir_var.get())
        if dir_path:
            self.dir_var.set(dir_path)
            self.config["save_dir"] = dir_path
            save_config(self.config)

    def log(self, message):
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)

    def start_download(self):
        url = ""
        if self.url_yt_ig_var.get().strip():
            url = self.url_yt_ig_var.get().strip()
        elif self.url_threads_var.get().strip():
            url = self.url_threads_var.get().strip()
        elif self.url_twitter_var.get().strip():
            url = self.url_twitter_var.get().strip()

        save_path = self.dir_var.get().strip()
        mode = self.mode_var.get()
        option = self.option_var.get()
        custom_filename = self.filename_var.get().strip() or None

        if not url:
            messagebox.showwarning("Внимание", "Пожалуйста, введите ссылку хотя бы в одно из полей ввода (YouTube/Instagram, Threads или Twitter/X)!")
            return

        if not save_path or not os.path.exists(save_path):
            messagebox.showwarning("Внимание", "Укажите корректную папку сохранения!")
            return

        self.config["save_dir"] = save_path
        save_config(self.config)

        self.download_btn.config(state=tk.DISABLED, bg="#bdc3c7")
        self.progress_var.set(0)
        self.log(f"--- Начало загрузки: {url} ---")

        thread = threading.Thread(target=self.download_worker, args=(url, save_path, mode, option, custom_filename))
        thread.daemon = True
        thread.start()

    def download_worker(self, url, save_path, mode, option, custom_filename):
        try:
            ydl_opts = {
                'outtmpl': os.path.join(save_path, f"{custom_filename if custom_filename else '%(title)s'}.%(ext)s"),
                'progress_hooks': [self.progress_hook],
                'quiet': True,
                'no_warnings': True,
                'socket_timeout': 30,
                'nocheckcertificate': True,
            }

            ffmpeg_dir = get_ffmpeg_dir()
            if ffmpeg_dir:
                ydl_opts['ffmpeg_location'] = ffmpeg_dir

            if mode == "Только информация":
                ydl_opts['simulate'] = True
                ydl_opts['dump_single_json'] = True

            if option == "Лучшее качество (Видео+Аудио)":
                ydl_opts['format'] = 'bestvideo+bestaudio/best'
            elif option == "1080p (Full HD)":
                ydl_opts['format'] = 'bestvideo[height<=1080]+bestaudio/best[height<=1080]'
            elif option == "720p (HD)":
                ydl_opts['format'] = 'bestvideo[height<=720]+bestaudio/best[height<=720]'
            elif option == "Только видео (без звука)":
                ydl_opts['format'] = 'bestvideo'
            elif option == "Только аудио (MP3)":
                ydl_opts['format'] = 'bestaudio/best'
                ydl_opts['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }]
            elif option == "Фото / Обложка":
                ydl_opts['writethumbnail'] = True
                ydl_opts['skip_download'] = True

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                self.root.after(0, lambda: self.log("Получение информации..."))
                ydl.extract_info(url, download=True)

            self.root.after(0, lambda: self.on_download_success("Загрузка успешно завершена!", save_path))
        except Exception as e:
            err_msg = str(e)
            self.root.after(0, lambda: self.on_download_error(err_msg))

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            try:
                p_str = d.get('_percent_str', '0%').strip().replace('%', '')
                val = float(p_str)
                self.root.after(0, lambda: self.progress_var.set(val))
            except:
                pass
        elif d['status'] == 'finished':
            self.root.after(0, lambda: self.log("Обработка и склеивание файлов..."))

    def on_download_success(self, message, save_path):
        self.progress_var.set(100)
        self.log(f"✅ {message}")
        self.download_btn.config(state=tk.NORMAL, bg="#27ae60")
        SuccessDialog(self.root, message, save_path)

    def on_download_error(self, err):
        self.log(f"❌ Ошибка: {err}")
        self.download_btn.config(state=tk.NORMAL, bg="#27ae60")
        messagebox.showerror("Ошибка загрузки", err)

if __name__ == "__main__":
    root = tk.Tk()
    app = DownloaderApp(root)
    root.mainloop()
