"""IGAE state expenditure budget: current-budget execution, monthly cumulative cuts.

2025 is a fixed, verified manifest. Later exercises are discovered from the
IGAE pages (the current exercise lives on imejecucionpresupuesto.aspx, closed
ones on imejecucionpresupuesto<YEAR>.aspx); each discovered year must run
from January without gaps.
"""
import argparse
import calendar
import hashlib
import json
import math
import re
import time
import unicodedata
from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO

import httpx
import openpyxl

SCOPE = "ES_STATE_BUDGET"
PERIOD = "2025-12"
SOURCE_URL = "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/MENSUAL%20DICIEMBRE%202025.xlsx"
PAGE_URL = "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Paginas/imejecucionpresupuesto2025.aspx"
SOURCES = {
    "2025-01": "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/MENSUAL%20ENERO%202025%20(EXCEL).xlsx",
    "2025-02": "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/MENSUAL%20FEBRERO%202025%20(EXCEL).xlsx",
    "2025-03": "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/MENSUAL%20MARZO%202025%20(EXCEL).xlsx",
    "2025-04": "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/MENSUAL%20ABRIL%202025%20(EXCEL).xlsx",
    "2025-05": "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/MENSUAL%20MAYO%202025%20(EXCEL).xlsx",
    "2025-06": "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/MENSUAL%20JUNIO%202025%20(EXCEL).xlsx",
    "2025-07": "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/MENSUAL%20JULIO%202025%20(EXCEL).xlsx",
    "2025-08": "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/MENSUAL%20AGOSTO%202025%20(EXCEL).xlsx",
    "2025-09": "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/MENSUAL%20SEPTIEMBRE%202025%20(EXCEL).xlsx",
    "2025-10": "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/MENSUAL%20OCTUBRE%202025%20(EXCEL).xlsx",
    "2025-11": "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/MENSUAL%20NOVIEMBRE%202025.xlsx",
    "2025-12": "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/MENSUAL%20DICIEMBRE%202025.xlsx"
}
IGAE_BASE = "https://www.igae.pap.hacienda.gob.es"
PAGES_DIR = IGAE_BASE + "/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Paginas/"
FIRST_DISCOVERED_YEAR = 2026
WORKBOOK_LINK = re.compile(
    r'href="(/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Documents/'
    r'MENSUAL%20([A-Z]+)%20(20\d{2})(?:%20%28EXCEL%29)?\.xlsx)"'
)
FIELDS = ["credit", "committed", "obligations", "payments"]
CODES = [str(i) for i in range(1, 10)] + ["NF", "FIN", "TOTAL"]
MAPPING = "igae-current-chapters-v1"
MONTHS = ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"]


def norm(value):
    return re.sub(r"[^A-Z0-9]", "", unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode().upper())


def amount(value):
    if value == "-": return None  # preserve source notation, never manufacture zero
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError("Invalid IGAE amount or uncached formula")
    return Decimal(str(value))


def code(label):
    label = norm(label)
    if label in ("TOTALES", "TOTAL"): return "TOTAL"
    if label == "TOTALOPERACIONESNOFINANCIERAS": return "NF"
    if label == "TOTALOPERACIONESFINANCIERAS": return "FIN"
    match = re.match(r"^([1-9])[^0-9]", label)
    return match[1] if match else None


def validate(rows):
    if set(rows) != set(CODES): raise ValueError("Missing IGAE chapters or totals")
    for group, parts in [("NF", list("1234567")), ("FIN", list("89")), ("TOTAL", ["NF", "FIN"])]:
        for i in range(4):
            target = rows[group][i]
            if target is None: raise ValueError("Missing published execution total")
            known = sum((rows[c][i] for c in parts if rows[c][i] is not None), Decimal(0))
            if abs(known-target) > Decimal("1"):
                raise ValueError(f"IGAE reconciliation failed {group}/{FIELDS[i]}")


def page_url_for(year, current_year):
    return PAGES_DIR + ("imejecucionpresupuesto.aspx" if year == current_year else f"imejecucionpresupuesto{year}.aspx")


