#!/usr/bin/env python3
"""Тестирование Message widget."""

import tkinter as tk

root = tk.Tk()
root.geometry("400x200")
root.title("Тест Message Widget")

# Создаем Message widget с кириллицей
msg = tk.Message(
    root,
    text="Config write error\nПроверьте права доступа.",
    font=("Segoe UI", 12),
    bg="white",
    fg="black",
)
msg.pack(pady=10)

# Проверяем, что текст отображается корректно
print("Message widget created successfully")

root.mainloop()
