"""Window placement with taskbar-aware bounds on Windows."""

import sys


def screen_bounds(root) -> tuple[int, int, int, int]:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        area = wintypes.RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(area), 0):
            return area.left, area.top, area.right, area.bottom
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


def center_main_window(root) -> bool:
    left, top, right, bottom = screen_bounds(root)
    width = min(1220, max(640, right - left - 40))
    height = min(930, max(540, bottom - top - 50))
    x = left + (right - left - width) // 2
    y = top + (bottom - top - height) // 2
    root.geometry(f"{width}x{height}+{x}+{y}")
    root.minsize(min(1020, width), min(780, height))
    return height < 850
