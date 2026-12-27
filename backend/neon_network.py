"""
Resilient Neon Network & DNS Diagnostic Module
Handles OS DNS resolution with automatic RFC 8484 DNS-over-HTTPS (DoH) fallback
when local/campus DNS servers refuse queries for *.neon.tech / *.aws.neon.tech,
while strictly preserving TLS SNI and certificate verification.
"""

import ipaddress
import socket
import ssl
import threading
import time
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

import httpcore
import httpx

from env_config import normalize_url

_DNS_CACHE: Dict[str, Tuple[str, float, str]] = {}
_DNS_LOCK = threading.Lock()


class NeonDNSResolutionError(OSError):
    """Raised when both OS DNS and DoH fallback fail to resolve a hostname."""

    def __init__(self, hostname: str, message: str):
        super().__init__(11001, message)
        self.hostname = hostname


def _is_ip_literal(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def _query_doh_a_record(hostname: str, timeout: float = 5.0) -> Tuple[Optional[str], int, str]:
    """
    Query DNS-over-HTTPS JSON endpoints using direct IP literals first
    (1.1.1.1 and 8.8.8.8) so resolution succeeds even when local DNS refuses queries.
    """
    providers = [
        ("doh_cloudflare", f"https://1.1.1.1/dns-query?name={hostname}&type=A"),
        ("doh_google_ip", f"https://8.8.8.8/resolve?name={hostname}&type=A"),
        ("doh_google", f"https://dns.google/resolve?name={hostname}&type=A"),
    ]
    for source_name, url in providers:
        try:
            resp = httpx.get(
                url,
                headers={"Accept": "application/dns-json"},
                timeout=timeout,
            )
            if resp.status_code != 200:
                continue
            data = resp.json()
            if data.get("Status") != 0:
                continue
            for ans in data.get("Answer", []):
                if ans.get("type") == 1 and ans.get("data"):
                    ip = str(ans["data"]).strip()
                    if _is_ip_literal(ip):
                        ttl = int(ans.get("TTL", 120) or 120)
                        return ip, max(60, min(ttl, 300)), source_name
        except Exception:
            continue
    return None, 0, "failed"


def resolve_host(hostname: str, port: int = 443, force_refresh: bool = False) -> Tuple[str, str]:
    """
    Resolve hostname to an IPv4 address.
    1. Returns IP literals directly.
    2. Checks TTL cache.
    3. Tries system DNS (socket.getaddrinfo).
    4. Falls back to RFC 8484 DoH when OS DNS fails with gaierror.
    Returns (ip_address, dns_source).
    """
    clean_host = (hostname or "").strip()
    if not clean_host:
        raise NeonDNSResolutionError(clean_host, "Empty hostname provided")

    if _is_ip_literal(clean_host):
        return clean_host, "ip_literal"

    now = time.monotonic()
    if not force_refresh:
        with _DNS_LOCK:
            cached = _DNS_CACHE.get(clean_host)
            if cached and cached[1] > now:
                return cached[0], cached[2]

    # 1. Standard OS DNS lookup
    sys_err: Optional[Exception] = None
    try:
        infos = socket.getaddrinfo(clean_host, port, socket.AF_INET, socket.SOCK_STREAM)
        if infos:
            ip = infos[0][4][0]
            with _DNS_LOCK:
                _DNS_CACHE[clean_host] = (ip, now + 120.0, "system")
            return ip, "system"
    except socket.gaierror as exc:
        sys_err = exc
    except Exception as exc:
        sys_err = exc

    # 2. DoH fallback (only reached when OS DNS fails)
    ip, ttl, source = _query_doh_a_record(clean_host)
    if ip:
        with _DNS_LOCK:
            _DNS_CACHE[clean_host] = (ip, now + float(ttl), source)
        return ip, source

    raise NeonDNSResolutionError(
        clean_host,
        f"DNS resolution failed for '{clean_host}' via system DNS ({sys_err}) and DoH fallback.",
    )


class ResilientAnyIOBackend(httpcore.AsyncNetworkBackend):
    """Async network backend that falls back to DoH IP resolution while preserving TLS SNI."""

    def __init__(self):
        from httpcore._backends.anyio import AnyIOBackend

        self._inner = AnyIOBackend()

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: Optional[float] = None,
        local_address: Optional[str] = None,
        socket_options=None,
    ):
        try:
            return await self._inner.connect_tcp(
                host,
                port,
                timeout=timeout,
                local_address=local_address,
                socket_options=socket_options,
            )
        except httpcore.ConnectError as exc:
            if _is_ip_literal(host):
                raise
            # Only retry with DoH if hostname resolution failed or refused
            try:
                ip, _ = resolve_host(host, port)
            except NeonDNSResolutionError:
                raise exc
            return await self._inner.connect_tcp(
                ip,
                port,
                timeout=timeout,
                local_address=local_address,
                socket_options=socket_options,
            )

    async def connect_unix_socket(self, path: str, timeout: Optional[float] = None, socket_options=None):
        return await self._inner.connect_unix_socket(path, timeout=timeout, socket_options=socket_options)

    async def sleep(self, seconds: float):
        return await self._inner.sleep(seconds)


