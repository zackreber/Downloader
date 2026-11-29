"""Bounded recovery for interrupted transfers, without treating access errors as retries."""

from __future__ import annotations

import re
from enum import StrEnum
from urllib.parse import urlsplit

from media_downloader.models import Mode


class TransferProfile(StrEnum):
    DEFAULT = "default"
    SINGLE_CONNECTION = "single_connection"
    SMALL_CHUNKS = "small_chunks"
    STEREO = "stereo"


def is_youtube_url(url: str) -> bool:
    host = (urlsplit(url).hostname or "").lower().rstrip(".")
    return any(
        host == domain or host.endswith("." + domain)
        for domain in ("youtube.com", "youtu.be", "youtube-nocookie.com")
    )


def transfer_profiles(url: str, mode: Mode, has_aria2: bool) -> list[TransferProfile]:
    profiles = [TransferProfile.DEFAULT]
    profiles.append(
        TransferProfile.SINGLE_CONNECTION if has_aria2 else TransferProfile.SMALL_CHUNKS
    )
    if is_youtube_url(url) and mode not in {Mode.PROGRESSIVE, Mode.VIDEO, Mode.THUMBNAIL}:
        profiles.append(TransferProfile.STEREO)
    return profiles


def recoverable_transfer_error(error: Exception) -> bool:
    message = str(error)
    if re.search(r"(?:HTTP(?: Error)?\s*|status(?: code)?[=: ]+)(?:401|403|404)\b", message, re.I):
        return False
    return bool(
        re.search(
            r"bytes read[\s\S]*?more expected|incomplete.?read|timed? out|timeout|"
            r"connection (?:reset|aborted|closed)|remote end closed|"
            r"got EOF from the server|unexpected (?:end of file|EOF)|"
            r"(?:HTTP(?: Error)?\s*|status(?: code)?[=: ]+)50[0234]\b",
            message,
            re.I,
        )
    )


def redact_media_urls(message: str) -> str:
    def replace(match: re.Match) -> str:
        url = match.group(0)
        try:
            host = (urlsplit(url).hostname or "").lower()
        except ValueError:
            return "[некорректная ссылка скрыта]"
        if host == "googlevideo.com" or host.endswith(".googlevideo.com"):
            return "[временная ссылка на медиапоток скрыта]"
        return url

    return re.sub(r"https?://[^\s\"'<>]+", replace, message)
