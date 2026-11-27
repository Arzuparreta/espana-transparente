import io
import zipfile
from unittest.mock import Mock

import pytest

from congreso import asistencia
from congreso.asistencia import build_arg_parser


def test_asistencia_accepts_resume_flag():
    args = build_arg_parser().parse_args(["--resume", "--from-date", "20250101"])

    assert args.resume is True
    assert args.from_date == 20250101


def test_catalog_error_is_recorded_as_failed(monkeypatch):
    conn = Mock()
    monkeypatch.setattr(asistencia, "get_pg_conn", lambda: conn)
    monkeypatch.setattr(asistencia, "start_run", lambda *args, **kwargs: "run-id")
    finish = Mock()
    monkeypatch.setattr(asistencia, "finish_run", finish)
    monkeypatch.setattr(
        asistencia, "get_voting_dates", Mock(side_effect=RuntimeError("Congress returned HTTP 403"))
    )

    with pytest.raises(RuntimeError, match="HTTP 403"):
        asistencia.run(from_date=20250101)

    conn.rollback.assert_called_once()
    finish.assert_called_once_with(
        conn.cursor.return_value, run_id="run-id", status="failed",
        error_summary="Congress returned HTTP 403",
    )


def test_voting_page_for_another_date_cannot_be_ingested(monkeypatch):
    monkeypatch.setattr(
        asistencia, "curl_text", lambda url: '<a href="Sesion202/20260930/VOT_202.zip">ZIP</a>'
    )
    with pytest.raises(RuntimeError, match="20260930 instead of 20261002"):
        asistencia.get_session_zip_url(20261002)


def test_archive_without_nominal_vote_files_does_not_count_as_ingested(monkeypatch):
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("README.txt", "No votes")

    conn = Mock()
    conn.cursor.return_value.fetchone.return_value = ("leg-id",)
    monkeypatch.setattr(asistencia, "get_pg_conn", lambda: conn)
    monkeypatch.setattr(asistencia, "start_run", lambda *args, **kwargs: "run-id")
    monkeypatch.setattr(asistencia, "get_voting_dates", lambda: [20261002])
    monkeypatch.setattr(asistencia, "get_existing_sessions", lambda *args: set())
    monkeypatch.setattr(asistencia, "build_politician_index", lambda *args: {})
    monkeypatch.setattr(asistencia, "get_session_zip_url", lambda day: (203, "vote.zip"))
    monkeypatch.setattr(asistencia, "curl_bytes", lambda url: archive.getvalue())
    ingest = Mock()
    monkeypatch.setattr(asistencia, "ingest_session", ingest)
    monkeypatch.setattr(asistencia, "finish_run", Mock())

    asistencia.run(from_date=20250101)

    ingest.assert_not_called()
