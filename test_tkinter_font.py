import tkinter as tk
from tkinter import messagebox

root = tk.Tk()
root.geometry("300x100")

# Создаём шрифт с поддержкой UTF-8
try:
    root.tk.call(
        "font",
        "create",
        "UTF8Font",
        "-family",
        "Segoe UI",
        "-encoding",
        "utf-8",
        "-weights",
        "normal bold",
    )
    print("Шрифт UTF8Font создан успешно")
except tk.TclError as e:
    print(f"Ошибка создания шрифта: {e}")

# Проверяем отображение кириллицы
m = tk.Message(root, text="Привет мир", font=("Segoe UI", 12))
m.pack()

# Попробуем messagebox


try:
    result = messagebox.showinfo("Тест", "Привет мир! Это тестовое сообщение.")
    print(f"messagebox работает, результат: {result}")
except Exception as e:
    print(f"Ошибка messagebox: {e}")

root.destroy()
