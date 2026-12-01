"""ETL script: scrape active deputies from Spanish Congress Open Data."""

import argparse
from datetime import date
import csv
import io
import hashlib
import psycopg2.extras
from common.db import get_pg_conn
from congreso.directory import discover_active_csv_url, active_directory_index, normalize_name
from congreso.transport import fetch
from common.legislature import assert_current_legislature_dates

LEGISLATURE_MAP = {
    "I": 1, "II": 2, "III": 3, "IV": 4, "V": 5,
    "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10,
    "XI": 11, "XII": 12, "XIII": 13, "XIV": 14, "XV": 15,
}

PARTY_LOGOS = {
    "PP":         "https://upload.wikimedia.org/wikipedia/commons/3/3c/Logo_del_PP_%282022%29.svg",
    "PSOE":       "https://upload.wikimedia.org/wikipedia/commons/4/41/Logotipo_del_PSOE.svg",
    "VOX":        "https://upload.wikimedia.org/wikipedia/commons/a/aa/VOX_logo.svg",
    "SUMAR":      "https://upload.wikimedia.org/wikipedia/commons/5/51/Sumar_logo.svg",
    "ERC":        "https://upload.wikimedia.org/wikipedia/commons/b/bd/ERC_logo_2017.svg",
    "JUNTS":      "https://upload.wikimedia.org/wikipedia/commons/3/3d/Logo_coalici%C3%B3n_Junts_generales_2023.svg",
    "EH Bildu":   "https://upload.wikimedia.org/wikipedia/commons/d/d5/Logo_de_EH_Bildu_%282023%29.svg",
    "EAJ-PNV":    "https://upload.wikimedia.org/wikipedia/commons/3/31/Logo_PNV_2025.svg",
    "UPN":        "https://upload.wikimedia.org/wikipedia/commons/d/d0/Logo_UPN_2017.svg",
    "CCa":        "https://upload.wikimedia.org/wikipedia/commons/1/1c/Coalici%C3%B3n_Canaria.svg",
    "BNG":        "https://upload.wikimedia.org/wikipedia/commons/a/a9/BNG_logo.svg",
    "Podemos":    "https://upload.wikimedia.org/wikipedia/commons/4/4e/Logo_de_Podemos_%282022%29.svg",
    "Ciudadanos": "https://upload.wikimedia.org/wikipedia/commons/e/ee/Logo_de_Ciudadanos_%282023%29.svg",
    "PRC":        "https://upload.wikimedia.org/wikipedia/commons/1/18/Logotipo_del_PRC_%282025%29.svg",
}

PARTY_COLORS = {
    "PP": "#0055A7",
    "PSOE": "#E01021",
    "VOX": "#63BE21",
    "SUMAR": "#E01065",
    "ERC": "#FFB232",
    "JUNTS": "#20C0C2",
    "EH Bildu": "#00D4AA",
    "EAJ-PNV": "#008000",
    "UPN": "#2A52BE",
    "CCa": "#FFD700",
    "BNG": "#6CB6FF",
    "Podemos": "#7B2D8B",
    "Ciudadanos": "#F25A29",
    "PRC": "#DDE223",
}

CANONICAL_PARTY_NAMES = {
    "PP": "Partido Popular",
    "PSOE": "Partido Socialista Obrero Español",
    "VOX": "VOX",
    "SUMAR": "SUMAR",
    "ERC": "Esquerra Republicana de Catalunya",
    "JUNTS": "Junts per Catalunya",
    "EH Bildu": "EH Bildu",
    "EAJ-PNV": "Partido Nacionalista Vasco",
    "UPN": "Unión del Pueblo Navarro",
    "CCa": "Coalición Canaria",
    "BNG": "Bloque Nacionalista Galego",
    "Podemos": "Podemos",
    "Ciudadanos": "Ciudadanos",
    "PRC": "Partido Regionalista de Cantabria",
}

EXACT_PARTY_MAP = {
    "PP": "PP", "PSOE": "PSOE", "VOX": "VOX",
    "SUMAR": "SUMAR", "ERC": "ERC", "EH Bildu": "EH Bildu",
    "EAJ-PNV": "EAJ-PNV", "UPN": "UPN", "BNG": "BNG",
    "JxCAT-JUNTS": "JUNTS", "PSC-PSOE": "PSOE", "PsdeG-PSOE": "PSOE",
    "PSIB-PSOE": "PSOE", "PSE-EE (PSOE)": "PSOE", "PSN-PSOE": "PSOE",
}

