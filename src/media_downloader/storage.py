from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from media_downloader.models import DownloadOptions, Job, Mode, Status
from media_downloader.services import Service


def data_directory() -> Path:
    override = os.environ.get("MEDIA_DOWNLOADER_DATA_DIR")
    if override:
        return Path(override).expanduser()
    return Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share")) / (
        "MediaDownloader"
    )


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_json(path: Path, value) -> None:
    """Replace atomically, preserving the previous file if writing fails."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix=path.name, suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def job_to_dict(job: Job) -> dict:
    options = job.options
    return {
        "id": job.id,
        "url": job.url,
        "status": job.status.value,
        "progress": job.progress,
        "message": job.message,
        "outputs": job.outputs,
        "options": {
            "folder": str(options.folder),
            "mode": options.mode.value,
            "height": options.height,
            "bitrate": options.bitrate,
            "custom_name": options.custom_name,
            "aria2": options.aria2,
            "gpu": options.gpu,
            "playlist": options.playlist,
            "service": options.service.value,
        },
    }


def load_jobs(path: Path) -> list[Job]:
    records = read_json(path, [])
    if not isinstance(records, list):
        return []
    result = []
    for record in records:
        try:
            raw_options = dict(record["options"])
            raw_options["folder"] = Path(raw_options["folder"])
            raw_options["mode"] = Mode(raw_options["mode"])
            raw_options["service"] = Service(raw_options.get("service", Service.AUTO))
            status = Status(record["status"])
            interrupted = status in {Status.RUNNING, Status.PAUSED}
            identifier = record["id"]
            if not isinstance(identifier, str) or not re.fullmatch(r"[a-f0-9]{32}", identifier):
                continue
            job = Job(
                url=record["url"],
                options=DownloadOptions(**raw_options),
                id=identifier,
                status=Status.QUEUED if interrupted else status,
                message="Прервано при закрытии. Можно продолжить."
                if interrupted
                else str(record.get("message", "")),
                progress=0 if interrupted else max(0, min(100, float(record.get("progress", 0)))),
                outputs=[str(item) for item in record.get("outputs", [])],
            )
            if all(existing.id != identifier for existing in result):
                result.append(job)
        except (ValueError, TypeError, KeyError, AttributeError):
            continue
    return result
