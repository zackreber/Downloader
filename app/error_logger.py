"""Модуль для логирования ошибок в Downloader."""

from datetime import datetime


class ErrorLogger:
    """Класс для логирования ошибок в файл и консоль."""

    def __init__(self, log_file="errors.txt"):
        self.log_file = log_file
        self.errors = []

    def log(self, message, level="ERROR"):
        """Записать ошибку в файл и консоль."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{level}] {message}\n"

        # Добавить в консоль (если не в exe)
        print(f"[{level}] {message}")

        # Записать в файл
        try:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(log_entry)
        except Exception as e:
            print(f"Не удалось записать в лог: {e}")

    def clear(self):
        """Очистить файл логов."""
        try:
            with open(self.log_file, "w", encoding="utf-8"):
                pass  # Создать пустой файл
            print("Логи очищены.")
        except Exception as e:
            print(f"Не удалось очистить логи: {e}")


# Глобальный экземпляр логгера
logger = ErrorLogger()
