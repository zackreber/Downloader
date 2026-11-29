import contextlib
import tkinter as tk


def handle_key_action(widget, keycode):
    """Core handler logic for hotkey actions based on keycode (65, 67, 86, 88, 90)
    for tk.Entry, ttk.Combobox, and tk.Text.
    """
    is_text = isinstance(widget, tk.Text)
    kc = keycode

    if kc == 65:  # A - Select All
        if is_text:
            widget.tag_remove(tk.SEL, "1.0", tk.END)
            widget.tag_add(tk.SEL, "1.0", "end-1c")
            widget.mark_set(tk.INSERT, "1.0")
        else:
            try:
                widget.select_range(0, tk.END)
                widget.icursor(tk.END)
            except Exception:
                pass
        return "break"
    elif kc == 67:  # C - Copy
        try:
            selected = widget.get(tk.SEL_FIRST, tk.SEL_LAST) if is_text else widget.selection_get()
            widget.clipboard_clear()
            widget.clipboard_append(selected)
        except Exception:
            pass
        return "break"
    elif kc == 86:  # V - Paste
        try:
            clipboard = widget.winfo_toplevel().clipboard_get()
            if clipboard:
                try:
                    if is_text:
                        widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
                    else:
                        widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
                except tk.TclError:
                    pass
                widget.insert(tk.INSERT, clipboard)
        except Exception:
            pass
        return "break"
    elif kc == 88:  # X - Cut
        try:
            selected = widget.get(tk.SEL_FIRST, tk.SEL_LAST) if is_text else widget.selection_get()
            widget.clipboard_clear()
            widget.clipboard_append(selected)
            try:
                if is_text:
                    widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
                else:
                    widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
            except tk.TclError:
                pass
        except Exception:
            pass
        return "break"
    elif kc == 90:  # Z - Undo
        if is_text:
            with contextlib.suppress(Exception):
                widget.edit_undo()
        return "break"
    return None


def bind_entry_shortcuts(widget):
    """Layout-independent RU/EN shortcuts (Ctrl+A, C, V, X, Z) using event.keycode
    for tk.Entry, ttk.Combobox, and tk.Text.
    """

    def handle_key(e):
        if (e.state & 4) or e.state == 0:
            return handle_key_action(widget, e.keycode)

    widget.bind("<Control-KeyPress>", handle_key)


bind_shortcuts = bind_entry_shortcuts
