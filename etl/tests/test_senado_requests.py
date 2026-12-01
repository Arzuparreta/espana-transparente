from unittest.mock import Mock

import pytest
from common import browser_http
from senado import transport
from src.senado import payload
from src.senado import votaciones as votes

URL = votes.BASE + '/legis15/votaciones/ses_24.xml'
DENIED = b'<html><title>Access Denied</title></html>'


def _response(status=200, content=b'<main/>', url=URL):
    return browser_http.Response(status=status, url=url, content=content, headers={})


@pytest.fixture
def sleeps(monkeypatch):
    # Both modules share the `time` module, so one patch covers them.
    sleep = Mock()
    monkeypatch.setattr(transport.time, 'sleep', sleep)
    return sleep


def _serve(monkeypatch, *responses):
    request = Mock(side_effect=list(responses))
    monkeypatch.setattr(browser_http, '_request_once', request)
    return request


def test_text_retries_a_transient_denial_on_the_same_url(monkeypatch, sleeps):
    request = _serve(monkeypatch, _response(403, DENIED), _response())
    assert transport.fetch_text(URL) == '<main/>'
    assert request.call_count == 2
    assert all(call.args[1] == URL for call in request.call_args_list)
    sleeps.assert_called_once_with(5)


def test_text_still_fails_after_three_denials(monkeypatch, sleeps):
    request = Mock(return_value=_response(403, DENIED))
    monkeypatch.setattr(browser_http, '_request_once', request)
    with pytest.raises(transport.SenateBlockedError, match='Access Denied'):
        transport.fetch_text(URL)
    assert request.call_count == 3
    assert [call.args[0] for call in sleeps.call_args_list] == [5, 10]


def test_text_denial_with_200_status_is_never_returned_as_content(monkeypatch, sleeps):
    _serve(monkeypatch, _response(200, DENIED), _response(200, DENIED), _response(200, DENIED))
    with pytest.raises(transport.SenateBlockedError):
        transport.fetch_text(URL)


def test_text_retries_transport_failures(monkeypatch, sleeps):
    request = _serve(monkeypatch, browser_http.TransportError('timed out'), _response())
    assert transport.fetch_text(URL) == '<main/>'
    assert request.call_count == 2


def test_text_reports_404_as_not_found(monkeypatch, sleeps):
    _serve(monkeypatch, _response(404, b'<html>Object not found!</html>'))
    with pytest.raises(transport.SenateNotFound):
        transport.fetch_text(URL)


def test_text_decodes_latin1_documents(monkeypatch, sleeps):
    _serve(monkeypatch, _response(200, '<main>Sí</main>'.encode('iso-8859-1')))
    assert transport.fetch_text(URL) == '<main>Sí</main>'


@pytest.mark.parametrize('transient', [403, 429, 503])
def test_probe_retries_transient_errors_before_classifying_the_source(monkeypatch, sleeps, transient):
    request = _serve(monkeypatch, _response(transient, b''), _response(200))
    assert transport.fetch_status(URL) == 200
    assert request.call_count == 2
    sleeps.assert_called_once_with(5)


def test_probe_reports_transport_failure_as_status_zero(monkeypatch, sleeps):
    monkeypatch.setattr(browser_http, '_request_once', Mock(side_effect=browser_http.TransportError('reset')))
    assert transport.fetch_status(URL) == 0


@pytest.mark.parametrize('status,attempts', [(403, 3), (404, 1), (200, 1)])
def test_probe_never_reclassifies_a_persistent_block_as_missing(monkeypatch, sleeps, status, attempts):
    request = Mock(return_value=_response(status, DENIED if status == 403 else b'x' * 5000))
    monkeypatch.setattr(browser_http, '_request_once', request)
    assert transport.fetch_status(URL) == status
    assert request.call_count == attempts


def test_export_keeps_previous_files_when_one_request_is_temporarily_blocked(tmp_path, monkeypatch, sleeps):
    urls = [votes.BASE + f'/legis15/votaciones/ses_{n}.xml' for n in (24, 25)]
    monkeypatch.setattr(votes, 'discover_session_vote_urls', lambda: urls)
    requested = []

    def request(method, url, **kwargs):
        requested.append(url)
        if url == urls[1] and requested.count(url) == 1:
            return _response(403, DENIED, url)
        number = votes._session_number(url)
        xml = (f'<main><sesion><num_sesion>{number}</num_sesion>'
               '<fecha_sesion>20/10/2026</fecha_sesion></sesion></main>')
        return _response(200, xml.encode(), url)

    monkeypatch.setattr(browser_http, '_request_once', request)
    payload.export_payload(tmp_path)
    assert requested == [urls[0], urls[1], urls[1]]
    assert list(payload.load_payload(tmp_path)) == urls
