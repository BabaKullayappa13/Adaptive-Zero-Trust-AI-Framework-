"""Regression tests for environment URL/secret normalization and Neon error classification."""

import sys
from pathlib import Path

import httpx

backend_dir = str(Path(__file__).resolve().parent.parent / "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from env_config import (  # noqa: E402
    clean_env_value,
    env_has_control_chars,
    first_env_url,
    get_env,
    normalize_url,
    normalize_url_list,
)
from neon_network import classify_neon_error, diagnose_neon_http_endpoint  # noqa: E402

NEON_URL = "https://ep-restless-band-b31eim5w.neonauth.c-4.ap-southeast-1.aws.neon.tech/neondb/auth"


def test_clean_env_value_removes_trailing_newline_and_quotes():
    assert clean_env_value(f"{NEON_URL}\n") == NEON_URL
    assert clean_env_value(f'  "{NEON_URL}"\r\n') == NEON_URL
    assert clean_env_value("secret-key\r\n") == "secret-key"
    assert clean_env_value("line one\nline two") == "line oneline two"


def test_normalize_url_accepts_newline_and_rejects_malformed():
    assert normalize_url(f"{NEON_URL}\n") == NEON_URL
    assert normalize_url(f"{NEON_URL}/\n") == NEON_URL
    assert normalize_url(" https://example.neon.tech/neondb/auth\r\n") == "https://example.neon.tech/neondb/auth"
    assert normalize_url("not-a-url") == ""
    assert normalize_url("ftp://example.neon.tech/auth") == ""
    assert normalize_url("https://example.neon.tech:notaport/auth") == ""
    assert normalize_url("\n\n") == ""


def test_first_env_url_skips_invalid_primary(monkeypatch):
    monkeypatch.setenv("NEON_AUTH_URL", "  \n")
    monkeypatch.setenv("NEON_AUTH_BASE_URL", f"{NEON_URL}\n")
    assert first_env_url("NEON_AUTH_URL", "NEON_AUTH_BASE_URL") == NEON_URL


def test_get_env_detects_control_characters(monkeypatch):
    monkeypatch.setenv("ADMIN_ACCESS_KEY", "value-with-newline\n")
    assert get_env("ADMIN_ACCESS_KEY") == "value-with-newline"
    assert env_has_control_chars("ADMIN_ACCESS_KEY") is True
    monkeypatch.setenv("ADMIN_ACCESS_KEY", "value-clean")
    assert env_has_control_chars("ADMIN_ACCESS_KEY") is False


def test_normalize_url_list_handles_newlines_wildcards_and_duplicates():
    raw = "https://frontend.example.app,\nhttp://localhost:3000\n,*,https://frontend.example.app/"
    assert normalize_url_list(raw) == ["https://frontend.example.app", "http://localhost:3000"]
    assert normalize_url_list(None) == []


def test_classify_neon_error_reports_meaningful_invalid_url_message():
    exc = httpx.InvalidURL("Invalid non-printable ASCII character in URL, '\\n' at position 87.")
    diag = classify_neon_error(exc, f"{NEON_URL}\n")
    assert diag["category"] == "invalid_url"
    assert "newline" in diag["message"].lower()
    assert "NEON_AUTH_URL" in diag["message"]
    assert NEON_URL not in diag["message"]


def test_diagnose_endpoint_rejects_malformed_url_without_network(monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("network call should not happen for malformed URL")

    monkeypatch.setattr("neon_network.resolve_host", fail_if_called)
    diag = diagnose_neon_http_endpoint("ftp://bad-scheme", "/ok", 1.0)
    assert diag["configured"] is True
    assert diag["reachable"] is False
    assert diag["category"] == "invalid_url"
    assert "line breaks" in diag["message"].lower() or "newline" in diag["message"].lower()


def test_diagnose_endpoint_returns_unconfigured_for_empty_url():
    diag = diagnose_neon_http_endpoint("  \n", "/ok", 1.0)
    assert diag["configured"] is False
    assert diag["category"] == "unconfigured"


def test_security_module_normalizes_render_style_env(monkeypatch):
    """Load security.py fresh with trailing-newline env values like Render stored."""
    import importlib

    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("SECRET_KEY", "unit-test-secret-key\n")
    monkeypatch.setenv("NEON_AUTH_URL", f"{NEON_URL}\n")
    monkeypatch.setenv("NEON_AUTH_JWKS_URL", f"{NEON_URL}/.well-known/jwks.json\n")
    monkeypatch.setenv("NEON_AUTH_ISSUER", "")
    monkeypatch.setenv("ADMIN_ACCESS_KEY", "admin-test-key\n")

    if "security" in sys.modules:
        security = importlib.reload(sys.modules["security"])
    else:
        security = importlib.import_module("security")

    assert security.NEON_AUTH_URL == NEON_URL
    assert security.NEON_AUTH_JWKS_URL == f"{NEON_URL}/.well-known/jwks.json"
    assert "\n" not in security.NEON_AUTH_JWKS_URL
    assert any("NEON_AUTH_URL" in warning for warning in security.NEON_CONFIG_WARNINGS)
