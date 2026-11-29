import json
from pathlib import Path

import pytest

from media_downloader.models import DownloadOptions, Job, Mode, Status, safe_filename, validate_url
from media_downloader.storage import job_to_dict, load_jobs, read_json, write_json


@pytest.mark.parametrize(
    "url",
    [
        "file:///tmp/a",
        "javascript:alert(1)",
        "--exec whoami",
        "https://",
        "http://user:pass@example.org/v",
        "https://a/\nb",
        "https://a:bad/x",
    ],
)
def test_invalid_urls_rejected(url):
    with pytest.raises(ValueError):
        validate_url(url)


def test_filename_handles_windows_reserved_names_and_traversal():
    assert safe_filename("CON.mp4") == "_CON.mp4"
    assert safe_filename("../file:name. ") == "_file_name"
    assert len(safe_filename("я" * 300)) == 120


def test_progressive_does_not_accept_4k():
    with pytest.raises(ValueError):
        DownloadOptions(Path("out"), mode=Mode.PROGRESSIVE, height=2160)


def test_queue_restores_interrupted_jobs_without_autostart_and_preserves_options(tmp_path):
    options = DownloadOptions(tmp_path / "Видео", mode=Mode.AUDIO, bitrate=320, custom_name="Тест")
    job = Job("https://example.org/video", options, status=Status.PAUSED)
    path = tmp_path / "queue.json"
    write_json(path, [job_to_dict(job)])
    (loaded,) = load_jobs(path)
    assert loaded.options == options
    assert loaded.id == job.id
    assert loaded.status == Status.QUEUED
    assert "Прервано" in loaded.message


def test_corrupt_queue_entries_cannot_escape_workspace(tmp_path):
    good = job_to_dict(Job("https://example.org/video", DownloadOptions(tmp_path)))
    bad = {**good, "id": "../../elsewhere"}
    path = tmp_path / "queue.json"
    write_json(path, [None, bad, good, good, {"url": "bad"}])
    assert len(load_jobs(path)) == 1
    path.write_text("truncated {", encoding="utf-8")
    assert load_jobs(path) == []


def test_atomic_save_keeps_old_file_on_serialization_failure(tmp_path):
    path = tmp_path / "settings.json"
    write_json(path, {"old": "данные"})
    with pytest.raises(TypeError):
        write_json(path, {"bad": object()})
    assert read_json(path, {}) == {"old": "данные"}
    assert list(tmp_path.glob("*.tmp")) == []
    assert json.loads(path.read_text(encoding="utf-8")) == {"old": "данные"}


def test_failure_details_survive_restart(tmp_path):
    job = Job(
        "https://example.org/a",
        DownloadOptions(tmp_path),
        status=Status.FAILED,
        message="HTTP 403",
        progress=35,
    )
    path = tmp_path / "queue.json"
    write_json(path, [job_to_dict(job)])
    (loaded,) = load_jobs(path)
    assert loaded.message == "HTTP 403"
    assert loaded.progress == 35
