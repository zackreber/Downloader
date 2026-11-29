from __future__ import annotations

import tkinter as tk
from pathlib import Path
from queue import Empty
from tkinter import filedialog, messagebox, ttk

from media_downloader import __version__
from media_downloader.binaries import Binaries
from media_downloader.controller import DownloadController
from media_downloader.models import (
    MODE_LABELS,
    QUALITY_LABELS,
    STATUS_LABELS,
    DownloadOptions,
    Job,
    Status,
    validate_url,
)
from media_downloader.services import SERVICE_LABELS, validate_service
from media_downloader.settings import load_settings
from media_downloader.storage import data_directory, job_to_dict, load_jobs, write_json
from media_downloader.ui.dialogs import (
    center,
    open_directory,
    resource_path,
    reveal_file,
)
from media_downloader.ui.editing import EditingSupport
from media_downloader.ui.events import EventPresenter
from media_downloader.ui.layout import build_header, build_sidebar
from media_downloader.ui.placement import center_main_window
from media_downloader.ui.theme import configure_theme
from media_downloader.ui.views import DownloadForm, JobTable, ProgressCard


class MainWindow:
    def __init__(self, root: tk.Tk, directory: Path | None = None) -> None:
        self.root = root
        self.directory = directory or data_directory()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.jobs = {job.id: job for job in load_jobs(self.directory / "queue.json")}
        settings = load_settings(self.directory)
        self.binaries = Binaries.discover()
        self.controller = DownloadController(self.binaries)
        self.closing = False
        self._dirty = False
        self._current_id = None
        configure_theme(root)
        root.title(f"Downloader · {__version__}")
        compact = center_main_window(root)
        try:
            icon = resource_path("taskbar_icon.ico")
            if icon.is_file():
                root.iconbitmap(str(icon))
        except tk.TclError:
            pass
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)
        build_sidebar(self)
        self.main = ttk.Frame(root, padding=(16, 10) if compact else (24, 18))
        self.main.grid(row=0, column=1, sticky="nsew")
        self.main.columnconfigure(0, weight=1)
        self.main.rowconfigure(3, weight=1)
        build_header(self)
        actions = {
            "paste": self.paste,
            "browse": self.browse,
            "inspect": self.inspect,
            "download": self.download,
            "add": self.add_jobs,
            "pause": self.toggle_pause,
            "cancel": self.controller.cancel_current,
            "start": self.start_queue,
            "retry": self.retry,
            "remove": self.remove,
            "open": self.open_folder,
            "details": self.details,
            "reveal": self.show_file,
        }
        self.form = DownloadForm(self.main, settings, actions, compact=compact)
        self.form.grid(row=1, column=0, sticky="ew", pady=(10, 6) if compact else (16, 10))
        self.progress = ProgressCard(self.main, actions, compact=compact)
        self.progress.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        self.tabs = ttk.Notebook(self.main)
        self.tabs.grid(row=3, column=0, sticky="nsew")
        self.queue = JobTable(self.tabs, False, actions)
        self.history = JobTable(self.tabs, True, actions)
        self.log = tk.Text(
            self.tabs,
            state="disabled",
            wrap="word",
            bg="#142b39",
            fg="#d1e4ed",
            font=("Consolas", 9),
            bd=0,
            padx=14,
            pady=12,
        )
        self.tabs.add(self.queue, text="Очередь")
        self.tabs.add(self.history, text="История")
        self.tabs.add(self.log, text="Журнал")
        self.notice = tk.StringVar(
            value="Готово к работе. Очередь восстанавливается после перезапуска."
        )
        ttk.Label(self.main, textvariable=self.notice, style="Muted.TLabel").grid(
            row=4, column=0, sticky="ew", pady=(10, 0)
        )
        self.editing = EditingSupport(root, self.download)
        self.presenter = EventPresenter(self)
        self._refresh_tables()
        self._log(f"Downloader {__version__}. Рабочая папка: {self.directory}")
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self._poll)
        self._autosave_id = root.after(1000, self._autosave)
        self._focus_id = root.after(150, self.form.urls.focus_set)

    def paste(self) -> None:
        try:
            value = self.root.clipboard_get().strip()
            self.form.urls.delete("1.0", "end")
            self.form.urls.insert("1.0", value)
        except tk.TclError:
            self.notice.set("В буфере обмена нет текста.")

    def browse(self) -> None:
        folder = filedialog.askdirectory(parent=self.root, initialdir=self.form.folder.get())
        if folder:
            self.form.folder.set(folder)
            self._dirty = True

    def add_jobs(self) -> list[Job]:
        try:
            urls = list(
                dict.fromkeys(
                    line.strip()
                    for line in self.form.urls.get("1.0", "end").splitlines()
                    if line.strip()
                )
            )
            if not urls:
                raise ValueError("Вставьте хотя бы одну ссылку.")
            folder = self.form.folder.get().strip()
            if not folder:
                raise ValueError("Выберите папку сохранения.")
            options = DownloadOptions(
                folder=Path(folder).expanduser().resolve(),
                mode=self.form.selected_mode,
                height=QUALITY_LABELS[self.form.quality.get()],
                bitrate=int(self.form.bitrate.get()),
                custom_name=self.form.custom_name.get().strip(),
                aria2=self.form.aria2.get(),
                gpu=self.form.gpu.get(),
                playlist=self.form.playlist.get(),
                service=next(
                    service
                    for service, label in SERVICE_LABELS.items()
                    if label == self.form.service.get()
                ),
            )
            # Validate the whole batch before changing the queue.
            new = [Job(url, options) for url in urls]
            existing = {
                (job.url, job.options)
                for job in self.jobs.values()
                if job.status in {Status.QUEUED, Status.RUNNING, Status.PAUSED}
            }
            new = [job for job in new if (job.url, job.options) not in existing]
            for job in new:
                self.jobs[job.id] = job
            self.form.urls.delete("1.0", "end")
            self.form.custom_name.set("")
            self.notice.set(f"Добавлено задач: {len(new)}. Настройки сохранены.")
            self._dirty = True
            self._save()
            self._refresh_tables()
            return new
        except (ValueError, OSError) as exc:
            messagebox.showerror("Не удалось добавить", str(exc), parent=self.root)
            return []

    def download(self) -> None:
        if self.form.urls.get("1.0", "end").strip():
            jobs = self.add_jobs()
            if not jobs:
                return
        self.start_queue()

    def start_queue(self) -> None:
        jobs = [job for job in self.jobs.values() if job.status == Status.QUEUED]
        self.controller.submit(jobs)
        self.notice.set("Очередь запущена." if jobs else "Нет задач в очереди.")

    def toggle_pause(self) -> None:
        job = self.jobs.get(self.controller.active_id)
        try:
            if job and job.status == Status.PAUSED:
                self.controller.resume()
            else:
                self.controller.pause()
        except RuntimeError as exc:
            self.notice.set(str(exc))

    def retry(self, table: JobTable) -> None:
        selected = table.tree.selection()
        for identifier in selected:
            job = self.jobs[identifier]
            if not self.controller.scheduled(identifier):
                job.status = Status.QUEUED
                job.progress = 0
                job.message = ""
        self._dirty = True
        self._refresh_tables()
        self.start_queue()

    def remove(self, table: JobTable) -> None:
        for identifier in table.tree.selection():
            if self.controller.remove_pending(identifier):
                self.jobs.pop(identifier, None)
            else:
                self.notice.set("Сначала отмените активную загрузку.")
        self._dirty = True
        self._refresh_tables()

    def open_folder(self, table: JobTable | None = None) -> None:
        selection = table.tree.selection() if table else ()
        folder = (
            self.jobs[selection[0]].options.folder
            if selection
            else Path(self.form.folder.get()).expanduser()
        )
        try:
            open_directory(folder)
        except OSError as exc:
            self.notice.set(str(exc))

    def show_file(self, table: JobTable) -> None:
        selection = table.tree.selection()
        if selection:
            outputs = self.jobs[selection[0]].outputs
            try:
                if not outputs:
                    raise OSError("У задачи пока нет сохранённых файлов.")
                reveal_file(outputs[-1])
            except OSError as exc:
                self.notice.set(str(exc))

    def details(self, table: JobTable) -> None:
        selection = table.tree.selection()
        if selection:
            job = self.jobs[selection[0]]
            self._dialog(
                "Задача",
                f"{job.url}\n\n{MODE_LABELS[job.options.mode]}\n"
                f"{job.options.folder}\n\n{job.message}\n\n" + "\n".join(job.outputs),
            )

    def inspect(self) -> None:
        try:
            url = validate_url(self.form.urls.get("1.0", "end").strip().splitlines()[0])
            service = next(
                key for key, label in SERVICE_LABELS.items() if label == self.form.service.get()
            )
            validate_service(url, service)
            if self.controller.inspect(url):
                self.form.info_button.configure(state="disabled")
                self.notice.set("Получение информации о видео…")
        except (ValueError, IndexError):
            self.notice.set("Сначала вставьте полную ссылку на видео.")

    def _dialog(self, title: str, content: str) -> None:
        window = tk.Toplevel(self.root)
        window.title(title)
        center(window, self.root, 680, 400)
        area = tk.Text(window, wrap="word", padx=18, pady=18, bd=0, bg="white", fg="#172b3a")
        area.pack(fill="both", expand=True)
        area.insert("1.0", content)
        area.configure(state="disabled")
        self.editing._install_editing(area)
        ttk.Button(window, text="Закрыть", command=window.destroy).pack(pady=10)

    def about(self) -> None:
        tools = "\n".join(
            f"{label}: {value or 'не найден'}"
            for label, value in (
                ("FFmpeg", self.binaries.ffmpeg),
                ("Aria2", self.binaries.aria2),
                ("Node.js", self.binaries.js_runtime),
            )
        )
        self._dialog(
            "О программе",
            f"Downloader {__version__}\nZackReber\n\n"
            "Загрузка: yt-dlp. Обработка: FFmpeg. Очередь выполняется последовательно.\n"
            "Пауза и отмена действуют на текущую задачу, включая обработку видео.\n\n"
            f"{tools}\n\nНастройки и очередь: {self.directory}",
        )

    def _log(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        if int(self.log.index("end-1c").split(".")[0]) > 1200:
            self.log.delete("1.0", "200.0")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _refresh_tables(self) -> None:
        for table, history in ((self.queue, False), (self.history, True)):
            desired = [
                job
                for job in self.jobs.values()
                if (job.status in {Status.DONE, Status.FAILED, Status.CANCELLED}) == history
            ]
            desired_ids = {job.id for job in desired}
            for identifier in table.tree.get_children():
                if identifier not in desired_ids:
                    table.tree.delete(identifier)
            for job in desired:
                values = (
                    STATUS_LABELS[job.status],
                    job.url,
                    MODE_LABELS[job.options.mode],
                    f"{job.progress:.0f}%",
                )
                if table.tree.exists(job.id):
                    table.tree.item(job.id, values=values, tags=(job.status.value,))
                else:
                    table.tree.insert(
                        "", "end", iid=job.id, values=values, tags=(job.status.value,)
                    )
        queued = sum(job.status == Status.QUEUED for job in self.jobs.values())
        done = sum(job.status == Status.DONE for job in self.jobs.values())
        self.stats.configure(text=f"В очереди: {queued}\n\nЗавершено: {done}")

    def _poll(self) -> None:
        for _ in range(200):
            try:
                self.presenter.handle(self.controller.events.get_nowait())
            except Empty:
                break
        if self.closing and self.controller.stopped:
            self._save()
            self.root.destroy()
            return
        self.root.after(80, self._poll)

    def _save(self) -> None:
        try:
            write_json(
                self.directory / "queue.json", [job_to_dict(job) for job in self.jobs.values()]
            )
            write_json(self.directory / "settings.json", self.form.settings())
            self._dirty = False
        except OSError as exc:
            self.notice.set(f"Не удалось сохранить очередь: {exc}")

    def _autosave(self) -> None:
        if self._dirty:
            self._save()
        if not self.closing:
            self._autosave_id = self.root.after(1000, self._autosave)

    def close(self) -> None:
        if self.closing:
            return
        self.closing = True
        self.root.after_cancel(self._autosave_id)
        self.root.after_cancel(self._focus_id)
        self.notice.set("Остановка процессов и сохранение очереди…")
        self.controller.shutdown()
        self._save()
