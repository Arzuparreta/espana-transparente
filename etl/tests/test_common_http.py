import httpx
import pytest
from common import http


def _client_factory(responses):
    calls = []

    def handler(request):
        calls.append(request.url)
        item = responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    real_client = httpx.Client

    def factory(**kwargs):
        return real_client(transport=httpx.MockTransport(handler), **kwargs)

    return factory, calls


def test_retries_timeouts_and_5xx_then_returns_the_body(monkeypatch):
    factory, calls = _client_factory([
        httpx.ReadTimeout("stalled"),
        httpx.Response(503),
        httpx.Response(200, content=b"%PDF-1.7 data"),
    ])
    monkeypatch.setattr(http.httpx, "Client", factory)
    sleeps = []
    response = http.get("https://www.fega.gob.es/x.pdf", sleep=sleeps.append)
    assert response.content == b"%PDF-1.7 data"
    assert len(calls) == 3
    assert sleeps == [10, 30]


def test_does_not_retry_a_plain_404(monkeypatch):
    factory, calls = _client_factory([httpx.Response(404)])
    monkeypatch.setattr(http.httpx, "Client", factory)
    with pytest.raises(httpx.HTTPStatusError):
        http.get("https://example.org/missing", sleep=lambda s: None)
    assert len(calls) == 1


def test_gives_up_after_the_last_retry(monkeypatch):
    factory, calls = _client_factory([httpx.Response(503)] * 4)
    monkeypatch.setattr(http.httpx, "Client", factory)
    with pytest.raises(httpx.HTTPStatusError):
        http.get("https://example.org/down", sleep=lambda s: None)
    assert len(calls) == 4


def test_bounds_the_body(monkeypatch):
    factory, _ = _client_factory([httpx.Response(200, content=b"x" * 2048)])
    monkeypatch.setattr(http.httpx, "Client", factory)
    with pytest.raises(http.ResponseTooLarge):
        http.get("https://example.org/big", max_bytes=1024, sleep=lambda s: None)


def test_compressed_bodies_are_decoded_once(monkeypatch):
    import gzip

    factory, _ = _client_factory([httpx.Response(
        200, content=gzip.compress(b"<html>FEGA</html>"), headers={"Content-Encoding": "gzip"})])
    monkeypatch.setattr(http.httpx, "Client", factory)
    assert http.get("https://example.org/page", sleep=lambda s: None).text == "<html>FEGA</html>"
