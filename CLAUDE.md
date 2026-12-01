# CLAUDE.md

This file provides guidance to coding agents working in this repository.

## Project

**España Transparente** (legacy repository name: *Acción Humana*) — public data portal on Spanish politics: deputies, votes, contracts, subsidies, revolving doors, declarations and responsibility chains. Monorepo with three tracks: a Next.js frontend (`web/`), Python ETL pipelines (`etl/`), and Supabase SQL migrations (`supabase/migrations/`).

Read **`AGENTS.md`**, **`NEXT.md`**, and **`DESIGN.md`** first. `AGENTS.md` carries editorial/product constraints, `NEXT.md` is the active execution map, and `DESIGN.md` is the visual source of truth.

## Commands

### Web (Next.js 15 / App Router)

```bash
cd web
npm install
npm run dev          # local dev server
npm run build        # production build
npm run lint         # eslint (flat config in eslint.config.mjs)
npm run ui:audit     # enforces layout primitives & responsive rules
npm run content:audit # enforces editorial rules (see "Hard rules" below)
```

Required env vars (also wired in CI): `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`. Production serves the publishable key (`sb_publishable_…`). The self-hosted instance still accepts the legacy JWT anon key as well, and the `SUPABASE_ANON_KEY` repository variable used by CI is one — so CI validates a different credential from the one production ships.

### ETL (Python 3.12)

```bash
cd etl
pip install -r requirements.txt
PYTHONPATH=src python -m src.<module>     # all pipelines run as modules from src/
PYTHONPATH=src python -m pytest tests/    # tests
PYTHONPATH=src python -m pytest tests/test_responsibility.py::test_name  # single test
```

The schedules live in one place — `etl/scripts/run_scheduled_etls.sh`, invoked by the
`etl-daily` / `etl-weekly-*` jobs in `.github/workflows/ci.yml`. Read that script for the exact
commands and flags rather than trusting a list here; it is the source of truth.

- **Daily** (cron `0 4 * * *`): `congreso.diputados`, `congreso.asistencia`, `ine.indicadores`,
  `contratacion.contratos --since-days 7`, `bdns.subvenciones` (7-day window), `territorio.atlas`,
  `territorio.org_geolocation`, `photos.run`, `borme.officers`, `congreso.declaraciones_ocr`,
  then `common.search_refresh`.
- **Weekly** (cron `0 6 * * 1`), split into three jobs so one slow batch cannot starve the others:
  `weekly-core` (Congress directory and documents, government, responsibles, budgets, revolving
  door, institutions, BOE appointments, Kohesio, territory catalogue, Senate), `weekly-documents`
  (OCR and BORME in larger batches) and `weekly-links` (lobbying, judicial, extended INE series,
  elections, then `common.search_refresh`).

A batch runs every pipeline even if one fails, and exits non-zero listing the failures, so a single
broken source does not hide the rest.

ETL writes need `DATABASE_URL` (direct Postgres URI from Supabase → Settings → Database). Reads use the publishable key. The Supabase Python SDK is only used for reads; **all writes go through `psycopg2` via `common.db.get_pg_conn()`** — do not try to write through the SDK.

### Migrations

```bash
cd etl
python apply_migration.py ../supabase/migrations/<file>.sql   # direct apply via psycopg2
# or
npx supabase db push                                          # via Supabase CLI
```

Migration files are sorted by timestamped prefix. Local project ref is `espana-transparente` (`supabase/config.toml`); production migrations run on the VPS runner against PostgreSQL on `127.0.0.1:54322`.

## Architecture

### Data flow

```
Public sources  →  etl/src/<source>/<pipeline>.py  →  Supabase (Postgres)  →  web/src/lib/data/  →  Next.js pages
```

Pipelines are independent modules under `etl/src/`:

