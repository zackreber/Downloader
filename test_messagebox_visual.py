#!/usr/bin/env python3
"""Визуальное тестирование messagebox."""

import tkinter as tk
from tkinter import messagebox

root = tk.Tk()
root.geometry("400x300")
root.title("Тест Messagebox")

# Создаем Label для отображения результата
result_label = tk.Label(root, text="", wraplength=350, justify="left")
result_label.pack(pady=10)


def test_message():
    msg = messagebox.showerror("Ошибка", "Config write error\nПроверьте права доступа.")
    result_label.config(text=f"Result: {msg}")
    print(f"Messagebox returned: {msg}")


btn = tk.Button(root, text="Показать ошибку", command=test_message)
btn.pack(pady=5)

root.mainloop()
