from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from media_downloader.services import Service, validate_service


class Mode(StrEnum):
    ORIGINAL = "original"
    PROGRESSIVE = "progressive"
    MP4 = "mp4"
    MKV = "mkv"
    AUDIO = "audio"
    VIDEO = "video"
    THUMBNAIL = "thumbnail"


MODE_LABELS = {
    Mode.VIDEO: "Только видео · без звука",
    Mode.THUMBNAIL: "Фото / Обложка",
    Mode.ORIGINAL: "Оригинал · MKV",
    Mode.PROGRESSIVE: "Готовый MP4 · без обработки",
    Mode.MP4: "Для ТВ · H.264 / MP4",
    Mode.MKV: "H.264 / MKV · высокое качество",
    Mode.AUDIO: "Только аудио · MP3",
}
MODE_HINTS = {
    Mode.VIDEO: "Видеодорожка без аудио. Из объединённого потока звук удаляет FFmpeg.",
    Mode.THUMBNAIL: "Сохранение обложки, предоставленной сайтом, без загрузки видео.",
    Mode.ORIGINAL: "Лучшие доступные дорожки. Слияние в MKV без потери качества.",
    Mode.PROGRESSIVE: (
        "Видео со звуком в одном MP4. Без FFmpeg; такие форматы есть не у всех видео."
    ),
    Mode.MP4: "Перекодирование в H.264 + AAC, yuv420p. Время зависит от видео и компьютера.",
    Mode.MKV: "Перекодирование в H.264 + Vorbis с приоритетом качества. Контейнер MKV.",
    Mode.AUDIO: "Извлечение звука в MP3. Битрейт выбирается отдельно от качества видео.",
}
QUALITY_LABELS = {
    "Лучшее доступное": 0,
    "2160p · 4K": 2160,
    "1440p · 2K": 1440,
    "1080p · Full HD": 1080,
    "720p · HD": 720,
    "480p": 480,
    "360p": 360,
}


class Status(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


STATUS_LABELS = {
    Status.QUEUED: "В очереди",
    Status.RUNNING: "Загрузка",
    Status.PAUSED: "Пауза",
    Status.DONE: "Готово",
    Status.FAILED: "Ошибка",
    Status.CANCELLED: "Отменено",
}


def validate_url(value: str) -> str:
    value = value.strip()
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as exc:
        raise ValueError("Некорректная ссылка.") from exc
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or any(c.isspace() or ord(c) < 32 for c in value)
        or port == 0
    ):
        raise ValueError("Нужна полная ссылка http:// или https:// без логина и пароля.")
    return value


def safe_filename(value: str) -> str:
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", value).strip(" .")[:120].rstrip(" .")
    if value and re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", value):
        value = f"_{value}"
    return value


@dataclass(frozen=True)
class DownloadOptions:
    folder: Path
    mode: Mode = Mode.ORIGINAL
    height: int = 1080
    bitrate: int = 192
    custom_name: str = ""
    aria2: bool = False
    gpu: bool = True
    playlist: bool = False
    service: Service = Service.AUTO

    def __post_init__(self) -> None:
        if not str(self.folder).strip():
            raise ValueError("Выберите папку сохранения.")
        if self.height not in QUALITY_LABELS.values():
            raise ValueError("Неизвестное качество видео.")
        if self.bitrate not in {128, 192, 240, 320}:
            raise ValueError("Неизвестный битрейт.")
        if self.mode == Mode.PROGRESSIVE and self.height > 720:
            raise ValueError("Для готового MP4 выберите качество до 720p.")
        if self.custom_name.strip() and not safe_filename(self.custom_name):
            raise ValueError("В имени файла должны быть буквы или цифры.")


@dataclass
class Job:
    url: str
    options: DownloadOptions
    id: str = field(default_factory=lambda: uuid4().hex)
    status: Status = Status.QUEUED
    progress: float = 0
    message: str = ""
    outputs: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.url = validate_url(self.url)
        validate_service(self.url, self.options.service)


@dataclass(frozen=True)
class Event:
    kind: str
    job_id: str = ""
    data: dict = field(default_factory=dict)