CONGRESS_PARTY_OVERRIDES_BY_NAME = {
    # The Congress active CSV keeps these deputies under the 23-J electoral
    # coalition (SUMAR), while their official Congress profile marks them as
    # PODEMOS and they sit in the Grupo Mixto since 2023-12-05.
    "Belarra Urteaga, Ione": "Podemos",
    "Sánchez Serna, Javier": "Podemos",
    "Santana Perera, Noemí": "Podemos",
    "Velarde Gómez, Martina": "Podemos",
}


def congress_id_from_name(name: str) -> str:
    slug = name.strip().lower().replace(" ", "-").replace(",", "").replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u").replace("ñ", "n")
    short_hash = hashlib.md5(slug.encode()).hexdigest()[:8]
    return f"{slug[:50]}-{short_hash}"


def extract_acronym(formacion: str, grupo: str, full_name: str = "") -> str:
    override = CONGRESS_PARTY_OVERRIDES_BY_NAME.get(full_name)
    if override:
        return override

    # First, check formacion (electoral formation) which has clearer acronyms
    upper_f = formacion.upper() if formacion else ""
    upper_g = grupo.upper() if grupo else ""

    # Direct mapping of electoral formations
    for full, acr in EXACT_PARTY_MAP.items():
        if full.upper() in upper_f:
            return acr

    # Group-based heuristics
    combined = f"{upper_g} {upper_f}"
    for acr in sorted(PARTY_COLORS.keys(), key=len, reverse=True):
        if acr.upper() in combined:
            return acr

    # Fallback to group name first word
    words = upper_g.split() if upper_g else upper_f.split()
    return words[0][:15] if words else "Desconocido"


def canonical_party_name(formacion: str, grupo: str, full_name: str = "") -> str:
    acronym = extract_acronym(formacion, grupo, full_name)
    if acronym in CANONICAL_PARTY_NAMES:
        return CANONICAL_PARTY_NAMES[acronym]
    return formacion or grupo or acronym


def get_conn():
    return get_pg_conn()


def parse_date(d: str):
    if not d:
        return None
    parts = d.split("/")
    if len(parts) == 3:
        return f"{parts[2]}-{parts[1]}-{parts[0]}"
    return None


