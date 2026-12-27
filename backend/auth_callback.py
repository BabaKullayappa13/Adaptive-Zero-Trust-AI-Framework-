"""Centralized frontend origin and callback URL policy for Neon Auth flows.

Neon Auth (Better Auth) rejects sign-up and password-reset OTP requests that carry
neither an absolute trusted callback/redirect URL nor a trusted ``Origin`` header.
Every redirect/callback handed to the provider is therefore resolved here:

* malformed URLs, embedded whitespace, and control characters are rejected;
* production is limited to trusted HTTPS application origins (localhost is dev-only);
* approved preview deployments are supported when their exact origin is listed in
  ``ALLOWED_ORIGINS`` / ``FRONTEND_URL``;
* comma-separated environment lists are tolerated and leading/trailing whitespace is
  removed before validation.
"""

from __future__ import annotations

import os
from typing import Iterable, List, Optional, Sequence, Tuple
from urllib.parse import urlsplit

from env_config import clean_env_value, normalize_origin, normalize_url_list, validate_callback_url

LOCAL_HOSTNAMES = {"localhost", "127.0.0.1", "::1"}
PRODUCTION_ENVIRONMENTS = {"production", "prod"}


def environment_is_production() -> bool:
    for name in ("ENVIRONMENT", "APP_ENV", "FASTAPI_ENV"):
        value = clean_env_value(os.getenv(name)).lower()
        if value:
            return value in PRODUCTION_ENVIRONMENTS
    return False


def is_local_origin(origin: Optional[str]) -> bool:
    if not origin:
        return False
    host = (urlsplit(origin).hostname or "").lower()
    return host in LOCAL_HOSTNAMES or host.endswith(".localhost")


def normalize_origins(values: Iterable[str], *, production: bool) -> List[str]:
    origins: List[str] = []
    for value in values:
        origin = normalize_origin(value)
        if not origin or origin in origins:
            continue
        if production and (not origin.startswith("https://") or is_local_origin(origin)):
            continue
        origins.append(origin)
    return origins


def trusted_origins(
    configured_origins: Iterable[str],
    *,
    production: bool,
    request_origin: Optional[str] = None,
) -> List[str]:
    """Return trusted application origins (explicit allowlist only)."""
    origins = normalize_origins(configured_origins, production=production)
    if not production and request_origin:
        candidate = normalize_origin(request_origin)
        if candidate and is_local_origin(candidate) and candidate not in origins:
            origins.append(candidate)
    return origins


def primary_origin(
    configured_origins: Iterable[str],
    *,
    production: bool,
    frontend_origins: Iterable[str] = (),
    request_origin: Optional[str] = None,
) -> str:
    """Choose the canonical frontend origin used for provider callbacks/headers."""
    origins = trusted_origins(configured_origins, production=production, request_origin=request_origin)
    if not origins:
        return ""
    if not production and request_origin:
        candidate = normalize_origin(request_origin)
        if candidate and candidate in origins:
            return candidate
    for value in frontend_origins:
        origin = normalize_origin(value)
        if origin and origin in origins:
            return origin
    for origin in origins:
        if origin.startswith("https://") and not is_local_origin(origin):
            return origin
    return origins[0]


def origin_of(url: Optional[str]) -> str:
    if not url or not isinstance(url, str):
        return ""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return ""
    return normalize_origin(f"{parts.scheme}://{parts.netloc}")


def resolve_callback_url(
    *,
    path: str,
    configured_origins: Iterable[str],
    production: bool,
    frontend_origins: Iterable[str] = (),
    request_origin: Optional[str] = None,
    requested: Optional[str] = None,
    allowed_paths: Optional[Sequence[str]] = None,
) -> Tuple[Optional[str], str]:
    """Resolve a validated absolute callback URL, or return (None, reason)."""
    origins = trusted_origins(configured_origins, production=production, request_origin=request_origin)
    paths = {entry.rstrip("/") or "/" for entry in (allowed_paths or (path,))}
    raw_requested = requested.strip() if isinstance(requested, str) else requested

    if raw_requested:
        normalized, reason = validate_callback_url(raw_requested, origins)
        if not normalized:
            return None, reason
        if (urlsplit(normalized).path or "/").rstrip("/") not in paths:
            return None, f"Callback URL path must be one of: {', '.join(sorted(paths))}."
        return normalized, ""

    origin = primary_origin(
        configured_origins,
        production=production,
        frontend_origins=frontend_origins,
        request_origin=request_origin,
    )
    if not origin:
        return None, "No trusted HTTPS frontend origin is configured for this environment."
    normalized, reason = validate_callback_url(f"{origin}{path}", origins, expected_path=path)
    if not normalized:
        return None, reason
    return normalized, ""


__all__ = [
    "environment_is_production",
    "is_local_origin",
    "normalize_origins",
    "origin_of",
    "primary_origin",
    "resolve_callback_url",
    "trusted_origins",
]