- `congreso/` — Congress scrapers and directory sync: `diputados`, `directory`, `cods`, `asistencia` (session votes + attendance), `declaraciones` (assets/income PDFs), `power_relationships`, `responsables`, `gobierno`.
- `ine/` — INE statistics API (IPC, GDP, EPA, debt).
- `contratacion/` — PCSP public contracts (ATOM/XML feeds).
- `bdns/` — Subsidies from `infosubvenciones.es` (organizations only).
- `photos/` — versioned politician photo pipeline with official Congreso portraits first and Wikidata as fallback; uploads immutable responsive variants to Supabase Storage.
- `puertas_giratorias/` — 3-phase research pipeline (see below).
- `presupuestos/` — PGE budget pipeline: ingests spending lines from Civio CSVs (2016-2023) and SEPG prórrogas (2024+), normalizes ministry names, resolves person-level responsibility via `responsibility_positions`.
- `senado/` — Senate scrapers (active senators + memberships, `chamber='senate'`). Same 1.5s rate-limit policy as Congreso. `senado.es` is behind Akamai and briefly 403s bursts. All Senate fetches go through `senado/transport.py` (built on `common.browser_http`).
- `instituciones/` — institutional appointments (TC, CGPJ, RTVE, SEPI) loaded from `etl/data/instituciones_nombramientos.yml`; fuzzy-matches names to `politicians` (confidence ≥ 0.85).
- `kohesio/` — EU fund beneficiaries for Spain from the Kohesio API (ESIF 2014-2027); the API only serves `offset=0`, so each run ingests up to ~30K of ~80K records. **The EC edge 403s datacenter traffic on every path** — verified 2026-08-20 from both the VPS runner and a GitHub-hosted runner, while the same requests succeed from a residential connection. Switching to a source the VPS can reach was investigated and rejected (2026-08-22): on `cohesiondata.ec.europa.eu`, all 139,395 Spanish rows of the Kohesio projects dataset have a null beneficiary, and the ERDF beneficiaries dataset pseudonymises names (`benef_name = "1"`) with a null EU allocation for Spain — switching would drop the named-recipient list entirely.
  So the fetch runs off-VPS: `scripts/push-kohesio-payload.sh` fetches from a residential machine and pushes the payload to the VPS over Tailscale (a systemd **user** timer on `desktop-ruben` runs it daily; `Linger=yes`, so it needs the machine powered on, not logged in). `weekly-core` ingests it via the `KOHESIO_PAYLOAD_PATH` repo variable. The payload carries a `fetched_at` stamp and `--from-file` refuses anything older than `--payload-max-age-days` (14), so a dead fetcher fails the weekly run loudly instead of re-ingesting frozen data.
- `common/` — shared `browser_http.py` (Akamai portals), `http.py` (retrying GET for ordinary sources), `legislature.py` (the legislature the parliamentary pipelines write; guards against a source switching to the next one), `db.py`, `responsibility.py` (admin-level normalization & money traceability helpers), `organizations.py`, `etl_runs.py`, `utils.py`.

**Akamai portals (`congreso.es`, `senado.es`).** Since late November 2026 the Congress edge rejects every client whose TLS handshake is not a browser's — curl, httpx and requests all get the ~400-byte "Access Denied" page, from the VPS *and* from residential IPs, whatever headers are sent. Every request to these hosts must go through `common.browser_http` (curl_cffi with Chrome's TLS/HTTP2 fingerprint, a per-thread cookie session, Access-Denied detection and retries); Congress scrapers use it via `congreso/transport.py`, Senate scrapers via `senado/transport.py`, official portraits via `photos.validate.download_with_final_url(browser=True)`. `browser_http` also enforces the 1.5 s spacing **per host and across threads**, so a worker pool cannot burst. Ordinary sources should use `common.http.get` (bounded retries on timeouts/5xx).

The Congress portal (`congreso.es`) rate-limits aggressively and returns 403 after bursts. `searchDiputados` is now the canonical source for active deputy identity and `codParlamentario`, but it is still served by the same rate-limited domain. **Do not lower the delay or parallelize Congress requests.** INE and `datos.gob.es` do not have this constraint.

### Web

