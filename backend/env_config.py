"""Safe environment value helpers shared by backend modules.

Hosting dashboards often store copied values with a trailing newline or
surrounding whitespace. Control characters are removed before values reach
URL parsers, HTTP clients, headers, or cryptographic comparisons so
configuration noise cannot break authentication.
"""

import os
from typing import List, Optional
from urllib.parse import urlparse

_CONTROL_CHAR_LIMIT = 32
_DELETE_CHAR = 127


def clean_env_value(raw: Optional[str], default: str = "") -> str:
    """Strip control characters, surrounding whitespace, and matching quotes."""
    if raw is None:
        return default
    cleaned = "".join(ch for ch in raw if ord(ch) >= _CONTROL_CHAR_LIMIT and ord(ch) != _DELETE_CHAR)
    cleaned = cleaned.strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ("'", '"'):
        cleaned = cleaned[1:-1].strip()
    return cleaned or default


def get_env(name: str, default: str = "") -> str:
    return clean_env_value(os.getenv(name), default)


def env_has_control_chars(name: str) -> bool:
    raw = os.getenv(name)
    return bool(raw and any(ord(ch) < _CONTROL_CHAR_LIMIT or ord(ch) == _DELETE_CHAR for ch in raw))


def normalize_url(value: Optional[str]) -> str:
    """Return a clean http(s) URL without trailing slash, or an empty string."""
    cleaned = clean_env_value(value)
    if not cleaned:
        return ""
    cleaned = "".join(cleaned.split())
    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc or not parsed.hostname:
        return ""
    try:
        parsed.port
    except ValueError:
        return ""
    return cleaned.rstrip("/")


def get_env_url(name: str) -> str:
    return normalize_url(os.getenv(name))


def first_env_url(*names: str) -> str:
    """Return the first configured, valid URL among the supplied env var names."""
    for name in names:
        url = get_env_url(name)
        if url:
            return url
    return ""


def normalize_url_list(raw: Optional[str]) -> List[str]:
    """Parse a comma-separated list of URLs/origins, dropping malformed and wildcard entries."""
    cleaned = clean_env_value(raw)
    if not cleaned:
        return []
    invalid = {"*"}
    urls: List[str] = []
    for part in cleaned.split(","):
        url = normalize_url(part)
        if url and url not in invalid and url not in urls:
            urls.append(url)
    return urls
