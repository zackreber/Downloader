import queue
import sys
import threading
import time

import psutil
import pytest

from media_downloader.binaries import Binaries
from media_downloader.controller import DownloadController
from media_downloader.models import DownloadOptions, Job, Status
from media_downloader.process import Cancelled, ProcessError, ProcessRunner


def test_process_failure_is_not_reported_as_success():
    runner = ProcessRunner()
    with pytest.raises(ProcessError, match="meaningful error"):
        runner.run(
            [sys.executable, "-c", "print('meaningful error'); raise SystemExit(3)"], lambda _: None
        )


def test_pause_resume_and_cancel_kill_only_owned_process_tree():
    runner = ProcessRunner()
    lines = queue.Queue()
    finished = threading.Event()
    outcome = []
    script = (
        "import subprocess,sys,time; "
        "child=subprocess.Popen([sys.executable,'-c','import time; time.sleep(120)']); "
        "print(child.pid,flush=True); "
        "time.sleep(120)"
    )

    def run():
        try:
            runner.run([sys.executable, "-u", "-c", script], lines.put)
        except Cancelled:
            outcome.append("cancelled")
        finally:
            finished.set()

    worker = threading.Thread(target=run)
    worker.start()
    child = None
    try:
        child = psutil.Process(int(lines.get(timeout=10)))
        runner.pause()
        assert child.status() == psutil.STATUS_STOPPED
        runner.resume()
        assert child.status() != psutil.STATUS_STOPPED
        runner.cancel()
        assert finished.wait(10)
        assert outcome == ["cancelled"]
        assert not child.is_running()
        assert psutil.Process().is_running()
    finally:
        runner.cancel()
        worker.join(10)
        if child and child.is_running():
            child.kill()


def test_cancel_before_process_start_is_not_lost():
    runner = ProcessRunner()
    runner.cancel()
    with pytest.raises(Cancelled):
        runner.run([sys.executable, "-c", "raise RuntimeError('must not run')"], lambda _: None)


def test_download_progress_does_not_hide_earlier_error():
    runner = ProcessRunner()
    script = "print('ERROR: root cause'); [print('VD_PROGRESS:noise') for _ in range(30)]; exit(1)"
    with pytest.raises(ProcessError, match="root cause"):
        runner.run([sys.executable, "-c", script], lambda _: None)


def test_long_signed_url_is_redacted_before_error_tail_is_shortened():
    url = "https://rr1.googlevideo.com/videoplayback?" + "padding=x&" * 600 + "sig=PRIVATE_TOKEN"
    runner = ProcessRunner()
    with pytest.raises(ProcessError) as failure:
        runner.run([sys.executable, "-c", f"print('ERROR: ' + {url!r}); exit(1)"], lambda _: None)
    assert "PRIVATE_TOKEN" not in str(failure.value)
    assert "padding=x" not in str(failure.value)


def test_queue_continues_after_error_and_deduplicates_submissions(tmp_path):
    controller = DownloadController(Binaries(None, None))
    first = Job("https://example.org/one", DownloadOptions(tmp_path))
    second = Job("https://example.org/two", DownloadOptions(tmp_path))
    calls = []

    def execute(job, runner):
        calls.append(job.id)
        if job.id == first.id:
            raise ProcessError("first failed")
        return ["second.mp4"]

    controller.engine.run = execute
    try:
        controller.submit([first, first, second, second])
        deadline = time.monotonic() + 5
        terminal = []
        while len(terminal) < 2 and time.monotonic() < deadline:
            event = controller.events.get(timeout=5)
            if event.kind == "state" and event.data["status"] in {
                Status.DONE.value,
                Status.FAILED.value,
            }:
                terminal.append(event)
        assert calls == [first.id, second.id]
        assert [event.data["status"] for event in terminal] == ["failed", "done"]
        assert first.status == Status.QUEUED  # Only UI is allowed to mutate the model.
    finally:
        controller.shutdown()
        controller._worker.join(5)