- `web/src/app/` — App Router pages: `/`, `/diputados[/id]`, `/votaciones[/id]`, `/divergencias`, `/distorsion`, `/partidos[/id]`, `/puertas-giratorias`, `/contratos`, `/subvenciones`, `/indicadores`, `/organizaciones`, `/estado-datos`, `/corrupcion[/id]`, `/iniciativas[/id]`.
- `web/src/lib/data/` — shared boundary for Supabase reads. Page-level fetches should use the existing cached helpers or add new ones here instead of calling Supabase directly from page components.
- `web/src/lib/photos.ts` — helper for responsive `src`/`srcSet` selection from `photo_variants`.
- `web/src/lib/supabase/client.ts` — singleton Supabase client (publishable key only — read-only).
- `web/src/lib/domain-style.ts` — **single source of truth** for vote/party color tokens. Components must not redefine `VC`, `PC`, `PARTY_COLORS`, or `VOTE_COLORS` maps locally (enforced by `ui:audit`).
- `web/src/components/domain/` — `PageHeader`, `PartyBadge`, `VoteBadge`, `ExceptionBadge`, `StatGrid`, `SectionTabs`, `InfoPanel`, `SourceFootnote`, `ContextTrail`. **Reuse before adding inline alternatives.** See `DESIGN.md`.

### Schema

