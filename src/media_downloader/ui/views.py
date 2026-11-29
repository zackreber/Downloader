from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from media_downloader.models import MODE_HINTS, MODE_LABELS, QUALITY_LABELS, Mode
from media_downloader.services import SERVICE_LABELS, Service
from media_downloader.ui.theme import INK, MUTED


class DownloadForm(ttk.Frame):
    def __init__(self, parent, settings: dict, actions: dict, *, compact: bool = False) -> None:
        super().__init__(parent, style="Card.TFrame", padding=8 if compact else 20)
        self.columnconfigure(0, weight=1)
        self.folder = tk.StringVar(value=settings.get("folder", ""))
        self.custom_name = tk.StringVar()
        self.mode = tk.StringVar(value=settings.get("mode", MODE_LABELS[Mode.ORIGINAL]))
        if self.mode.get() not in MODE_LABELS.values():
            self.mode.set(MODE_LABELS[Mode.ORIGINAL])
        self.quality = tk.StringVar(value=settings.get("quality", "1080p · Full HD"))
        self.bitrate = tk.StringVar(value=str(settings.get("bitrate", "192")))
        if self.bitrate.get() not in {"128", "192", "240", "320"}:
            self.bitrate.set("192")
        self.aria2 = tk.BooleanVar(value=bool(settings.get("aria2", False)))
        self.gpu = tk.BooleanVar(value=bool(settings.get("gpu", True)))
        self.playlist = tk.BooleanVar(value=bool(settings.get("playlist", False)))
        self.service = tk.StringVar(value=settings.get("service", SERVICE_LABELS[Service.AUTO]))
        if self.service.get() not in SERVICE_LABELS.values():
            self.service.set(SERVICE_LABELS[Service.AUTO])
        heading = ttk.Frame(self, style="Card.TFrame")
        heading.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(heading, text="Новая загрузка", style="Heading.TLabel").pack(side="left")
        ttk.Combobox(
            heading,
            textvariable=self.service,
            values=list(SERVICE_LABELS.values()),
            state="readonly",
            width=26,
        ).pack(side="left", padx=14)
        ttk.Button(heading, text="Вставить", command=actions["paste"]).pack(side="right")
        self.info_button = ttk.Button(heading, text="Информация", command=actions["inspect"])
        self.info_button.pack(side="right", padx=8)
        self.urls = tk.Text(
            self,
            height=1 if compact else 2,
            wrap="word",
            relief="solid",
            bd=1,
            bg="#f9fbfd",
            fg=INK,
            insertbackground=INK,
            highlightthickness=0,
            padx=10,
            pady=6 if compact else 9,
            font=("Segoe UI", 11),
            undo=True,
        )
        self.urls.grid(row=1, column=0, sticky="ew")
        self.url_hint = ttk.Label(
            self,
            text="Полная ссылка на видео. Несколько ссылок — каждая с новой строки.",
            style="CardMuted.TLabel",
        )
        self.url_hint.grid(row=2, column=0, sticky="w", pady=(5, 12))

        options = ttk.Frame(self, style="Card.TFrame")
        options.grid(row=3, column=0, sticky="ew")
        options.columnconfigure(0, weight=3)
        options.columnconfigure(1, weight=2)
        options.columnconfigure(2, weight=1)
        self.mode_combo = self._combo(options, "Режим", self.mode, list(MODE_LABELS.values()), 0)
        self.quality_combo = self._combo(
            options, "Качество · до", self.quality, list(QUALITY_LABELS), 1
        )
        self.bitrate_combo = self._combo(
            options, "Аудио · кбит/с", self.bitrate, ["128", "192", "240", "320"], 2
        )
        self.hint = ttk.Label(self, style="CardMuted.TLabel", wraplength=830)
        self.hint.grid(row=4, column=0, sticky="ew", pady=(8, 12))
        self.mode_combo.bind("<<ComboboxSelected>>", lambda _: self.mode_changed())

        paths = ttk.Frame(self, style="Card.TFrame")
        paths.grid(row=5, column=0, sticky="ew")
        paths.columnconfigure(0, weight=3)
        paths.columnconfigure(1, weight=2)
        ttk.Label(paths, text="Папка сохранения", style="CardMuted.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 5)
        )
        ttk.Label(paths, text="Имя файла · необязательно", style="CardMuted.TLabel").grid(
            row=0, column=1, sticky="w", padx=(14, 0), pady=(0, 5)
        )
        folder_row = ttk.Frame(paths, style="Card.TFrame")
        folder_row.grid(row=1, column=0, sticky="ew")
        folder_row.columnconfigure(0, weight=1)
        ttk.Entry(folder_row, textvariable=self.folder).grid(row=0, column=0, sticky="ew")
        ttk.Button(folder_row, text="…", width=3, command=actions["browse"]).grid(
            row=0, column=1, padx=(6, 0)
        )
        ttk.Entry(paths, textvariable=self.custom_name).grid(
            row=1, column=1, sticky="ew", padx=(14, 0)
        )
        advanced = ttk.Frame(self, style="Card.TFrame")
        advanced.grid(row=6, column=0, sticky="ew", pady=(10, 10))
        for label, variable in (
            ("Aria2 · прямые ссылки", self.aria2),
            ("GPU · если доступен", self.gpu),
            ("Разрешить плейлист", self.playlist),
        ):
            ttk.Checkbutton(advanced, text=label, variable=variable).pack(side="left", padx=(0, 18))
        buttons = ttk.Frame(self, style="Card.TFrame")
        buttons.grid(row=7, column=0, sticky="ew")
        ttk.Button(
            buttons, text="↓  Скачать", style="Primary.TButton", command=actions["download"]
        ).pack(side="left")
        ttk.Button(buttons, text="+  В очередь", command=actions["add"]).pack(side="left", padx=8)
        ttk.Label(
            buttons, text="Настройки закрепляются за каждой задачей.", style="CardMuted.TLabel"
        ).pack(side="right")
        self.mode_changed()
        if compact:
            self.url_hint.grid_remove()
            self.hint.grid_remove()
            paths.grid_remove()
            advanced.grid_remove()

            def toggle_settings():
                expanded = bool(paths.winfo_manager())
                for frame in (paths, advanced):
                    frame.grid_remove() if expanded else frame.grid()
                self.advanced_toggle.configure(
                    text="Папка, имя файла, Aria2 и GPU…" if expanded else "Скрыть параметры"
                )

            self.advanced_toggle = ttk.Button(
                self, text="Папка, имя файла, Aria2 и GPU…", command=toggle_settings
            )
            self.advanced_toggle.grid(row=4, column=0, sticky="w", pady=(5, 5))

    @staticmethod
    def _combo(parent, label, variable, values, column):
        ttk.Label(parent, text=label, style="CardMuted.TLabel").grid(
            row=0, column=column, sticky="w", padx=(0, 12), pady=(0, 5)
        )
        combo = ttk.Combobox(
            parent, textvariable=variable, values=values, state="readonly", width=12
        )
        combo.grid(row=1, column=column, sticky="ew", padx=(0, 12) if column < 2 else 0)
        return combo

    @property
    def selected_mode(self) -> Mode:
        return next(mode for mode, label in MODE_LABELS.items() if label == self.mode.get())

    def mode_changed(self) -> None:
        mode = self.selected_mode
        qualities = {
            label: height
            for label, height in QUALITY_LABELS.items()
            if mode != Mode.PROGRESSIVE or height <= 720
        }
        self.quality_combo.configure(values=list(qualities))
        if self.quality.get() not in qualities:
            self.quality.set("720p · HD" if mode == Mode.PROGRESSIVE else "1080p · Full HD")
        self.quality_combo.configure(
            state="disabled" if mode in {Mode.AUDIO, Mode.THUMBNAIL} else "readonly"
        )
        self.bitrate_combo.configure(
            state="readonly" if mode in {Mode.AUDIO, Mode.MP4, Mode.MKV} else "disabled"
        )
        self.hint.configure(text=MODE_HINTS[mode])

    def settings(self) -> dict:
        return {
            "folder": self.folder.get(),
            "mode": self.mode.get(),
            "quality": self.quality.get(),
            "bitrate": self.bitrate.get(),
            "aria2": self.aria2.get(),
            "gpu": self.gpu.get(),
            "playlist": self.playlist.get(),
            "service": self.service.get(),
        }


