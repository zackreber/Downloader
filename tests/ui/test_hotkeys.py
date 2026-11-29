import contextlib
import tkinter as tk
from tkinter import ttk

import pytest

from app.ui.hotkeys import bind_entry_shortcuts, handle_key_action


def test_select_all_key_65(root):
    for factory in [
        lambda r: tk.Entry(r),
        lambda r: ttk.Combobox(r),
        lambda r: tk.Text(r, undo=True),
    ]:
        w = factory(root)
        w.pack()
        bind_entry_shortcuts(w)
        if isinstance(w, tk.Text):
            w.insert("1.0", "hello")
        else:
            w.insert(0, "hello")

        handle_key_action(w, 65)
        # Verify selection
        if isinstance(w, tk.Text):
            assert w.tag_ranges(tk.SEL)
        else:
            assert w.selection_present()
        w.destroy()


def test_copy_cut_paste_undo(root):
    for factory in [
        lambda r: tk.Entry(r),
        lambda r: ttk.Combobox(r),
        lambda r: tk.Text(r, undo=True),
    ]:
        w = factory(root)
        w.pack()
        bind_entry_shortcuts(w)

        # Insert text
        if isinstance(w, tk.Text):
            w.insert("1.0", "testdata")
            w.tag_add(tk.SEL, "1.0", "1.4")  # "test"
        else:
            w.insert(0, "testdata")
            w.select_range(0, 4)  # "test"

        # Clear clipboard before test Copy
        root.clipboard_clear()

        # Test Copy (keycode 67)
        handle_key_action(w, 67)
        assert root.clipboard_get() == "test"

        # Test Paste (keycode 86) - checking no double paste
        root.clipboard_clear()
        root.clipboard_append("pasted")
        if isinstance(w, tk.Text):
            with contextlib.suppress(tk.TclError):
                w.delete(tk.SEL_FIRST, tk.SEL_LAST)
        else:
            with contextlib.suppress(tk.TclError):
                w.delete(0, 4)
        if isinstance(w, tk.Text):
            w.mark_set(tk.INSERT, "1.0")
        else:
            w.icursor(0)
        handle_key_action(w, 86)
        content = w.get("1.0", "end-1c") if isinstance(w, tk.Text) else w.get()
        # Verify single insertion ("pasteddata"), not double ("pastedpasteddata")
        assert content == "pasteddata"

        # Test Cut (keycode 88)
        if isinstance(w, tk.Text):
            w.tag_add(tk.SEL, "1.0", "1.6")  # "pasted"
        else:
            w.select_range(0, 6)
        root.clipboard_clear()
        handle_key_action(w, 88)
        assert root.clipboard_get() == "pasted"

        # Test Undo (keycode 90)
        handle_key_action(w, 90)

        w.destroy()


def test_edge_cases_no_attribute_error(root):
    for factory in [
        lambda r: tk.Entry(r),
        lambda r: ttk.Combobox(r),
        lambda r: tk.Text(r),
    ]:
        w = factory(root)
        w.pack()
        bind_entry_shortcuts(w)

        root.clipboard_clear()
        # Trigger all hotkeys on empty states without AttributeError
        for kc in [65, 67, 86, 88, 90]:
            try:
                handle_key_action(w, kc)
            except Exception as exc:
                pytest.fail(f"Raised exception {exc} for keycode {kc} on {type(w)}")

        w.destroy()
