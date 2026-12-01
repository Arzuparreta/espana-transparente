from datetime import datetime, timezone, timedelta
import json

import pytest
from src.senado import payload, votaciones
from senado.transport import SenateBlockedError, SenateNotFound


XML = """<main><sesion><num_sesion>{number}</num_sesion>
<fecha_sesion>20/10/2026</fecha_sesion><votacion><num_vot>1</num_vot>
<tit_vot>Votación</tit_vot><resultado><VotoSenador>
<nombre>Senadora</nombre><voto>SÍ</voto>
</VotoSenador></resultado></votacion></sesion></main>"""


@pytest.fixture
def exported(tmp_path, monkeypatch):
    # Session 1 has no published vote export; preserve discovered sessions.
    monkeypatch.setattr(votaciones, "discover_session_vote_urls", lambda: [
        votaciones.BASE + "/legis15/votaciones/ses_2.xml",
        votaciones.BASE + "/legis15/votaciones/ses_3.xml"])
    fetched = []
    def fetch(url):
        fetched.append(url)
        return XML.format(number=votaciones._session_number(url))
    monkeypatch.setattr(payload, "fetch_text", fetch)
    payload.export_payload(tmp_path)
    assert len(fetched) == 2
    return tmp_path


def test_payload_round_trip_uses_no_http_or_database(exported, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("offline payload ingestion attempted HTTP or database access")
    monkeypatch.setattr(payload, "fetch_text", forbidden)
    monkeypatch.setattr(votaciones, "fetch_text", forbidden)
    monkeypatch.setattr(votaciones, "fetch_status", forbidden)
    monkeypatch.setattr(votaciones, "get_pg_conn", forbidden)
    loaded = payload.load_payload(exported)
    assert [rows[0].session_number for rows in loaded.values()] == [2, 3]
    assert sum(len(rows[0].votes) for rows in loaded.values()) == 2
    votaciones.run(from_directory=str(exported), dry_run=True)


def test_payload_rejects_modified_xml(exported):
    (exported / "ses_2.xml").write_text(XML.format(number=99))
    with pytest.raises(ValueError, match="checksum"):
        payload.load_payload(exported)


@pytest.mark.parametrize("change", ["stale", "gap", "foreign_source", "empty"])
def test_payload_rejects_incomplete_or_stale_manifest(exported, change):
    manifest_path = exported / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if change == "stale":
        manifest["fetched_at"] = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
    elif change == "gap":
        manifest["sessions"].pop(0)
    elif change == "foreign_source":
        manifest["sessions"][0]["url"] = "https://example.test/ses_1.xml"
    else:
        manifest["sessions"] = []
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        payload.load_payload(exported)


def test_export_does_not_publish_manifest_after_a_block(tmp_path, monkeypatch):
    monkeypatch.setattr(votaciones, "discover_session_vote_urls", lambda: [
        votaciones.BASE + "/legis15/votaciones/ses_1.xml"])
    def blocked(url):
        raise SenateBlockedError("senado.es refused it with its Access Denied page")
    monkeypatch.setattr(payload, "fetch_text", blocked)
    with pytest.raises(SenateBlockedError):
        payload.export_payload(tmp_path)
    assert not (tmp_path / "manifest.json").exists()


def test_failed_reexport_cannot_reuse_an_earlier_manifest(exported, monkeypatch):
    monkeypatch.setattr(votaciones, "discover_session_vote_urls",
                        lambda: (_ for _ in ()).throw(RuntimeError('HTTP 403')))
    with pytest.raises(RuntimeError, match='HTTP 403'):
        payload.export_payload(exported)
    assert not (exported / 'manifest.json').exists()


def test_official_xml_can_have_whitespace_before_declaration():
    xml = "\ufeff\n<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n" + XML.format(number=61)
    parsed = votaciones.parse_senate_session_vote_xml(
        xml, votaciones.BASE + "/legis15/votaciones/ses_61.xml")
    assert parsed[0].session_number == 61
    assert len(parsed[0].votes) == 1


@pytest.mark.parametrize("status", [403, 404])
def test_export_distinguishes_retired_links_from_blocks(tmp_path, monkeypatch, status):
    urls = [votaciones.BASE + f"/legis15/votaciones/ses_{n}.xml" for n in (1, 2)]
    monkeypatch.setattr(votaciones, "discover_session_vote_urls", lambda: urls)
    def fetch(url):
        if url == urls[0]:
            raise SenateNotFound(url) if status == 404 else SenateBlockedError("Access Denied")
        return XML.format(number=2)
    monkeypatch.setattr(payload, "fetch_text", fetch)
    if status == 403:
        with pytest.raises(SenateBlockedError):
            payload.export_payload(tmp_path)
        assert not (tmp_path / "manifest.json").exists()
    else:
        payload.export_payload(tmp_path)
        manifest = json.loads((tmp_path / "manifest.json").read_text())
        assert manifest["not_found_urls"] == [urls[0]]
        assert list(payload.load_payload(tmp_path)) == [urls[1]]


def test_export_refuses_a_served_document_that_does_not_parse(tmp_path, monkeypatch):
    url = votaciones.BASE + "/legis15/votaciones/ses_2.xml"
    monkeypatch.setattr(votaciones, "discover_session_vote_urls", lambda: [url])
    monkeypatch.setattr(payload, "fetch_text", lambda url: "<html>Not XML")
    with pytest.raises(RuntimeError, match="Senate export failed"):
        payload.export_payload(tmp_path)
    assert not (tmp_path / "manifest.json").exists()


def test_official_session_without_votes_is_valid(tmp_path, monkeypatch):
    url = votaciones.BASE + "/legis15/votaciones/ses_10.xml"
    xml = "<main><sesion><num_sesion>10</num_sesion><fecha_sesion>25/01/2024</fecha_sesion><diario_sesiones>13</diario_sesiones></sesion></main>"
    monkeypatch.setattr(votaciones, "discover_session_vote_urls", lambda: [url])
    monkeypatch.setattr(payload, "fetch_text", lambda url: xml)
    payload.export_payload(tmp_path)
    assert payload.load_payload(tmp_path) == {url: []}


def test_payload_refuses_to_drop_named_rows_after_a_source_structure_change():
    xml = XML.format(number=2).replace("resultado>", "resultado_nuevo>")
    with pytest.raises(ValueError, match="nominal rows"):
        payload._parse_session_xml(xml, votaciones.BASE + "/legis15/votaciones/ses_2.xml", 2)


def test_payload_counts_plural_non_voters_in_the_official_denominator():
    xml = XML.format(number=2).replace("<voto>SÍ</voto>", "<voto>NO VOTAN</voto>")
    result = payload._parse_session_xml(xml, votaciones.BASE + "/legis15/votaciones/ses_2.xml", 2)
    assert result[0].votes[0].vote == "No vota"
