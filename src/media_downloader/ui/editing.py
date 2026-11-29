"""Native edit events with a pre-class binding for Windows keyboard layouts."""

import sys
import tkinter as tk
from tkinter import ttk


class EditingSupport:
    def __init__(self, root, download):
        self.root = root
        self.download = download
        self._setup_keys()

    def _setup_keys(self) -> None:
        self.root.bind("<Control-Return>", lambda _: self.download())
        # Windows virtual key codes keep shortcuts working with Russian keyboard layouts.
        # Run before Tk's class binding, otherwise an English Ctrl+V pastes twice.
        self.root.bind_class("DownloaderEdit", "<Control-KeyPress>", self._shortcut)
        self._install_editing(self.root)
        self.root.bind_all("<Button-3>", self._context_menu, add="+")

    def _install_editing(self, widget) -> None:
        if isinstance(widget, (tk.Text, tk.Entry, ttk.Entry)):
            tags = widget.bindtags()
            widget.bindtags((tags[0], "DownloaderEdit", *tags[1:]))
        for child in widget.winfo_children():
            self._install_editing(child)

    def _shortcut(self, event):
        if sys.platform != "win32":
            return None
        widget = event.widget
        if not isinstance(widget, (tk.Text, tk.Entry, ttk.Entry)):
            return None
        virtual = {65: "<<SelectAll>>", 67: "<<Copy>>", 86: "<<Paste>>", 88: "<<Cut>>"}
        if event.keycode in virtual:
            widget.event_generate(virtual[event.keycode])
            return "break"
        return None

    def _context_menu(self, event) -> None:
        if not isinstance(event.widget, (tk.Text, tk.Entry, ttk.Entry)):
            return
        menu = tk.Menu(self.root, tearoff=False)
        for label, sequence in (
            ("Вставить", "<<Paste>>"),
            ("Копировать", "<<Copy>>"),
            ("Выделить всё", "<<SelectAll>>"),
        ):
            menu.add_command(label=label, command=lambda s=sequence: event.widget.event_generate(s))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()
