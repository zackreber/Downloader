import re

SERVICES: tuple[str, ...] = ("YouTube / Instagram", "Threads", "Twitter (X)")

CHANGELOG_VERSION_RE = re.compile(
    r"""
    ^##\s+
    (?P<version>v[0-9]+\.[0-9]+\.[0-9]+(?:\.[0-9]+)?)
    """,
    re.VERBOSE,
)

SERVICE_URL_PATTERNS: dict[str, re.Pattern[str]] = {
    "YouTube / Instagram": re.compile(
        r"""
        ^https?://
        (?:
            (?:[a-zA-Z0-9-]+\.)*
            (?:youtube\.com|youtu\.be|instagram\.com)
        )
        (?:[/?#].*)?
        $
        """,
        re.VERBOSE | re.IGNORECASE,
    ),
    "Threads": re.compile(
        r"""
        ^https?://
        (?:
            (?:[a-zA-Z0-9-]+\.)*
            (?:threads\.net|threads\.com)
        )
        (?:[/?#].*)?
        $
        """,
        re.VERBOSE | re.IGNORECASE,
    ),
    "Twitter (X)": re.compile(
        r"""
        ^https?://
        (?:
            (?:[a-zA-Z0-9-]+\.)*
            (?:twitter\.com|x\.com|t\.co)
        )
        (?:[/?#].*)?
        $
        """,
        re.VERBOSE | re.IGNORECASE,
    ),
}


def validate_url(url: str, service: str) -> bool:
    if not url or not isinstance(url, str):
        return False
    pattern = SERVICE_URL_PATTERNS.get(service)
    if not pattern:
        return False
    return bool(pattern.match(url.strip()))
