import json
from unittest.mock import Mock

import httpx
import pytest

from congreso import directory, transport
from congreso.directory import discover_active_csv_url, fetch_active_directory, normalize_name


def test_discover_active_csv_url_parses_current_asset(monkeypatch):
    html = """
    <a class="btn" href="/webpublica/opendata/diputados/DiputadosActivos__20260514050004.csv">
      CSV
    </a>
    """
    monkeypatch.setattr("congreso.directory._curl", lambda url, data=None: html)
    assert (
        discover_active_csv_url()
        == "https://www.congreso.es/webpublica/opendata/diputados/DiputadosActivos__20260514050004.csv"
    )


def test_fetch_active_directory_returns_cod_parlamentario(monkeypatch):
    payload = {
        "data": [
            {
                "apellidosNombre": "Abades Martínez, Cristina",
                "nombreCircunscripcion": "Lugo",
                "nombre": "Cristina",
                "apellidos": "Abades Martínez",
                "formacion": "PP",
                "grupo": "Grupo Parlamentario Popular en el Congreso",
                "idLegislatura": 15,
                "codParlamentario": 160,
            }
        ]
    }
    monkeypatch.setattr("congreso.directory._curl", lambda url, data=None: json.dumps(payload))

    rows = fetch_active_directory()
    assert len(rows) == 1
    assert rows[0].full_name == "Abades Martínez, Cristina"
    assert rows[0].cod_parlamentario == "160"
    assert rows[0].legislature_number == 15


def test_normalize_name_strips_accents_and_collapses_spaces():
    assert normalize_name("  Álvarez   González, Alicia ") == "alvarez gonzalez, alicia"


def test_non_json_response_names_the_rate_limit(monkeypatch):
    """congreso.es serves HTML when throttling; the raw JSONDecodeError hid that.

    "Expecting value: line 1 column 1" gives no clue whether the endpoint moved
    or the IP was blocked — and only one of those is a code problem.
    """
    monkeypatch.setattr(
        directory, "_curl", lambda *a, **kw: "<html><body>Forbidden</body></html>"
    )
    with pytest.raises(RuntimeError, match="rate-limiting"):
        directory.fetch_active_directory()


def test_congress_http_retries_transport_errors_and_503(monkeypatch):
    from common import browser_http

    send = Mock(side_effect=[
        browser_http.TransportError("stalled"),
        browser_http.Response(503, directory.OPENDATA_PAGE, b"", {}),
        browser_http.Response(200, directory.OPENDATA_PAGE, b"official data", {}),
    ])
    sleep = Mock()
    monkeypatch.setattr(browser_http, "_request_once", send)
    monkeypatch.setattr(browser_http.time, "sleep", sleep)

    assert transport.fetch(directory.OPENDATA_PAGE) == b"official data"
    assert send.call_count == 3
    assert [call.args[0] for call in sleep.call_args_list] == [5, 10]


def test_congress_403_fails_before_parsing_block_page(monkeypatch):
    from common import browser_http

    send = Mock(return_value=browser_http.Response(
        403, directory.OPENDATA_PAGE, b"<html><title>Access Denied</title></html>", {}))
    monkeypatch.setattr(browser_http, "_request_once", send)
    monkeypatch.setattr(browser_http.time, "sleep", Mock())

    with pytest.raises(RuntimeError, match=r"Congress returned HTTP 403.*opendata/diputados"):
        discover_active_csv_url()
    # One retry with a fresh session, then the block is reported.
    assert send.call_count == 2
