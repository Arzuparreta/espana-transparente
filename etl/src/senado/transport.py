"""HTTP requests for the Senate scrapers.

senado.es sits behind Akamai, which refuses non-browser TLS fingerprints and
briefly answers 403 to bursts. All Senate requests go through
`common.browser_http`, which sends Chrome's fingerprint and enforces the 1.5 s
per-host spacing (CLAUDE.md: never lower it).
"""

from __future__ import annotations

import time

from common import browser_http

REQUEST_DELAY = 1.5  # enforced per host by common.browser_http
ATTEMPTS = 3
BACKOFF_SECONDS = 5
TEXT_ENCODINGS = ("utf-8", "iso-8859-1")


class SenateBlockedError(RuntimeError):
    pass


class SenateNotFound(RuntimeError):
    def __init__(self, url: str):
        self.url = url
        super().__init__(f"senado.es answered HTTP 404 for {url}")


def _blocked_message(url: str) -> str:
    return (
        f"senado.es refused {url} with its Access Denied page — this client is "
        "rate-limited or blocked, not a markup change"
    )


def fetch_text(url: str, *, timeout: float = 45) -> str:
    """GET `url` and decode it. Raises SenateNotFound on 404.

    Retries the Access Denied page, transport failures and 5xx on the same URL;
    a denial that persists across attempts is raised, never parsed as content.
    """
    last_error: Exception | None = None
    for attempt in range(1, ATTEMPTS + 1):
        try:
            response = browser_http.request(
                url, timeout=timeout, retry_delays=(), ok_statuses=frozenset({404})
            )
            if response.status == 404:
                raise SenateNotFound(url)
            return response.text(TEXT_ENCODINGS)
        except browser_http.BlockedError as exc:
            last_error = SenateBlockedError(_blocked_message(url))
            last_error.__cause__ = exc
            browser_http.reset_session()
        except (browser_http.TransportError, browser_http.HTTPStatusError) as exc:
            last_error = exc
        if attempt < ATTEMPTS:
            print(f"Senate request {attempt}/{ATTEMPTS} failed at {url}: {last_error}; retrying this URL", flush=True)
            time.sleep(BACKOFF_SECONDS * attempt)
    assert last_error is not None
    raise last_error


def fetch_status(url: str, *, timeout: float = 45) -> int:
    """Return the HTTP status of a GET, retrying statuses that are not answers.

    Only 2xx/3xx/404 are answers about the resource. 403 (Akamai), 429, 5xx and
    transport failures (reported as 0) mean the source could not be seen; they
    are retried and, if persistent, returned so the caller can refuse to infer
    "no such session" from them. GET, not HEAD: Akamai answers HEAD with 403
    even when GET is served.
    """
    status = 0
    for attempt in range(1, ATTEMPTS + 1):
        try:
            status = browser_http.request(
                url, timeout=timeout, retry_delays=(), raise_for_status=False
            ).status
        except browser_http.BlockedError as exc:
            status = exc.status
        except browser_http.TransportError:
            status = 0
        if status not in (0, 403, 429) and status < 500:
            return status
        if attempt < ATTEMPTS:
            print(f"Senate probe {attempt}/{ATTEMPTS} at {url}: HTTP {status}; retrying this URL", flush=True)
            time.sleep(BACKOFF_SECONDS * attempt)
    return status
