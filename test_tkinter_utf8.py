import tkinter as tk
from tkinter import messagebox

root = tk.Tk()
root.geometry("400x150")

# Проверяем отображение кириллицы в Message widget
m = tk.Message(root, text="Привет мир! Это тест UTF-8.", font=("Segoe UI", 12))
m.pack(pady=20)

# Проверяем messagebox с кириллицей
try:
    result = messagebox.showinfo("Тест", "Привет мир! Это тестовое сообщение об успехе.")
    print(f"messagebox работает, результат: {result}")
except Exception as e:
    print(f"Ошибка messagebox: {e}")

# Проверяем отображение сообщения об ошибке
try:
    result = messagebox.showerror(
        "Ошибка", "Не удалось сохранить файл: нет прав доступа к директории."
    )
    print(f"messagebox для ошибки работает, результат: {result}")
except Exception as e:
    print(f"Ошибка messagebox для error: {e}")

root.destroy()
print("Тест завершен успешно!")
