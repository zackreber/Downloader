"""Window chrome, separate from download actions and event processing."""

import tkinter as tk
from tkinter import ttk

from media_downloader import __version__
from media_downloader.ui.dialogs import WhatNewDialog
from media_downloader.ui.theme import ACCENT, SIDEBAR


def build_sidebar(view) -> None:
    side = tk.Frame(view.root, bg=SIDEBAR, width=172, padx=18, pady=26)
    side.grid(row=0, column=0, sticky="ns")
    side.grid_propagate(False)
    side.rowconfigure(6, weight=1)
    mark = tk.Canvas(side, width=44, height=44, bg=SIDEBAR, highlightthickness=0)
    mark.grid(row=0, column=0, sticky="w", pady=(0, 16))
    mark.create_oval(1, 1, 43, 43, fill=ACCENT, outline="")
    mark.create_line(22, 9, 22, 29, fill="white", width=3)
    mark.create_line(13, 22, 22, 31, 31, 22, fill="white", width=3)
    tk.Label(
        side,
        text="VIDEO\nDOWNLOADER",
        bg=SIDEBAR,
        fg="white",
        justify="left",
        font=("Segoe UI", 13, "bold"),
    ).grid(row=1, column=0, sticky="w")
    tk.Label(
        side,
        text="YouTube · Instagram\nThreads · Twitter",
        bg=SIDEBAR,
        fg="#69c8ca",
        justify="left",
        font=("Segoe UI", 9),
    ).grid(row=2, column=0, sticky="w", pady=(8, 38))
    tk.Label(
        side,
        text="Медиатека\nна твоих условиях",
        bg=SIDEBAR,
        fg="#a3bdca",
        justify="left",
        font=("Segoe UI", 10),
    ).grid(row=3, column=0, sticky="w")
    view.stats = tk.Label(
        side, text="", bg=SIDEBAR, fg="#a3bdca", justify="left", font=("Segoe UI", 10)
    )
    view.stats.grid(row=5, column=0, sticky="w", pady=30)
    tk.Button(
        side,
        text="Что нового",
        command=lambda: WhatNewDialog(view.root),
        bg=SIDEBAR,
        fg="#dce9ef",
        bd=0,
        cursor="hand2",
    ).grid(row=6, column=0, sticky="sw")
    tk.Button(
        side,
        text="О программе",
        bg=SIDEBAR,
        fg="#dce9ef",
        bd=0,
        activebackground="#244756",
        activeforeground="white",
        cursor="hand2",
        command=view.about,
    ).grid(row=7, column=0, sticky="w", pady=(10, 8))
    tk.Label(
        side, text=f"ZackReber · v{__version__}", bg=SIDEBAR, fg="#809eae", font=("Segoe UI", 9)
    ).grid(row=8, column=0, sticky="w")


def build_header(view) -> None:
    header = ttk.Frame(view.main)
    header.grid(row=0, column=0, sticky="ew")
    ttk.Label(header, text="Загрузки", style="Title.TLabel").pack(side="left")
    tools = []
    for label, binary in (
        ("FFmpeg", view.binaries.ffmpeg),
        ("Aria2", view.binaries.aria2),
        ("JS", view.binaries.js_runtime),
    ):
        tools.append(f"{label} {'✓' if binary else '—'}")
    ttk.Label(header, text="   ·   ".join(tools), style="Muted.TLabel").pack(side="right")
