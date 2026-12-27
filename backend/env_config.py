"""Safe environment value helpers shared by backend modules.

Hosting dashboards often store copied values with a trailing newline or
surrounding whitespace. Control characters are removed before values reach
URL parsers, HTTP clients, headers, or cryptographic comparisons so
configuration noise cannot break authentication.
"""

import os
from typing import Iterable, List, Optional, Tuple
from urllib.parse import urlparse, urlsplit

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


def normalize_origin(value: Optional[str]) -> str:
    """Return a canonical scheme://host[:port] origin, or an empty string if invalid."""
    cleaned = normalize_url(value)
    if not cleaned:
        return ""
    parsed = urlsplit(cleaned)
    if parsed.username is not None or parsed.password is not None:
        return ""
    if parsed.query or parsed.fragment:
        return ""
    if parsed.path not in ("", "/"):
        return ""
    try:
        port = parsed.port
    except ValueError:
        return ""
    host = (parsed.hostname or "").lower()
    if not host:
        return ""
    scheme = parsed.scheme.lower()
    netloc = f"[{host}]" if ":" in host else host
    if port and not ((scheme == "http" and port == 80) or (scheme == "https" and port == 443)):
        netloc = f"{netloc}:{port}"
    return f"{scheme}://{netloc}"


def validate_callback_url(
    value: Optional[str],
    allowed_origins: Iterable[str],
    expected_path: Optional[str] = None,
) -> Tuple[Optional[str], str]:
    """Validate an absolute callback URL against trusted origins and a fixed frontend route.

    Returns (normalized_url, "") when valid, otherwise (None, reason). This prevents open
    redirects and rejects whitespace, control characters, credentials, and fragments before
    any URL is forwarded to an identity provider.
    """
    raw_value = value if isinstance(value, str) else ""
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw_value):
        return None, "Callback URL must not contain control characters or newlines."
    cleaned = clean_env_value(value)
    if not cleaned:
        return None, "Callback URL is required."
    if any(ch.isspace() for ch in cleaned):
        return None, "Callback URL must not contain whitespace."
    if "\\" in cleaned:
        return None, "Callback URL contains invalid characters."

    parsed = urlsplit(cleaned)
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https") or not parsed.netloc or not parsed.hostname:
        return None, "Callback URL must be an absolute HTTP or HTTPS URL."
    if parsed.username is not None or parsed.password is not None:
        return None, "Callback URL must not include credentials."
    if parsed.fragment:
        return None, "Callback URL must not include a fragment."
    try:
        parsed.port
    except ValueError:
        return None, "Callback URL has an invalid port."

    origin = normalize_origin(f"{scheme}://{parsed.netloc}")
    if not origin:
        return None, "Callback URL is malformed."
    trusted = {o for o in (normalize_origin(candidate) for candidate in allowed_origins) if o}
    if origin not in trusted:
        return None, "Callback URL origin is not allowed."

    path = parsed.path or "/"
    if expected_path and path.rstrip("/") != expected_path.rstrip("/"):
        return None, f"Callback URL path must be {expected_path}."
    normalized = f"{origin}{path if path != '/' else ''}"
    if parsed.query:
        normalized = f"{normalized}?{parsed.query}"
    return normalized, ""
