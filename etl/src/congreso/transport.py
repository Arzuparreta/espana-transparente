"""HTTP requests for the Congress open-data scrapers.

Everything goes through `common.browser_http`: congreso.es refuses clients
without a browser TLS fingerprint, and that module also enforces the 1.5 s
per-host spacing across threads.
"""

from common import browser_http

# Kept for callers that label their own requests; the browser session sends a
# Chrome User-Agent coherent with its TLS fingerprint.
USER_AGENT = "Mozilla/5.0"
RETRY_DELAYS = (5, 10)


class CongressHTTPError(RuntimeError):
    def __init__(self, status: int, url: str, detail: str = ""):
        self.status = status
        super().__init__(f"Congress returned HTTP {status} for {url}{detail}")


def fetch(
    url: str, *, data: str | None = None, method: str = "GET",
    timeout: float = 30, max_bytes: int | None = None,
) -> bytes:
    headers = None
    if data is not None:
        headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
        method = "POST"
    try:
        return browser_http.request(
            url,
            method=method,
            headers=headers,
            data=data,
            timeout=timeout,
            max_bytes=max_bytes,
            retry_delays=RETRY_DELAYS,
        ).content
    except browser_http.BlockedError as exc:
        raise CongressHTTPError(exc.status, url, " (Akamai Access Denied page)") from exc
    except browser_http.HTTPStatusError as exc:
        detail = str(exc).split(url, 1)[-1]
        raise CongressHTTPError(exc.status, url, detail) from exc
    except browser_http.TransportError as exc:
        raise RuntimeError(f"Congress request failed for {url}: {exc}") from exc
