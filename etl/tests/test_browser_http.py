import threading
from unittest.mock import Mock

import pytest
from common import browser_http

URL = "https://www.congreso.es/es/opendata/diputados"
DENIED = b"<HTML><HEAD>\n<TITLE>Access Denied</TITLE>\n</HEAD><BODY>You don't have permission to access</BODY></HTML>"


def _response(status=200, content=b"official data", headers=None):
    return browser_http.Response(status=status, url=URL, content=content, headers=headers or {})


@pytest.fixture
def sleeps(monkeypatch):
    sleep = Mock()
    monkeypatch.setattr(browser_http.time, "sleep", sleep)
    return sleep


def test_retries_transport_errors_and_5xx(monkeypatch, sleeps):
    request = Mock(side_effect=[browser_http.TransportError("stalled"), _response(503, b""), _response()])
    monkeypatch.setattr(browser_http, "_request_once", request)
    assert browser_http.request(URL, retry_delays=(5, 10)).content == b"official data"
    assert request.call_count == 3
    assert [call.args[0] for call in sleeps.call_args_list] == [5, 10]


def test_denial_page_retries_once_with_a_fresh_session_then_raises(monkeypatch, sleeps):
    request = Mock(return_value=_response(403, DENIED))
    reset = Mock()
    monkeypatch.setattr(browser_http, "_request_once", request)
    monkeypatch.setattr(browser_http, "reset_session", reset)
    with pytest.raises(browser_http.BlockedError, match="Access Denied"):
        browser_http.request(URL, retry_delays=(5, 10))
    assert request.call_count == 2
    reset.assert_called_once()


def test_denial_page_served_with_200_is_not_content(monkeypatch, sleeps):
    monkeypatch.setattr(browser_http, "_request_once", Mock(return_value=_response(200, DENIED)))
    with pytest.raises(browser_http.BlockedError):
        browser_http.request(URL)


def test_plain_404_is_raised_without_retrying(monkeypatch, sleeps):
    request = Mock(return_value=_response(404, b"<html>" + b"x" * 5000))
    monkeypatch.setattr(browser_http, "_request_once", request)
    with pytest.raises(browser_http.HTTPStatusError) as excinfo:
        browser_http.request(URL)
    assert excinfo.value.status == 404
    request.assert_called_once()


def test_ok_statuses_are_returned(monkeypatch, sleeps):
    monkeypatch.setattr(browser_http, "_request_once", Mock(return_value=_response(404, b"gone" * 2000)))
    assert browser_http.request(URL, ok_statuses=frozenset({404})).status == 404


def test_long_retry_after_is_left_to_the_next_run(monkeypatch, sleeps):
    monkeypatch.setattr(
        browser_http, "_request_once", Mock(return_value=_response(429, b"", {"retry-after": "3600"}))
    )
    with pytest.raises(browser_http.HTTPStatusError, match="Retry-After: 3600"):
        browser_http.request(URL, retry_delays=(5, 10))


def test_real_documents_quoting_the_denial_text_are_not_blocks():
    assert browser_http.looks_like_block_page(DENIED)
    assert not browser_http.looks_like_block_page(b"<html>" + b"x" * 5000 + b"<title>Access Denied</title>")


def test_host_spacing_is_shared_across_threads(monkeypatch):
    clock = [0.0]
    slept = []
    monkeypatch.setattr(browser_http.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(browser_http.time, "sleep", lambda seconds: slept.append(round(seconds, 2)))
    throttle = browser_http._HostThrottle()
    threads = [threading.Thread(target=throttle.wait, args=("www.congreso.es",)) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(slept) == [1.5, 3.0]
    throttle.wait("example.org")
    assert len(slept) == 2
