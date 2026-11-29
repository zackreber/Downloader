from unittest.mock import MagicMock

from app.core.engine import DownloadResult
from app.core.workers import start_download_thread


def test_start_download_thread_success():
    engine = MagicMock()
    success_result = DownloadResult(
        success=True, message="OK", save_path="/tmp", downloaded_file="/tmp/v.mp4"
    )
    engine.download.return_value = success_result

    success_called = []
    error_called = []
    logs = []
    progresses = []

    t = start_download_thread(
        engine,
        url="https://youtube.com/watch?v=123",
        save_path="/tmp",
        option="Best",
        service="YouTube / Instagram",
        on_progress=progresses.append,
        on_log=logs.append,
        on_success=success_called.append,
        on_error=error_called.append,
    )
    t.join(timeout=2.0)

    assert len(success_called) == 1
    assert success_called[0] == success_result
    assert len(error_called) == 0


def test_start_download_thread_error():
    engine = MagicMock()
    engine.download.side_effect = Exception("Download failed")

    success_called = []
    error_called = []

    t = start_download_thread(
        engine,
        url="https://youtube.com/watch?v=123",
        save_path="/tmp",
        option="Best",
        service="YouTube / Instagram",
        on_progress=lambda p: None,
        on_log=lambda message_str: None,
        on_success=success_called.append,
        on_error=error_called.append,
    )
    t.join(timeout=2.0)

    assert len(success_called) == 0
    assert len(error_called) == 1
    assert "Download failed" in error_called[0]
