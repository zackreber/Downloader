from __future__ import annotations

import threading
from collections import deque
from queue import Queue

from media_downloader.binaries import Binaries
from media_downloader.engine import DownloadEngine, friendly_error
from media_downloader.models import Event, Job, Status
from media_downloader.process import Cancelled, ProcessRunner


class DownloadController:
    """Sequential worker. The UI owns models and consumes events on its own thread."""

    def __init__(self, binaries: Binaries) -> None:
        self.events: Queue[Event] = Queue()
        self.engine = DownloadEngine(binaries, self.events.put)
        self._condition = threading.Condition(threading.RLock())
        self._pending: deque[Job] = deque()
        self._scheduled: set[str] = set()
        self._active: tuple[Job, ProcessRunner] | None = None
        self._closing = False
        self._info_runner: ProcessRunner | None = None
        self._info_thread: threading.Thread | None = None
        self._worker = threading.Thread(target=self._work, name="download-queue", daemon=True)
        self._worker.start()

    @property
    def busy(self) -> bool:
        with self._condition:
            return bool(self._active or self._pending)

    @property
    def active_id(self) -> str | None:
        with self._condition:
            return self._active[0].id if self._active else None

    def scheduled(self, job_id: str) -> bool:
        with self._condition:
            return job_id in self._scheduled

    def submit(self, jobs: list[Job]) -> None:
        with self._condition:
            if self._closing:
                return
            for job in jobs:
                if job.id not in self._scheduled:
                    self._pending.append(job)
                    self._scheduled.add(job.id)
            self._condition.notify_all()

    def remove_pending(self, job_id: str) -> bool:
        with self._condition:
            if self._active and self._active[0].id == job_id:
                return False
            self._pending = deque(job for job in self._pending if job.id != job_id)
            self._scheduled.discard(job_id)
            return True

    def pause(self) -> None:
        with self._condition:
            if self._active:
                job, runner = self._active
                runner.pause()
                self.events.put(Event("state", job.id, {"status": Status.PAUSED.value}))

    def resume(self) -> None:
        with self._condition:
            if self._active:
                job, runner = self._active
                runner.resume()
                self.events.put(Event("state", job.id, {"status": Status.RUNNING.value}))

    def cancel_current(self) -> None:
        with self._condition:
            if self._active:
                self._active[1].cancel()

    def inspect(self, url: str) -> bool:
        with self._condition:
            if self._closing or (self._info_thread and self._info_thread.is_alive()):
                return False
            self._info_runner = ProcessRunner()

            def work() -> None:
                try:
                    info = self.engine.inspect(url, self._info_runner)
                    self.events.put(Event("info", data=info))
                except Exception as exc:
                    self.events.put(Event("info_error", data={"message": friendly_error(exc)}))

            self._info_thread = threading.Thread(target=work, name="video-info", daemon=True)
            self._info_thread.start()
            return True

    def shutdown(self) -> None:
        with self._condition:
            self._closing = True
            self._pending.clear()
            if self._active:
                self._active[1].cancel()
            if self._info_runner:
                self._info_runner.cancel()
            self._condition.notify_all()

    @property
    def stopped(self) -> bool:
        return not self._worker.is_alive() and not (
            self._info_thread and self._info_thread.is_alive()
        )

    def _work(self) -> None:
        while True:
            with self._condition:
                self._condition.wait_for(lambda: self._closing or self._pending)
                if self._closing:
                    return
                job = self._pending.popleft()
                runner = ProcessRunner()
                self._active = (job, runner)
                self.events.put(Event("state", job.id, {"status": Status.RUNNING.value}))
            try:
                outputs = self.engine.run(job, runner)
                terminal = Event(
                    "state",
                    job.id,
                    {
                        "status": Status.DONE.value,
                        "outputs": outputs,
                        "message": "Файлы сохранены.",
                    },
                )
            except Exception as exc:
                terminal = Event(
                    "state",
                    job.id,
                    {
                        "status": Status.CANCELLED.value
                        if isinstance(exc, Cancelled)
                        else Status.FAILED.value,
                        "message": friendly_error(exc),
                    },
                )
            finally:
                with self._condition:
                    self._active = None
                    self._scheduled.discard(job.id)
                    self.events.put(terminal)
