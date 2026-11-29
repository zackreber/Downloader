"""Present worker events on the Tk thread; never called from worker threads."""

from media_downloader.models import STATUS_LABELS, Event, Status
from media_downloader.ui.dialogs import SuccessDialog


def readable_bytes(value) -> str:
    if not isinstance(value, (int, float)) or value < 0:
        return "—"
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if value < 1024 or unit == "ГБ":
            return f"{value:.1f} {unit}"
        value /= 1024
    return "—"


class EventPresenter:
    def __init__(self, view):
        self.view = view

    def handle(self, event: Event) -> None:
        view = self.view
        if event.kind in {"info", "info_error"}:
            view.form.info_button.configure(state="normal")
            view.notice.set(
                "Информация получена." if event.kind == "info" else "Ошибка получения сведений."
            )
            if not view.closing:
                view._dialog(
                    "Информация о видео",
                    "\n".join(f"{key}: {value}" for key, value in event.data.items()),
                )
            return
        job = view.jobs.get(event.job_id)
        if not job:
            return
        if event.kind == "log":
            view._log(event.data["message"])
        elif event.kind == "output":
            if event.data["path"] not in job.outputs:
                job.outputs.append(event.data["path"])
                view._dirty = True
        elif event.kind == "state":
            job.status = Status(event.data["status"])
            if view.closing and job.status == Status.CANCELLED:
                job.status = Status.QUEUED
            job.message = event.data.get("message", job.message)
            job.outputs = event.data.get("outputs", job.outputs)
            view._dirty = True
            view._current_id = job.id
            view.progress.title.configure(text=STATUS_LABELS[job.status])
            view.progress.pause.configure(
                text="Продолжить" if job.status == Status.PAUSED else "Пауза"
            )
            active = job.status in {Status.RUNNING, Status.PAUSED}
            for button in (view.progress.pause, view.progress.cancel):
                button.configure(state="normal" if active else "disabled")
            if job.status == Status.RUNNING:
                view.progress.details.configure(text=job.url[:85])
                view.progress.set_progress(job.progress)
            elif job.status == Status.PAUSED:
                view.progress.bar.stop()
            elif job.status == Status.DONE:
                job.progress = 100
                view.progress.set_progress(100)
                view.progress.details.configure(text="Готово. Файлы доступны в папке сохранения.")
                if not view.closing and not view.controller.busy:
                    SuccessDialog(view.root, job.outputs, job.options.folder)
            elif not active:
                view.progress.set_progress(job.progress)
                view.progress.details.configure(
                    text="Подробности — двойной щелчок по задаче в истории."
                )
            view._log(f"{STATUS_LABELS[job.status]}: {job.url}\n{job.message}".strip())
            view.notice.set(f"{STATUS_LABELS[job.status]} · {job.url[:70]}")
            view._refresh_tables()
        elif event.kind == "progress":
            if job.status == Status.PAUSED:
                return
            data = event.data
            if data.get("stage"):
                view.progress.set_progress(None)
                title = {"encoding": "Кодирование", "recovering": "Восстановление загрузки"}.get(
                    data["stage"], "Обработка"
                )
                view.progress.title.configure(text=title)
                view.progress.details.configure(
                    text=data.get("message")
                    or f"{data.get('encoder', 'FFmpeg')}   {data.get('time', '')}"
                )
            else:
                total = data.get("total") or data.get("estimate")
                downloaded = data.get("downloaded") or 0
                if isinstance(total, (int, float)) and total > 0:
                    job.progress = max(0, min(100, 100 * downloaded / total))
                    view.progress.set_progress(job.progress)
                else:
                    view.progress.set_progress(None)
                eta = data.get("eta")
                eta_text = f"{int(eta)} с" if isinstance(eta, (int, float)) else "—"
                view.progress.title.configure(text="Загрузка дорожки")
                view.progress.details.configure(
                    text=f"{readable_bytes(downloaded)} / "
                    f"{readable_bytes(total)}   ·   "
                    f"{readable_bytes(data.get('speed'))}/с   ·   {eta_text}"
                )
            view._refresh_tables()