def parse_page_links(html, year):
    """Main monthly workbooks of `year` on an IGAE page (annexes excluded)."""
    found = {}
    for path, month_name, link_year in WORKBOOK_LINK.findall(html):
        if int(link_year) != year or month_name not in MONTHS:
            continue
        period = f"{year}-{MONTHS.index(month_name) + 1:02d}"
        url = IGAE_BASE + path
        if found.get(period, url) != url:
            raise ValueError(f"Two IGAE workbooks published for {period}")
        found[period] = url
    months = sorted(int(p[5:]) for p in found)
    if months and months != list(range(1, months[-1] + 1)):
        raise ValueError(f"IGAE {year} monthly reports have gaps: {months}")
    return found


def discover_sources(client, today=None, sleep=time.sleep):
    """Fixed 2025 manifest plus every later exercise published by IGAE."""
    current_year = (today or datetime.now(timezone.utc).date()).year
    sources = {period: (url, PAGE_URL) for period, url in SOURCES.items()}
    for year in range(FIRST_DISCOVERED_YEAR, current_year + 1):
        # At the turn of the year the closed exercise may still be on the
        # current page before its own page exists; look at both.
        candidates = [page_url_for(year, current_year)]
        if year == current_year - 1:
            candidates.append(page_url_for(current_year, current_year))
        found = {}
        for page in candidates:
            sleep(FETCH_DELAY_SECONDS)
            response = client.get(page)
            if response.status_code == 404:
                continue
            response.raise_for_status()
            for period, url in parse_page_links(response.text, year).items():
                found.setdefault(period, (url, page))
        months = sorted(int(p[5:]) for p in found)
        if months != list(range(1, len(months) + 1)):
            raise ValueError(f"IGAE {year} monthly reports have gaps: {months}")
        if year < current_year and not found:
            raise ValueError(f"No IGAE monthly reports found for the closed exercise {year}")
        sources.update(found)
    return dict(sorted(sources.items()))


def parse_workbook(payload, period=PERIOD, source_url=SOURCE_URL, checked_at=None, page_url=PAGE_URL):
    if not re.fullmatch(r"20[0-9]{2}-(0[1-9]|1[0-2])", period) or len(payload) > 20_000_000:
        raise ValueError("Invalid IGAE period or workbook size")
    year, month = map(int, period.split("-"))
    cut = f"HASTAEL{calendar.monthrange(year,month)[1]}DE{MONTHS[month-1]}"
    workbook = openpyxl.load_workbook(BytesIO(payload), data_only=True, read_only=True)
    try:
        result = {}
        for name, title, headers, width in [
            ("GTOS 004", "ESTADODEEJECUCIONCAPITULOS", ["CREDITOSDEFINITIVOS1", "GASTOSCOMPROMETIDOS2", "OBLIGACIONESRECONOCIDASNETAS3", "PAGOSREALIZADOS4"], 4),
            ("GTOS 013", "PAGOSAPLICADOSAPRESUPUESTOSCAPITULOS", ["PRESUPUESTOCORRIENTE1", "PRESUPUESTOSCERRADOS2", "TOTAL3"], 3),
        ]:
            sheet = workbook[name]
            if sheet.max_row > 100 or sheet.max_column > 30: raise ValueError("Unexpected IGAE layout")
            values = list(sheet.values)
            if "MILESDEEUROS" not in [norm(v) for v in values[0]] or title not in norm(values[1][0]) or cut not in norm(values[1][0]) or str(values[1][1]) != str(year):
                raise ValueError("IGAE title, cut, year or unit changed")
            if [norm(v) for v in values[2][1:width+1]] != headers:
                raise ValueError("IGAE execution columns changed")
            rows = {}
            for row in values[3:]:
                c = code(row[0])
                if c:
                    if c in rows: raise ValueError("Duplicate IGAE chapter")
                    rows[c] = [amount(v) for v in row[1:width+1]]
            result[name] = rows
        rows = result["GTOS 004"]
        validate(rows)
        payments = result["GTOS 013"]
        if set(payments) != set(CODES): raise ValueError("Missing payment reconciliation rows")
        for c in CODES:
            if rows[c][3] != payments[c][0]: raise ValueError("Current-budget payment mismatch")
            if payments[c][2] is not None and abs(sum((v for v in payments[c][:2] if v is not None), Decimal(0))-payments[c][2]) > Decimal("1"):
                raise ValueError("Closed/current payment reconciliation failed")
        metadata = dict(source="IGAE", source_url=source_url, page_url=page_url, sheet="GTOS 004", unit="MILES_EUR",
            payment_basis="current_budget", mapping_version=MAPPING, retrieved_at=checked_at or datetime.now(timezone.utc).isoformat(),
            workbook_sha256=hashlib.sha256(payload).hexdigest(), period=period)
        return [(SCOPE, period, c, *rows[c], "MILES_EUR", json.dumps(metadata)) for c in CODES]
    finally:
        workbook.close()


