import pytest

from app.core.patterns import SERVICES, validate_url


def test_services_list():
    assert len(SERVICES) == 3


@pytest.mark.parametrize(
    ("service", "url", "expected"),
    [
        ("YouTube / Instagram", "https://www.youtube.com/watch?v=dQw4w9WgXcQ", True),
        ("YouTube / Instagram", "https://youtu.be/dQw4w9WgXcQ", True),
        ("YouTube / Instagram", "https://instagram.com/p/B000000/", True),
        ("YouTube / Instagram", "https://dropbox.com/youtube.com", False),
        ("YouTube / Instagram", "https://reddit.com/r/youtube.com", False),
        ("YouTube / Instagram", "https://evil.com/?q=youtube.com", False),
        ("Threads", "https://www.threads.net/@zuck/post/123", True),
        ("Threads", "https://threads.com/@user", True),
        ("Threads", "https://dropbox.com/threads.net", False),
        ("Twitter (X)", "https://twitter.com/user/status/123", True),
        ("Twitter (X)", "https://x.com/user/status/123", True),
        ("Twitter (X)", "https://t.co/abc123xyz", True),
        ("Twitter (X)", "https://dropbox.com/x.com", False),
        ("Twitter (X)", "https://notx.com", False),
    ],
)
def test_validate_url(service, url, expected):
    assert validate_url(url, service) == expected
