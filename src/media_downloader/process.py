from __future__ import annotations

import os
import subprocess
import threading
from collections import deque
from collections.abc import Callable

import psutil

from media_downloader.binaries import hidden_process_options
from media_downloader.recovery import redact_media_urls


class Cancelled(Exception):
    pass


class ProcessError(RuntimeError):
    pass


class ProcessRunner:
    """Owns exactly one child tree; never interacts with Tk or unrelated processes."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._process: subprocess.Popen | None = None
        self.cancelled = threading.Event()
        self.paused = threading.Event()
        self._suspended: list[psutil.Process] = []

    def check_cancelled(self) -> None:
        if self.cancelled.is_set():
            raise Cancelled

    def _tree(self) -> list[psutil.Process]:
        if self._process is None:
            return []
        try:
            parent = psutil.Process(self._process.pid)
            return [parent, *parent.children(recursive=True)]
        except psutil.NoSuchProcess:
            return []

    def pause(self) -> None:
        with self._lock:
            self.paused.set()
            # Suspend the parent first so it cannot spawn another downloader/ffmpeg.
            for process in self._tree():
                try:
                    process.suspend()
                    self._suspended.append(process)
                except psutil.NoSuchProcess:
                    continue
                except psutil.AccessDenied as exc:
                    self.resume()
                    raise ProcessError("Система не разрешила приостановить процесс.") from exc

    def resume(self) -> None:
        with self._lock:
            for process in reversed(self._suspended):
                try:
                    process.resume()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            self._suspended.clear()
            self.paused.clear()

    def cancel(self) -> None:
        with self._lock:
            self.cancelled.set()
            tree = self._tree()
            for process in tree:
                try:
                    process.kill()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            self._suspended.clear()
            self.paused.clear()

    def run(self, command: list[str], on_line: Callable[[str], None]) -> None:
        while self.paused.is_set():
            if self.cancelled.wait(0.05):
                raise Cancelled
        environment = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        errors: deque[str] = deque(maxlen=12)
        important_errors: deque[str] = deque(maxlen=5)
        with self._lock:
            self.check_cancelled()
            self._process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=environment,
                bufsize=1,
                **hidden_process_options(),
            )
            process = self._process
            if self.paused.is_set():
                self.pause()
        try:
            assert process.stdout is not None
            for line in process.stdout:
                self.check_cancelled()
                line = line.strip()
                if line:
                    if not line.startswith(("VD_PROGRESS:", "VD_FILE:")):
                        errors.append(line)
                    if "error" in line.lower():
                        important_errors.append(line)
                    on_line(line)
            code = process.wait()
            self.check_cancelled()
            if code:
                # Redact before truncating: a cut URL may otherwise lose its scheme
                # while leaving signatures or IP parameters visible in the error tail.
                failure = redact_media_urls("\n".join(important_errors or errors))
                raise ProcessError(failure[-2500:] or f"Процесс завершился с кодом {code}")
        finally:
            with self._lock:
                # Also reap descendants if parsing or callback code fails.
                if process.poll() is None:
                    for child in self._tree():
                        try:
                            child.kill()
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
                self._process = None
                self._suspended.clear()
            if process.stdout:
                process.stdout.close()
            process.wait(timeout=10)