def replace_snapshot(cur, records, periods=None):
    period = records[0][1] if records else None
    if period not in (periods or SOURCES) or len(records) != 12 or {r[2] for r in records} != set(CODES) or any(r[0] != SCOPE or r[1] != period for r in records):
        raise ValueError("Refusing incomplete or out-of-scope execution replacement")
    cur.execute("DELETE FROM budget_execution WHERE scope=%s AND period=%s", (SCOPE, period))
    cur.executemany("""INSERT INTO budget_execution
        (scope,period,chapter,credit,committed,obligations,payments,unit,raw_data)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""", records)


FETCH_ATTEMPTS = 3
FETCH_DELAY_SECONDS = 2
FETCH_HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*;q=0.8"}


def fetch_workbook(client, url, sleep=time.sleep):
    # The IGAE front-end intermittently resets bursts or answers an HTML page
    # with status 200; that surfaced as "File is not a zip file" mid-series.
    for attempt in range(FETCH_ATTEMPTS):
        if attempt: sleep(15 * attempt)
        try:
            response = client.get(url)
            response.raise_for_status()
        except httpx.HTTPError:
            if attempt == FETCH_ATTEMPTS - 1: raise
            continue
        if response.content[:4] == b"PK\x03\x04": return response.content
    raise RuntimeError(f"IGAE did not serve a workbook for {url} after {FETCH_ATTEMPTS} attempts")


def fetch_records(sleep=time.sleep, sources=None):
    # Validate the entire manifest before any database mutation. Each report is
    # an independent cumulative snapshot, never a flow to add to other months.
    records = []
    with httpx.Client(timeout=45, follow_redirects=True, headers=FETCH_HEADERS) as client:
        if sources is None:
            sources = discover_sources(client, sleep=sleep)
        for index, (period, (url, page)) in enumerate(sources.items()):
            if index: sleep(FETCH_DELAY_SECONDS)
            records.extend(parse_workbook(fetch_workbook(client, url, sleep), period, url, page_url=page))
    return records


def replace_series(cur, records, periods=None):
    periods = list(periods or SOURCES)
    grouped = {period: [r for r in records if r[1] == period] for period in periods}
    if len(records) != len(periods) * 12 or any(len(rows) != 12 or {r[2] for r in rows} != set(CODES)
        or any(r[0] != SCOPE for r in rows) for rows in grouped.values()):
        raise ValueError("Refusing incomplete execution series")
    for rows in grouped.values():
        replace_snapshot(cur, rows, periods)


def run(dry_run=False):
    if dry_run:
        print(f"Validated {len(fetch_records())} IGAE execution rows; no database writes")
        return
    from common.db import get_pg_conn
    from common.etl_runs import start_run, finish_run
    conn, run_id = get_pg_conn(), None
    try:
        with conn.cursor() as cur: run_id = start_run(cur, pipeline="presupuestos.ejecucion")
        conn.commit()
        records = fetch_records()
        with conn.cursor() as cur:
            replace_series(cur, records, sorted({r[1] for r in records}))
            finish_run(cur, run_id=run_id, status="succeeded", rows_read=len(records), rows_inserted=len(records))
        conn.commit()
    except Exception as exc:
        conn.rollback()
        if run_id:
            with conn.cursor() as cur: finish_run(cur, run_id=run_id, status="failed", error_summary=str(exc)[:500])
            conn.commit()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    run(parser.parse_args().dry_run)
