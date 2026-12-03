import threading
from collections.abc import Callable

from app.core.engine import DownloadResult, MediaDownloadEngine, stop_flag


def start_download_thread(
    engine: MediaDownloadEngine,
    *,
    url: str,
    save_path: str,
    option: str,
    service: str,
    on_progress: Callable[[float], None],
    on_log: Callable[[str], None],
    on_success: Callable[[DownloadResult], None],
    on_error: Callable[[str], None],
    on_cancel: Callable[[], None] = None,  # Callback для сброса флага после прерывания
) -> threading.Thread:
    def worker() -> None:
        try:
            # Проверка флага остановки перед началом загрузки
            if stop_flag.is_set():
                if on_log:
                    on_log("⏸ Загрузка отменена пользователем")
                result = DownloadResult(
                    success=False,
                    message="Загрузка отменена пользователем",
                    save_path=save_path,
                )
                on_error(result.message)
                return

            result = engine.download(
                url=url,
                save_path=save_path,
                option=option,
                service=service,
                on_progress=on_progress,
                on_log=on_log,
            )
            if result.success:
                on_success(result)
            else:
                # Проверка флага остановки перед обработкой ошибки
                if stop_flag.is_set():
                    if on_log:
                        on_log("⏸ Загрузка отменена пользователем")
                    on_error("Загрузка отменена пользователем")
                else:
                    on_error(result.message)

            # Вызываем callback для сброса флага после завершения загрузки (только при прерывании)
            if stop_flag.is_set() and on_cancel:
                on_cancel()
        except Exception as exc:
            err_str = str(exc)
            # Проверка флага остановки при исключении
            if stop_flag.is_set():
                if on_log:
                    on_log("⏸ Загрузка отменена пользователем")
                on_error("Загрузка отменена пользователем")
            else:
                on_error(err_str)

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    return t
