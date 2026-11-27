"""HTTP requests for the Congress open-data scrapers."""

import time

import httpx

USER_AGENT = "Mozilla/5.0 (compatible; EspanaTransparente/1.0)"
RETRYABLE_STATUS = {408, 429, 500, 502, 503, 504}
RETRY_DELAYS = (5, 10)


class CongressHTTPError(RuntimeError):
    def __init__(self, status: int, url: str, detail: str = ""):
        self.status = status
        super().__init__(f"Congress returned HTTP {status} for {url}{detail}")


def fetch(
    url: str, *, data: str | None = None, method: str = "GET",
    timeout: float = 30, max_bytes: int | None = None,
) -> bytes:
    headers = {"User-Agent": USER_AGENT}
    if data is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
        method = "POST"

    for delay in (*RETRY_DELAYS, None):
        try:
            if max_bytes is not None:
                with httpx.stream(method, url, headers=headers, follow_redirects=True, timeout=timeout) as response:
                    response.raise_for_status()
                    payload = bytearray()
                    for chunk in response.iter_bytes():
                        if len(payload) + len(chunk) > max_bytes:
                            raise ValueError(f"Congress response exceeds {max_bytes} bytes: {url}")
                        payload.extend(chunk)
                    return bytes(payload)
            response = httpx.request(
                method,
                url,
                headers=headers,
                content=data,
                follow_redirects=True,
                timeout=timeout,
            )
            response.raise_for_status()
            return response.content
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if delay is None or status not in RETRYABLE_STATUS:
                raise CongressHTTPError(status, str(exc.request.url)) from exc
            # Let the next scheduled run handle longer throttling windows.
            retry_after = exc.response.headers.get("Retry-After", str(delay))
            if not retry_after.isdigit() or int(retry_after) > RETRY_DELAYS[-1]:
                raise CongressHTTPError(
                    status, str(exc.request.url), f" (Retry-After: {retry_after})"
                ) from exc
            delay = max(delay, int(retry_after))
        except httpx.TransportError as exc:
            if delay is None:
                raise RuntimeError(f"Congress request failed for {url}: {exc}") from exc
        time.sleep(delay)
