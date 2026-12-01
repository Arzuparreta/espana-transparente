"""Retrying HTTP GET for ordinary official sources (no bot protection).

Official portals (FEGA, ISTAC, IGAE, INE...) time out or answer 5xx for a
few seconds at a time. A weekly pipeline that dies on one stalled read leaves
its dataset stale for a week, so transient failures are retried here, with
bounded backoff, instead of each pipeline growing its own loop.

Portals behind Akamai (congreso.es, senado.es) must use
`common.browser_http` instead.
"""

from __future__ import annotations

import time

import httpx

USER_AGENT = "Mozilla/5.0 (compatible; EspanaTransparente/1.0; +https://spaintransparencia.info)"
RETRYABLE_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504})
RETRY_DELAYS = (10, 30, 60)


class ResponseTooLarge(ValueError):
    pass


def get(
    url: str,
    *,
    timeout: float = 60,
    max_bytes: int | None = None,
    headers: dict[str, str] | None = None,
    params: dict | None = None,
    retry_delays: tuple[float, ...] = RETRY_DELAYS,
    sleep=time.sleep,
) -> httpx.Response:
    """GET `url`, retrying transport errors and transient statuses.

    Returns the response with its body fully read (bounded by `max_bytes`).
    Non-transient 4xx are raised immediately as `httpx.HTTPStatusError`.
    """
    merged = {"User-Agent": USER_AGENT, **(headers or {})}
    attempts = (*retry_delays, None)
    for delay in attempts:
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True, headers=merged) as client:
                with client.stream("GET", url, params=params) as response:
                    if response.status_code in RETRYABLE_STATUS and delay is not None:
                        raise _Retry(f"HTTP {response.status_code}")
                    response.raise_for_status()
                    body = bytearray()
                    for chunk in response.iter_bytes():
                        body.extend(chunk)
                        if max_bytes is not None and len(body) > max_bytes:
                            raise ResponseTooLarge(f"Response exceeds {max_bytes} bytes: {url}")
                    # The body is already decoded; drop the encoding headers so
                    # the returned response does not decompress it twice.
                    headers = [(k, v) for k, v in response.headers.multi_items()
                               if k.lower() not in ("content-encoding", "content-length")]
                    return httpx.Response(
                        response.status_code,
                        headers=headers,
                        content=bytes(body),
                        request=response.request,
                    )
        except (_Retry, httpx.TransportError) as exc:
            if delay is None:
                raise
            print(f"HTTP GET {url} failed ({exc!r}); retrying in {delay}s", flush=True)
            sleep(delay)
    raise AssertionError("unreachable")


class _Retry(Exception):
    pass
