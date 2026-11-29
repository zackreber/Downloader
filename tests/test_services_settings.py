import pytest

from media_downloader.models import DownloadOptions, Job
from media_downloader.services import Service, extractor_args
from media_downloader.settings import load_settings
from media_downloader.storage import job_to_dict, load_jobs, write_json


@pytest.mark.parametrize(
    "url,service",
    [
        ("https://youtu.be/id", Service.YOUTUBE_INSTAGRAM),
        ("https://www.instagram.com/p/id", Service.YOUTUBE_INSTAGRAM),
        ("https://www.threads.com/@user/post/id", Service.THREADS),
        ("https://threads.net/@user/post/id", Service.THREADS),
        ("https://x.com/user/status/1", Service.TWITTER),
        ("https://mobile.twitter.com/user/status/1", Service.TWITTER),
        ("https://t.co/test", Service.TWITTER),
    ],
)
def test_supported_services_and_subdomains(tmp_path, url, service):
    options = DownloadOptions(tmp_path, service=service)
    job = Job(url, options)
    path = tmp_path / "queue.json"
    write_json(path, [job_to_dict(job)])
    assert load_jobs(path)[0].options.service == service


@pytest.mark.parametrize(
    "url",
    [
        "https://example.org/?next=youtube.com",
        "https://youtube.com.example.org/watch?v=id",
        "https://notyoutube.com/watch?v=id",
        "https://example.org/youtu.be/id",
    ],
)
def test_service_validation_does_not_trust_url_substrings(tmp_path, url):
    with pytest.raises(ValueError, match="сервису"):
        Job(url, DownloadOptions(tmp_path, service=Service.YOUTUBE_INSTAGRAM))


def test_twitter_workaround_is_limited_to_real_twitter_hosts():
    assert extractor_args("https://x.com/user/status/1") == [
        "--extractor-args",
        "twitter:api=graphql",
    ]
    assert extractor_args("https://x.com.example.org/status/1") == []
    assert extractor_args("https://threads.com/@user/post/1") == []


def test_settings_migrate_without_overwriting_legacy_or_current_config(tmp_path):
    legacy = tmp_path / "legacy.json"
    write_json(legacy, {"save_dir": "D:/Videos"})
    before = legacy.read_bytes()
    assert load_settings(tmp_path, legacy)["folder"] == "D:/Videos"
    assert legacy.read_bytes() == before
    write_json(tmp_path / "settings.json", {"folder": "E:/New"})
    assert load_settings(tmp_path, legacy)["folder"] == "E:/New"


def test_invalid_settings_recover_to_defaults(tmp_path):
    write_json(tmp_path / "settings.json", ["invalid"])
    legacy = tmp_path / "absent.json"
    assert load_settings(tmp_path, legacy)["folder"]