def run(dry_run: bool = False):
    csv_url = discover_active_csv_url()
    print(f"Fetching active deputies from: {csv_url}")
    body = fetch(csv_url).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(body, newline=""), delimiter=";")
    if "NOMBRE" not in (reader.fieldnames or []):
        raise RuntimeError(f"El CSV de diputados activos no contiene la columna NOMBRE: {csv_url}")
    diputados = [row for row in reader if (row.get("NOMBRE") or "").strip()]
    if not diputados:
        raise RuntimeError(f"El CSV de diputados activos no contiene diputados: {csv_url}")
    assert_current_legislature_dates(
        [date.fromisoformat(v) for d in diputados
         for v in (parse_date((d.get("FECHACONDICIONPLENA") or "").strip()),) if v],
        source=f"Congress active-deputies CSV {csv_url}",
    )
    directory = active_directory_index()

    print(f"Found {len(diputados)} deputies")

    if dry_run:
        missing = [d.get("NOMBRE", "").strip() for d in diputados
                   if d.get("NOMBRE", "").strip()
                   and not directory.get(normalize_name(d["NOMBRE"].strip()))]
        print(f"[DRY-RUN] {len(diputados)} deputies discovered, "
              f"{len(missing)} sin cod_parlamentario en searchDiputados")
        for name in missing[:5]:
            print(f"  - {name}")
        return

    conn = get_conn()
    try:
        cur = conn.cursor()

        print("Ensuring legislatures...")
        for roman, num in LEGISLATURE_MAP.items():
            cur.execute("""
                INSERT INTO legislatures (number, name, is_active)
                VALUES (%s, %s, %s)
                ON CONFLICT (number) DO UPDATE SET name = EXCLUDED.name, is_active = EXCLUDED.is_active
            """, (num, f"Legislatura {roman}", num == 15))

        cur.execute("SELECT id FROM legislatures WHERE number = 15")
        xv_leg_id = cur.fetchone()[0]

        parties_done = set()
        pol_count = 0
        mem_count = 0

        for d in diputados:
            full_name = d.get("NOMBRE", "").strip()
            cid = congress_id_from_name(full_name)
            constituency = d.get("CIRCUNSCRIPCION", "").strip()
            formacion = d.get("FORMACIONELECTORAL", "").strip()
            grupo = d.get("GRUPOPARLAMENTARIO", "").strip()
            biografia = d.get("BIOGRAFIA", "").strip()
            fecha_alta = d.get("FECHAALTA", "").strip()
            directory_entry = directory.get(normalize_name(full_name))
            if directory_entry:
                cod_parlamentario = directory_entry.cod_parlamentario
            else:
                # The active-deputies CSV and searchDiputados can briefly disagree
                # (e.g. a substitution registered in one but not yet in the other).
                # Keep whatever cod_parlamentario we already have rather than
                # failing the whole run for one mismatched deputy.
                cur.execute(
                    "SELECT cod_parlamentario FROM politicians WHERE congress_id = %s",
                    (cid,),
                )
                row = cur.fetchone()
                cod_parlamentario = row[0] if row else None
                print(f"WARNING: {full_name!r} no encontrado en searchDiputados; "
                      f"manteniendo cod_parlamentario={cod_parlamentario!r}")

            # Split name
            if "," in full_name:
                surnames, first = full_name.split(",", 1)
                first_name = first.strip()
                last_name = surnames.strip()
            else:
                parts = full_name.split()
                first_name = " ".join(parts[:-2]) if len(parts) >= 3 else (parts[0] if parts else "")
                last_name = " ".join(parts[-2:]) if len(parts) >= 2 else (parts[-1] if parts else "")

            # Politician upsert — photo_url is owned by the photos pipeline (etl.src.photos),
            # so this UPSERT never touches it (neither on insert nor on conflict).
            cur.execute("""
                INSERT INTO politicians (congress_id, first_name, last_name, full_name, cod_parlamentario, raw_data)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (congress_id) DO UPDATE SET
                    first_name = EXCLUDED.first_name,
                    last_name = EXCLUDED.last_name,
                    full_name = EXCLUDED.full_name,
                    cod_parlamentario = EXCLUDED.cod_parlamentario,
                    raw_data = EXCLUDED.raw_data,
                    updated_at = now()
            """, (cid, first_name, last_name, full_name,
                  cod_parlamentario or None,
                  psycopg2.extras.Json({"biografia": biografia, "formacion": formacion, "grupo": grupo})))
            pol_count += 1

            # Party
            party_name = canonical_party_name(formacion, grupo, full_name)
            group_name = grupo or party_name
            acronym = extract_acronym(formacion, grupo, full_name)
            if party_name and party_name not in parties_done:
                cur.execute("""
                    INSERT INTO parties (name, acronym, color, logo_url)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (name) DO UPDATE SET
                        acronym = EXCLUDED.acronym,
                        color = EXCLUDED.color,
                        logo_url = COALESCE(EXCLUDED.logo_url, parties.logo_url)
                """, (party_name, acronym, PARTY_COLORS.get(acronym, "#718096"), PARTY_LOGOS.get(acronym)))
                parties_done.add(party_name)

            # Get IDs
            cur.execute("SELECT id FROM politicians WHERE congress_id = %s", (cid,))
            pol_id = cur.fetchone()[0]

            party_id = None
            if party_name:
                cur.execute("SELECT id FROM parties WHERE name = %s", (party_name,))
                row = cur.fetchone()
                if row:
                    party_id = row[0]

            # Membership upsert — chamber='congress' (constraint: politician_id, legislature_id, chamber)
            cur.execute("""
                INSERT INTO politician_memberships
                    (politician_id, legislature_id, party_id, constituency,
                     is_active, group_parliamentary, start_date, chamber)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (politician_id, legislature_id, chamber) DO UPDATE SET
                    party_id = EXCLUDED.party_id,
                    constituency = EXCLUDED.constituency,
                    is_active = EXCLUDED.is_active,
                    group_parliamentary = EXCLUDED.group_parliamentary,
                    start_date = EXCLUDED.start_date
            """, (pol_id, xv_leg_id, party_id, constituency, True, group_name, parse_date(fecha_alta), "congress"))
            mem_count += 1

        conn.commit()
        cur.close()
        print(f"Done! Upserted {pol_count} politicians, {mem_count} memberships, {len(parties_done)} parties")
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="fetch and parse the CSV without writing to the database")
    args = parser.parse_args()
    run(dry_run=args.dry_run)
