#!/usr/bin/env python3
"""Тестирование messagebox на Windows."""

import tkinter as tk
from tkinter import messagebox

root = tk.Tk()
root.withdraw()

# Тест 1: Простое сообщение
print("Test 1: Simple message")
msg1 = messagebox.showinfo("Info", "Простое сообщение")
print(f"Result: {msg1}")

# Тест 2: Сообщение с кириллицей
print("\nTest 2: Cyrillic message")
msg2 = messagebox.showerror("Ошибка", "Config write error\nПроверьте права доступа.")
print(f"Result: {msg2}")

# Тест 3: Длинное сообщение
print("\nTest 3: Long message")
long_msg = """Введенная ссылка не соответствует выбранному сервису: 'YouTube'.
Проверьте правильность выбранного сервиса или ссылки."""
msg3 = messagebox.showerror("Ошибка валидации", long_msg)
print(f"Result: {msg3}")

root.destroy()