15+ tables under `supabase/migrations/`. Core: `politicians`, `politician_photo_versions`, `parties`, `legislatures`, `politician_memberships`, `voting_sessions`, `votes`, `initiatives`, `power_relationships`, `revolving_door` (+ `_candidates`, `_sources`), `organizations`, `annotations`, `contracts`, `grants`, `economic_declarations`. Key views: `v_attendance_summary`, `v_session_attendance`, `v_voting_session_summary`, `v_revolving_door_public`. Key function: `get_divergences()` — detects deputies voting against their parliamentary group (excludes "No vota" absences). This is an internal / deep-page analytical signal (at most relevant on an individual deputy's own profile the week it happens). **It is NOT homepage material** — never surface divergence counts on the home / front door. See AGENTS.md §2.

Multilevel responsibility (state / autonomic / municipal) is modeled across `responsibility_positions.yml` + `public_body_responsibility_map.yml` (in `etl/data/`) and materialized by `responsables.py` into Postgres for cross-linking spending to responsible officials.

### Puertas giratorias (revolving door)

Three-phase pipeline; **nothing auto-publishes**. See `etl/src/puertas_giratorias/README.md`.

1. **Ingest** → `revolving_door_candidates` (from CSV or BORME discovery; `confidence` 0–1).
2. **Review** → human curates via CLI (`python -m src.puertas_giratorias.review list|reject|publish`).
3. **Publish** → copies to `revolving_door` only when at least one `primary` source exists.

The public frontend reads exclusively from `revolving_door` and `v_revolving_door_public`. Anon users cannot see candidates.

### Data-as-PR

Some references live as YAML in `etl/data/` because no structured public source exists:
- `party_leadership.yml` — party leader → spokesperson → deputy chains (powers `power_relationships`).
- `responsibility_positions.yml`, `public_body_responsibility_map.yml`, `gobierno_historico.yml` — admin-level officials.

These are reviewed as PRs and re-ingested by their respective pipelines. Operational priorities and current known gaps are tracked in `NEXT.md`.

## Hard rules

### Editorial — enforced by `npm run content:audit`

**Policy changed 2026-06-10 (decision D5, see `docs/designs/2026-06-10-la-cadena.md`).** The site has an explicit thesis and may state it openly with a hard tone. The old ideological-word blocklist (`austriac*`, `libertari*`, Mises, etc.) is **removed**. What replaces it:

1. **Espina narrativa**: data is presented as argument, not inventory. Every dataset/chart should answer a question in the chain *gasto → déficit → deuda → quién paga*. New data earns its place by deepening the chain or a thread, not by existing.
2. **Nada desmontable**: every claim in the chain carries an official source (INE, Eurostat, PGE/SEPG, AIReF where applicable). Hard tone is allowed; unsourced or technically attackable claims are not.
3. **Eurozone defensibility**: do NOT state "Spanish debt causes Spanish inflation" as direct causality (monetary policy is the ECB's). The defensible chain: *chronic deficit → debt → interest paid via taxes* + *inflation → the State collects more (non-indexed IRPF brackets, VAT) and owes less in real terms*.
4. **Legal-risk terms still audited**: `corrupto/a`, `culpable`, `delincuente` remain forbidden for *persons* without a firm conviction — this is defamation protection, not thesis censorship.

Data pages stay factual steel: the thesis orders and frames the data; charts and figures speak with sources attached.

### UI — enforced by `npm run ui:audit`

- No `grid-cols-3` without a responsive variant (`sm:`/`md:`/`lg:`/…).
- `flex items-center justify-between` requires `min-w-0` on the flexible block (and `shrink-0` on metadata) — otherwise long names break layouts.
- Do not redefine vote/party color maps locally; import from `lib/domain-style.ts`.
- Do not implement tabs outside `components/domain/SectionTabs.tsx`.
- No arbitrary `max-w-[Npx]` — use fluid layout / shared primitives.

### When adding new ETL

1. Module path `etl/src/<source>/<pipeline>.py` with a CLI entrypoint (`if __name__ == "__main__"`).
2. Reads via Supabase client OK; writes via `common.db.get_pg_conn()`.
3. Support `--dry-run` for CI smoke checks.
4. If it should run on a schedule, add it to `.github/workflows/ci.yml` under `etl-daily` or `etl-weekly` (with `DATABASE_URL` from secrets).
5. Heavy Congress scrapers: keep `REQUEST_DELAY = 1.5s` and respect the UA convention; do not parallelize.
6. If the pipeline publishes media, prefer immutable Storage paths by content hash and keep the public pointer in Postgres promotable/rollbackable instead of overwriting files in place.

## Operational notes

- Production hostname: `spaintransparencia.info`. Frontend, self-hosted Supabase, and the GitHub Actions ETL runner live on the VPS. nginx exposes only the public Supabase APIs below `https://spaintransparencia.info/supabase`; PostgreSQL, Studio, pg_meta, analytics, and Mailpit remain private. Both client and server use that URL as `NEXT_PUBLIC_SUPABASE_URL`. The `zktpodkvlgciluhbulwr.supabase.co` cloud project referenced in `etl/.env`/`.mcp.json` is legacy/paused and not production.
- **Deploy:** pushing to `main` auto-deploys via the `deploy-web` job in `ci.yml`, which SSHes to the VPS and runs `scripts/deploy-vps.sh` (git reset to `origin/main` → `npm ci` → `npm run build` → `pm2 restart espana-transparente-web`). The job runs the build **detached** on the VPS so a dropped SSH session can't kill it, then polls a completion marker. Manual deploy uses the same script: `ssh root@<VPS_HOST> 'bash /root/Proyectos/espana-transparente/scripts/deploy-vps.sh'`. Health check: `https://spaintransparencia.info/api/health` returns `{"status":"ok","database":"ok","revision":"<deployed sha>"}`; CI compares that revision against the pushed SHA, so a deploy that silently kept the old build fails the job.

  The app does **not** run on the system Node. `scripts/ensure-node-runtime.sh` installs the version pinned in `web/.node-version` under `/opt/espana-transparente/`, verifies its SHA-256, and the deploy pins PM2's interpreter to it — the system Node stays where the other services on the box need it. CI reads the same file via `node-version-file`, so bumping the runtime is a one-line change in `web/.node-version`.

## Skill routing

When the user's request matches an available skill, invoke it via the Skill tool. When in doubt, invoke the skill.

Key routing rules:
- Product ideas/brainstorming → invoke /office-hours
- Strategy/scope → invoke /plan-ceo-review
- Architecture → invoke /plan-eng-review
- Design system/plan review → invoke /design-consultation or /plan-design-review
- Full review pipeline → invoke /autoplan
- Bugs/errors → invoke /investigate
- QA/testing site behavior → invoke /qa or /qa-only
- Code review/diff check → invoke /review
- Visual polish → invoke /design-review
- Ship/deploy/PR → invoke /ship or /land-and-deploy
- Save progress → invoke /context-save
- Resume context → invoke /context-restore

## Design System

Always read `DESIGN.md` before making any visual or UI decisions.
All font choices, colors, spacing, border radius, brand assets, and aesthetic direction are defined there.
Do not deviate without explicit user approval.
In QA mode, flag any code that doesn't match `DESIGN.md`.

Key rules derived from DESIGN.md:
- Dark mode is the **default** — do not flip this without approval
- Signal color is `#C8FF00` (acid green) — not crimson, not red
- All numeric data (amounts, counts, IDs, dates) must use `font-family: var(--font-mono)` (Geist Mono)
- Display/hero type uses Cabinet Grotesk (load from Fontshare CDN)
- Border radius max 2px — no rounded cards
- Remove card hover-float animations — they conflict with the aesthetic
- Background grid pattern is removed — no `background-image` grid on `body`
