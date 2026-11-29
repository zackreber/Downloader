"""Service selection and URL validation, independent from Tk and networking."""

from enum import StrEnum
from urllib.parse import urlsplit


class Service(StrEnum):
    AUTO = "auto"
    YOUTUBE_INSTAGRAM = "youtube_instagram"
    THREADS = "threads"
    TWITTER = "twitter"


SERVICE_LABELS = {
    Service.AUTO: "Авто · любой сайт yt-dlp",
    Service.YOUTUBE_INSTAGRAM: "YouTube / Instagram",
    Service.THREADS: "Threads",
    Service.TWITTER: "Twitter (X)",
}
DOMAINS = {
    Service.YOUTUBE_INSTAGRAM: ("youtube.com", "youtu.be", "instagram.com"),
    Service.THREADS: ("threads.net", "threads.com"),
    Service.TWITTER: ("twitter.com", "x.com", "t.co"),
}


def validate_service(url: str, service: Service) -> None:
    if service == Service.AUTO:
        return
    hostname = (urlsplit(url).hostname or "").lower().rstrip(".")
    if not any(
        hostname == domain or hostname.endswith("." + domain) for domain in DOMAINS[service]
    ):
        raise ValueError(f"Ссылка не относится к сервису {SERVICE_LABELS[service]}.")


def extractor_args(url: str) -> list[str]:
    hostname = (urlsplit(url).hostname or "").lower().rstrip(".")
    if any(
        hostname == domain or hostname.endswith("." + domain) for domain in DOMAINS[Service.TWITTER]
    ):
        return ["--extractor-args", "twitter:api=graphql"]
    return []