class ResilientSyncBackend(httpcore.NetworkBackend):
    """Sync network backend that falls back to DoH IP resolution while preserving TLS SNI."""

    def __init__(self):
        from httpcore._backends.sync import SyncBackend

        self._inner = SyncBackend()

    def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: Optional[float] = None,
        local_address: Optional[str] = None,
        socket_options=None,
    ):
        try:
            return self._inner.connect_tcp(
                host,
                port,
                timeout=timeout,
                local_address=local_address,
                socket_options=socket_options,
            )
        except httpcore.ConnectError as exc:
            if _is_ip_literal(host):
                raise
            try:
                ip, _ = resolve_host(host, port)
            except NeonDNSResolutionError:
                raise exc
            return self._inner.connect_tcp(
                ip,
                port,
                timeout=timeout,
                local_address=local_address,
                socket_options=socket_options,
            )

    def connect_unix_socket(self, path: str, timeout: Optional[float] = None, socket_options=None):
        return self._inner.connect_unix_socket(path, timeout=timeout, socket_options=socket_options)

    def sleep(self, seconds: float):
        return self._inner.sleep(seconds)


def create_resilient_async_client(timeout: float = 12.0, **kwargs) -> httpx.AsyncClient:
    """Create an httpx.AsyncClient equipped with DoH DNS fallback and strict TLS validation."""
    transport = httpx.AsyncHTTPTransport(retries=1)
    transport._pool._network_backend = ResilientAnyIOBackend()
    return httpx.AsyncClient(transport=transport, timeout=timeout, **kwargs)


def create_resilient_sync_client(timeout: float = 10.0, **kwargs) -> httpx.Client:
    """Create a sync httpx.Client equipped with DoH DNS fallback and strict TLS validation."""
    transport = httpx.HTTPTransport(retries=1)
    transport._pool._network_backend = ResilientSyncBackend()
    return httpx.Client(transport=transport, timeout=timeout, **kwargs)


def classify_neon_error(exc: Exception, url: str = "") -> Dict[str, str]:
    """Categorize Neon Auth / DB connectivity failures without exposing secrets."""
    msg = str(exc)
    low = msg.lower()
    invalid_url_markers = (
        "invalid non-printable ascii character",
        "invalid url",
        "invalid port",
        "illegal character",
        "non-printable",
        "ascii character in url",
    )
    if (
        isinstance(exc, httpx.InvalidURL)
        or (isinstance(exc, ValueError) and "url" in low)
        or any(marker in low for marker in invalid_url_markers)
    ):
        return {
            "category": "invalid_url",
            "message": (
                "Neon Auth URL is malformed because it contains whitespace or control characters "
                "(such as a trailing newline). Remove line breaks from NEON_AUTH_URL, "
                "NEON_AUTH_BASE_URL and NEON_AUTH_JWKS_URL in the backend environment."
            ),
        }
    if isinstance(exc, NeonDNSResolutionError) or "11001" in low or "getaddrinfo" in low or "name or service not known" in low:
        return {
            "category": "dns_resolution",
            "message": f"DNS resolution failed for Neon host ({urlparse(url).hostname or 'unknown'}). Check network DNS or DoH reachability.",
        }
    if isinstance(exc, ssl.SSLError) or "ssl" in low or "certificate" in low or "tls" in low:
        return {
            "category": "ssl_failure",
            "message": "TLS/SSL verification failed while connecting to Neon service.",
        }
    if isinstance(exc, (httpx.ConnectTimeout, httpx.ReadTimeout, TimeoutError)) or "timed out" in low:
        return {
            "category": "network_connectivity",
            "message": "Connection to Neon service timed out. Check outbound HTTPS/firewall rules.",
        }
    if isinstance(exc, httpx.ConnectError) or "connection refused" in low or "network" in low:
        return {
            "category": "network_connectivity",
            "message": "Unable to establish network connection to Neon service.",
        }
    return {
        "category": "api_endpoint_failure",
        "message": f"Neon service request failed: {msg[:180]}",
    }


def diagnose_neon_http_endpoint(base_url: str, path: str = "/ok", timeout: float = 6.0) -> Dict[str, Any]:
    """Actively probe a Neon Auth HTTPS endpoint and report exact DNS/TLS/HTTP diagnostics."""
    raw_url = (base_url or "").strip()
    if not raw_url:
        return {
            "configured": False,
            "reachable": False,
            "category": "unconfigured",
            "dns_source": None,
            "resolved_ip": None,
            "http_status": None,
            "message": "Neon Auth URL is not configured.",
        }

    clean_url = normalize_url(raw_url)
    if not clean_url:
        return {
            "configured": True,
            "reachable": False,
            "category": "invalid_url",
            "dns_source": None,
            "resolved_ip": None,
            "http_status": None,
            "message": (
                "Neon Auth URL is malformed. Remove line breaks or invalid characters from "
                "NEON_AUTH_URL, NEON_AUTH_BASE_URL and NEON_AUTH_JWKS_URL."
            ),
        }

    parsed = urlparse(clean_url)
    host = parsed.hostname or ""
    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    try:
        resolved_ip, dns_source = resolve_host(host, port)
    except Exception as exc:
        diag = classify_neon_error(exc, clean_url)
        return {
            "configured": True,
            "reachable": False,
            "category": diag["category"],
            "dns_source": "failed",
            "resolved_ip": None,
            "http_status": None,
            "message": diag["message"],
        }

    target = f"{clean_url}/{path.lstrip('/')}"
    try:
        with create_resilient_sync_client(timeout=timeout) as client:
            resp = client.get(target)
        ok = 200 <= resp.status_code < 400
        return {
            "configured": True,
            "reachable": ok,
            "category": "ok" if ok else "api_endpoint_failure",
            "dns_source": dns_source,
            "resolved_ip": resolved_ip,
            "http_status": resp.status_code,
            "message": "Neon Auth reachable" if ok else f"Neon Auth returned HTTP {resp.status_code}",
        }
    except Exception as exc:
        diag = classify_neon_error(exc, clean_url)
        return {
            "configured": True,
            "reachable": False,
            "category": diag["category"],
            "dns_source": dns_source,
            "resolved_ip": resolved_ip,
            "http_status": None,
            "message": diag["message"],
        }