class ProgressCard(ttk.Frame):
    def __init__(self, parent, actions: dict, *, compact: bool = False) -> None:
        super().__init__(parent, style="Card.TFrame", padding=(16, 8) if compact else (20, 12))
        self.columnconfigure(0, weight=1)
        self.title = ttk.Label(self, text="Готов к загрузке", style="Heading.TLabel")
        self.title.grid(row=0, column=0, sticky="w")
        self.percent = ttk.Label(self, text="—", style="CardMuted.TLabel")
        self.percent.grid(row=0, column=1, sticky="e")
        self.bar = ttk.Progressbar(self, mode="determinate", maximum=100)
        self.bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=8)
        self.details = ttk.Label(
            self,
            text="Добавьте ссылку или запустите сохранённую очередь.",
            style="CardMuted.TLabel",
        )
        self.details.grid(row=2, column=0, sticky="w")
        controls = ttk.Frame(self, style="Card.TFrame")
        controls.grid(row=2, column=1, sticky="e")
        self.pause = ttk.Button(controls, text="Пауза", command=actions["pause"], state="disabled")
        self.pause.pack(side="left", padx=(0, 6))
        self.cancel = ttk.Button(
            controls, text="Отменить", command=actions["cancel"], state="disabled"
        )
        self.cancel.pack(side="left")
        self._indeterminate = False

    def set_progress(self, percent: float | None) -> None:
        if percent is None:
            if not self._indeterminate:
                self.bar.configure(mode="indeterminate")
                self.bar.start(15)
                self._indeterminate = True
            self.percent.configure(text="Обработка")
        else:
            self.bar.stop()
            self._indeterminate = False
            self.bar.configure(mode="determinate", value=percent)
            self.percent.configure(text=f"{percent:.0f}%")


