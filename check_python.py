#!/usr/bin/env python3
"""Проверка версии Python и Tkinter."""

import sys
import tkinter

print(f"Python version: {sys.version}")
print(f"Tkinter module: {tkinter.__version__ if hasattr(tkinter, '__version__') else 'unknown'}")

# Создаем окно для проверки
root = tkinter.Tk()
root.withdraw()  # Скрываем окно

# Проверяем версию Tcl/Tk
try:
    print(f"Tcl version: {root.tk.tcl_version}")
    print(f"Tk version: {root.tk.tk_version}")
except Exception as e:
    print(f"Error getting versions: {e}")

root.destroy()
