"""Explicit packaged-worker tests, run after PyInstaller has produced the executable."""

import os
from pathlib import Path

from media_downloader.engine import DownloadEngine
from media_downloader.models import DownloadOptions, Job, Mode
from media_downloader.process import ProcessRunner
from tests.test_media_integration import media_server as media_server
from tests.test_media_integration import (
    test_truncated_http_response_recovers_through_single_connection as recover_truncated,
)


def test_frozen_worker_download(media_server, tmp_path, monkeypatch):
    # Run this test only when the build path is explicitly supplied.
    executable = os.environ["VD_FROZEN_EXE"]
    url, binaries = media_server
    monkeypatch.setattr(
        "media_downloader.commands.worker_command", lambda: [executable, "--yt-dlp-worker"]
    )
    options = DownloadOptions(tmp_path, mode=Mode.MP4, height=0, gpu=False)
    outputs = DownloadEngine(binaries, lambda _: None).run(Job(url, options), ProcessRunner())
    assert Path(outputs[0]).suffix == ".mp4"
    assert Path(outputs[0]).stat().st_size > 1000


def test_frozen_worker_recovers_truncated_http(media_server, tmp_path, monkeypatch):
    executable = os.environ["VD_FROZEN_EXE"]
    monkeypatch.setattr(
        "media_downloader.commands.worker_command", lambda: [executable, "--yt-dlp-worker"]
    )
    recover_truncated(media_server, tmp_path)