class JobTable(ttk.Frame):
    def __init__(self, parent, history: bool, actions: dict) -> None:
        super().__init__(parent)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        toolbar = ttk.Frame(self)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        if not history:
            ttk.Button(toolbar, text="Запустить очередь", command=actions["start"]).pack(
                side="left"
            )
        for label, action in (
            ("Повторить", "retry"),
            ("Открыть папку", "open"),
            ("Показать файл", "reveal"),
            ("Убрать из списка", "remove"),
        ):
            ttk.Button(toolbar, text=label, command=lambda key=action: actions[key](self)).pack(
                side="left", padx=(6, 0)
            )
        self.tree = ttk.Treeview(
            self,
            columns=("state", "url", "mode", "progress"),
            show="headings",
            selectmode="extended",
            height=4,
        )
        for key, label, width in (
            ("state", "Статус", 110),
            ("url", "Видео / ссылка", 310),
            ("mode", "Формат", 180),
            ("progress", "Прогресс", 80),
        ):
            self.tree.heading(key, text=label, anchor="w")
            self.tree.column(key, width=width, minwidth=65, stretch=key == "url")
        self.tree.grid(row=1, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.tag_configure("done", foreground="#087e68")
        self.tree.tag_configure("failed", foreground="#bc4054")
        self.tree.tag_configure("cancelled", foreground=MUTED)
        self.tree.bind("<Double-1>", lambda _: actions["details"](self))
