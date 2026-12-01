"""HTTP client for official portals behind Akamai bot protection.

`congreso.es` and `senado.es` sit behind Akamai. Since late November 2026 the
Congress edge rejects every request whose TLS handshake does not look like a
real browser: curl, httpx and requests all get the ~400-byte "Access Denied"
page, from the VPS *and* from residential connections, whatever headers they
send. Browser-identical headers stopped being enough; the TLS/HTTP2
fingerprint is what is checked.

`curl_cffi` drives libcurl with Chrome's TLS and HTTP/2 fingerprint, which the
edge accepts. Every request to these hosts must go through this module so that
the fingerprint, the cookie jar Akamai hands out, the per-host request spacing
and the block-page detection live in one place.

Request spacing is enforced here, per host and across threads: the Congress
portal throttles bursts and answers 403 afterwards, so callers that fan out
(e.g. the OCR worker pool) still hit each host at most once per
`min_interval` seconds.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from urllib.parse import urlsplit

from curl_cffi import requests as cffi_requests
from curl_cffi.requests.exceptions import RequestException

IMPERSONATE = "chrome"

# Minimum seconds between two requests to the same host (CLAUDE.md: never lower
# the Congress / Senate spacing).
HOST_MIN_INTERVAL: dict[str, float] = {
    "www.congreso.es": 1.5,
    "congreso.es": 1.5,
    "www.senado.es": 1.5,
    "senado.es": 1.5,
}
DEFAULT_MIN_INTERVAL = 0.0

RETRYABLE_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504})

_ACCESS_DENIED_MARKERS = (b"<title>access denied</title>", b"you don't have permission to access")


class HTTPStatusError(RuntimeError):
    """The server answered with a non-success status."""

    def __init__(self, status: int, url: str, detail: str = ""):
        self.status = status
        self.url = url
        super().__init__(f"HTTP {status} for {url}{detail}")


class BlockedError(HTTPStatusError):
    """The bot-protection front-end refused the request (its Access Denied page)."""

    def __init__(self, status: int, url: str):
        super().__init__(
            status,
            url,
            " (Akamai Access Denied page: the edge refused this client, not a markup change)",
        )


class TransportError(RuntimeError):
    """The request never produced an HTTP response (DNS, TLS, timeout, reset)."""


class ResponseTooLarge(ValueError):
    pass


@dataclass(frozen=True)
class Response:
    status: int
    url: str
    content: bytes
    headers: dict[str, str]

    def text(self, encodings: tuple[str, ...] = ("utf-8", "windows-1252", "iso-8859-1")) -> str:
        for encoding in encodings:
            try:
                return self.content.decode(encoding)
            except UnicodeDecodeError:
                continue
        return self.content.decode("utf-8", errors="replace")


def looks_like_block_page(body: bytes | str) -> bool:
    """True when `body` is Akamai's denial page rather than content.

    The page is ~400 bytes, so the length check keeps a real document that
    happens to quote one of these phrases from being misread as a block.
    """
    raw = body.encode("utf-8", errors="ignore") if isinstance(body, str) else body
    if len(raw) > 4096:
        return False
    lowered = raw.lower()
    return any(marker in lowered for marker in _ACCESS_DENIED_MARKERS)


class _HostThrottle:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._next_slot: dict[str, float] = {}

    def wait(self, host: str) -> None:
        interval = HOST_MIN_INTERVAL.get(host, DEFAULT_MIN_INTERVAL)
        if interval <= 0:
            return
        with self._lock:
            now = time.monotonic()
            slot = max(now, self._next_slot.get(host, 0.0))
            self._next_slot[host] = slot + interval
        if slot > now:
            time.sleep(slot - now)


_throttle = _HostThrottle()
_local = threading.local()


def _session() -> cffi_requests.Session:
    # curl handles are not thread-safe; one browser-like session per thread,
    # which also keeps the cookies Akamai sets on the first response.
    session = getattr(_local, "session", None)
    if session is None:
        session = cffi_requests.Session(impersonate=IMPERSONATE)
        _local.session = session
    return session


def reset_session() -> None:
    """Drop this thread's session (and its cookies); the next request opens a new one."""
    _local.session = None


def _request_once(
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None,
    data: str | bytes | None,
    timeout: float,
    max_bytes: int | None,
) -> Response:
    host = urlsplit(url).hostname or ""
    _throttle.wait(host)
    try:
        response = _session().request(
            method,
            url,
            headers=headers,
            data=data,
            timeout=timeout,
            allow_redirects=True,
            stream=max_bytes is not None,
        )
        try:
            if max_bytes is None:
                content = response.content
            else:
                payload = bytearray()
                for chunk in response.iter_content():
                    payload.extend(chunk)
                    if len(payload) > max_bytes:
                        raise ResponseTooLarge(f"Response exceeds {max_bytes} bytes: {url}")
                content = bytes(payload)
        finally:
            if max_bytes is not None:
                response.close()
    except RequestException as exc:
        raise TransportError(f"Request failed for {url}: {exc}") from exc
    return Response(
        status=response.status_code,
        url=str(response.url),
        content=content,
        headers={k.lower(): v for k, v in response.headers.items()},
    )


def request(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    data: str | bytes | None = None,
    timeout: float = 30,
    max_bytes: int | None = None,
    retry_delays: tuple[float, ...] = (5, 15),
    raise_for_status: bool = True,
    ok_statuses: frozenset[int] = frozenset(),
) -> Response:
    """Perform a browser-fingerprinted request with bounded retries.

    Retries transport errors and transient statuses (429/5xx). A 403 that
    carries the Akamai denial page is retried once with a fresh session (the
    edge sometimes refuses a stale cookie), then raised as `BlockedError`.
    Statuses in `ok_statuses` are returned to the caller instead of raised.
    """
    attempts = (*retry_delays, None)
    refreshed_session = False
    last_error: Exception | None = None
    for delay in attempts:
        try:
            response = _request_once(
                method, url, headers=headers, data=data, timeout=timeout, max_bytes=max_bytes
            )
        except TransportError as exc:
            last_error = exc
            if delay is None:
                raise
            time.sleep(delay)
            continue

        status = response.status
        if status < 400 or status in ok_statuses:
            if looks_like_block_page(response.content):
                raise BlockedError(status, url)
            return response
        if not raise_for_status:
            return response

        blocked = looks_like_block_page(response.content)
        if blocked and not refreshed_session and delay is not None:
            refreshed_session = True
            reset_session()
            time.sleep(delay)
            continue
        if blocked:
            raise BlockedError(status, url)
        if status in RETRYABLE_STATUS and delay is not None:
            retry_after = response.headers.get("retry-after", "")
            wait = max(delay, int(retry_after)) if retry_after.isdigit() else delay
            # Longer throttling windows are left to the next scheduled run.
            if wait > max(retry_delays, default=0) * 2:
                raise HTTPStatusError(status, url, f" (Retry-After: {retry_after})")
            time.sleep(wait)
            continue
        raise HTTPStatusError(status, url)
    raise TransportError(f"Request failed for {url}: {last_error}")


def get_bytes(url: str, **kwargs) -> bytes:
    return request(url, **kwargs).content


def get_text(url: str, **kwargs) -> str:
    return request(url, **kwargs).text()
