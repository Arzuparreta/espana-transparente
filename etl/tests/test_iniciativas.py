
from unittest.mock import Mock

from congreso import iniciativas


def test_initiatives_reads_the_official_response_as_utf8(monkeypatch):
    fetch = Mock(return_value="Proposición de ley".encode())
    monkeypatch.setattr(iniciativas, "fetch", fetch)

    assert iniciativas.curl_text(iniciativas.OPENDATA_PAGE) == "Proposición de ley"
    fetch.assert_called_once_with(iniciativas.OPENDATA_PAGE, timeout=45)
