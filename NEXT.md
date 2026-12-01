# Dirección activa — 2026-10-11

Trabajo aprobado: convertir los datos en respuestas ciudadanas, conservando las cinco áreas y La Cadena. [Criterio y auditoría de páginas](docs/designs/2026-10-11-criterio-ciudadano.md) · [Plan de cinco fases, dependencias y aceptación](docs/designs/2026-10-11-plan-ciudadano.md).

Fases 1–5 implementadas (13/10/2026); queda la aceptación humana. Fases 1–2 implementadas en bloques revisables: respuesta anual de dinero, operaciones y asociaciones, COFOG, finalidades BDNS y cuentas por subsector. Primer piloto de fase 3: [ejecución del presupuesto del Estado](docs/designs/2026-10-12-ejecucion-estado.md), créditos definitivos, obligaciones y pagos corrientes acumulados a diciembre de 2025. Cobertura temporal ampliada a los doce cortes de 2025 con evolución acumulada y fuente por corte ([contrato](docs/designs/2026-10-12-ejecucion-serie.md)). Primer ámbito territorial comparable: liquidación definitiva consolidada de las 17 comunidades en 2024 ([contrato](docs/designs/2026-10-12-liquidacion-autonomica.md)). Trazabilidad reparada con fechas de mandato, documento, método y ambigüedad de asociación ([contrato](docs/designs/2026-10-12-mandatos-evidencia.md)). Recorrido parlamentario documentado y enlaces por legislatura reparados ([contrato](docs/designs/2026-10-12-recorrido-parlamentario.md)). Piloto de actividad de control/intervenciones y tema vivienda ([contrato](docs/designs/2026-10-12-actividad-vivienda.md)). Control y sesiones del Senado documentados en el piloto de vivienda ([contrato](docs/designs/2026-10-12-control-senado.md)). Distribución salarial EPA con medias y tramos por año ([contrato](docs/designs/2026-10-12-distribucion-salarial.md)). Precios de compraventa por trimestre y territorio ([contrato](docs/designs/2026-10-12-precios-vivienda.md)). Publicación y vigencia enlazadas documentalmente para los proyectos aprobados de la XV legislatura ([contrato](docs/designs/2026-10-12-publicacion-vigencia.md)). Liquidación del sistema de financiación de 2024 con saldos y entregas a cuenta ([contrato](docs/designs/2026-10-12-financiacion-territorial.md)). Piloto de liquidación de 88 municipios de Canarias, con huecos oficiales preservados ([contrato](docs/designs/2026-10-12-liquidacion-local.md)). [Auditoría PGE](docs/designs/2026-10-12-auditoria-pge.md): ediciones verificadas, programas reconciliados y referencias 2023 separadas. [Primer resultado sanitario](docs/designs/2026-10-12-espera-sanitaria.md): espera quirúrgica a diciembre de 2025, edición rectificada, 19 administraciones y gasto nacional con periodo independiente. [Piloto PRTR DUS 5000](docs/designs/2026-10-12-prtr-dus5000.md): presupuesto y concesión por expediente, sin inferir pagos. [Programas FEDER](docs/designs/2026-10-12-cohesion-feder.md), PR #77: implementación y transferencias netas con cortes independientes. [Pagos PAC](docs/designs/2026-10-12-pagos-pac.md), PR #78: cierre financiero consolidado de 2025 y organismos pagadores, fondos y periodos separados. [Instrumentos MRR](docs/designs/2026-10-12-instrumentos-mrr.md): compromisos ICO por anualidad, contexto de subvenciones/financiación y contraste metodológico AIReF. [Estudio BDNS](docs/designs/2026-10-12-estudio-ayudas-anonimizadas.md): cobertura acotada, reutilización y riesgos de reidentificación, sin microdatos persistidos ni ampliación ficticia. [Matriz ciudadana](docs/designs/2026-10-12-matriz-ciudadana.md): primeras respuestas de Personas y Decisiones implementadas; continúan las demás áreas, colecciones y fichas. [Identidad de contratos](docs/designs/2026-10-12-identidad-contratos.md): fuente oficial, lotes y resultados por edición; no sumar ni atribuir el primer resultado a todo el expediente. [Compras y competencia](docs/designs/2026-10-13-compras-competencia.md): primera respuesta de `/contratos` por año de adjudicación, administración y división CPV. Matriz ciudadana completada (PRs #85–#87): Territorio sin mezclar fases, primera respuesta de Economía (salario frente a precios), Estado de datos y Búsqueda por preguntas cubiertas, participación en votaciones sin afirmar ausencias, rastros sin atribución colectiva. **Las cinco fases del plan están implementadas y desplegadas.** Tras el despliegue (13/10) se corrigieron fallos de frescura: reintentos y retardo en descargas de Congreso e IGAE (#83, #91, #92), ingesta de contratos que se detenía ante una coincidencia ambigua (#90) y orden de los pipelines del Senado (#89). Operativo abierto: senado.es (Akamai) bloquea durante horas la IP del VPS tras el rastreo de senadores; el 13/10 las votaciones se verificaron desde una IP residencial (sin sesiones nuevas desde el 29/09). Si el bloqueo se repite, aplicar el mismo esquema que Kohesio (descarga fuera del VPS). Pendiente fuera de lo técnico: sesiones de comprensión con 5–8 personas reales. Trabajo nuevo candidato: recuperar ediciones PCSP históricas desde los ficheros mensuales para medir competencia por lote en todo el histórico; plataformas autonómicas agregadas; ampliar liquidación local más allá de Canarias.

**Operativo 1/12/2026.** (1) congreso.es pasó a rechazar toda conexión sin huella TLS de navegador (también desde IP residencial); todas las peticiones a Congreso y Senado van ahora por `etl/src/common/browser_http.py` (curl_cffi). (2) **Cambio de legislatura pendiente.** Las Cortes se disolvieron el 6/10/2026 (Real Decreto 806/2026, BOE-A-2026-20742); elecciones el 29/11; la XVI Legislatura se constituye el 23/12/2026. Desde la disolución, `DiputadosActivos` y `searchDiputados` solo listan la Diputación Permanente (137); el portal sigue mostrando los 354 diputados de la XV como activos. Los pipelines escriben siempre en la XV (`common/legislature.py`); `congreso.diputados` y `senado.senadores` se detienen en cuanto la fuente publique miembros de la siguiente legislatura, y `publicacion`/`actividad` ya validan `Leg.15`. Trabajo a partir del 23/12: parametrizar la legislatura en los pipelines parlamentarios (URLs `targetLegislatura`, `idLegislatura`, `leg15`, `legis15`), cerrar las pertenencias de la XV con fecha de fin, y decidir cómo muestra el portal una legislatura cerrada.

La [arquitectura del 19 de septiembre](docs/designs/2026-09-19-exploracion-y-cadena.md) sigue como base. El documento siguiente se conserva como histórico; los próximos trabajos se rigen por el plan del 11 de octubre.

---

# PLAN.md — España Transparente: Product Direction

Generated by /office-hours on 2026-05-22. Last updated 2026-07-05 (quality audit: ETL status coverage + D5 documentation sync).
Branch: main
Repo: espana-transparente
Status: Phase E active. Phase D IA is complete; the current product work is "La Cadena": thesis-led, source-backed presentation of gasto → déficit → deuda → quién paga. Self-hosted ETLs, critical backups and public freshness monitoring are hardened; the 2026-07-05 pass expanded freshness coverage to newer Economía/Territorio/Distorsión pipelines.

---

## Vision

> "I show you the relevant information the government does not want you to know.
> I help you understand what IPC, inflation, and public debt actually mean for your life."

España Transparente is two things simultaneously: an accountability tool for researchers and journalists,
and an economic literacy platform for citizens who never studied economics. Nobody else has built this
combination. The official transparency portal (`transparencia.gob.es`) is a compliance instrument, not
a product. The INE publishes numbers nobody can read. This project bridges both gaps.

---

## Problem Statement

Public money in Spain is traceable in theory and opaque in practice. Contracts, subsidies, EU funds,
asset declarations, and institutional appointments are scattered across incompatible official sources.
Meanwhile, the economic indicators that affect every citizen's daily life (IPC, salario medio, deuda
pública) are published as raw tables that require economics training to interpret.

---

## What Makes This Compelling

- The only Spanish portal that connects money → officials → organizations in one searchable place.
- The only place that tells your dad what IPC actually means for his rent and salary.
- Explicit thesis, but every claim is tied to official public sources and must remain eurozone-defensible.

---

## Constraints

- Self-hosted Postgres on the production VPS, private on `127.0.0.1:54322`. No new heavy tables without auditing current usage first.
- `transparencia.gob.es` is the government's own portal — Spain has a documented pattern of
  labeling accountability journalism as partisan. Source-backed defensibility and legal-risk
  hygiene are non-negotiable.
- Congress portal rate-limits at 1.5s/request. Declaration PDF parsing must be async and resumable.
- Self-hosted VPS (Node 22 + PM2 + nginx). Server-side compute is available but not unlimited — keep pages cacheable.

---

## Phase D — Information Architecture redesign (complete; historical foundation)

Decided 2026-05-25, approved. This is the next major body of work after the data-coverage
phases (A–C). It is pure IA/UI — **no new data pipeline needed**. No time pressure: the
correct redesign was chosen over the fast patch.

> **REVISION 2026-05-25 — "persona primero".** The thread spine shipped, but two of the
> abstract-concept threads (`Poder`, `Integridad`) proved unintuitive and — worse —
> *ontologically wrong*: `Poder` ("¿Quién manda y cómo decide?") attributed agency to
> aggregates (Gobierno, Senado, Partidos), and institutions were cross-listed as
> "Organismos de control" (an actor). This contradicts the core thesis (AGENTS.md §1:
> "cada agregado se muestra como un conjunto de personas, no un ente con voluntad propia").
> **Governing principle adopted: top-level categories name *things*, not *agencies*.**
> Persons are the only agents; everything else is a thing (money, a law, a number, a place)
> or a container of persons (organization, institution, party).
>
> Consequences (current IA, supersedes the table below):
> - **"Personas" returns as a top-level category** — reversing the earlier "Personas stops
>   being a top-level group" decision. It absorbs the former `Poder` + `Integridad` as three
>   sub-groups: **Cargos** (diputados, senado, gobierno, partidos, nombramientos) ·
>   **Decisiones** (votaciones, iniciativas) · **Conducta** (declaraciones, puertas
>   giratorias, procesos judiciales).
> - Top-level threads are now three concrete nouns: **Personas · Dinero · Economía**.
> - `instituciones` lives once, under Personas/Cargos as "Nombramientos" (no more
>   "Organismos de control" duplicate). `fondos-ue` is canonical under Dinero only.
>   `organizaciones` stays under Dinero as a recipient (a thing, not an actor).
> - `/poder` and `/integridad` redirect permanently to `/personas`. Leaf URLs unchanged.

### The problem

Data coverage has outrun the interface. ~20 datasets now exist, but the IA is organized
around the data model (17 source-named sections in 3 groups: Personas / Dinero y leyes /
Conexiones y contexto) instead of around what a visitor wants to know. A first-time visitor
cannot find what they came for. The richest asset — the EntityTrail graph (money → person →
org → case) — is buried inside detail pages, invisible from the front door. The fix is an
**intent layer on top of the source data**, not a reskin.

### Audience priority (locked)

1. **Citizen, "what affects me"** (theme-guided, no name in mind) — *most important*.
2. **Citizen, named-entity lookup** (arrives with a deputy / party / scandal) — almost equal.
3. **Researcher, follow-the-thread** — must be decently covered.

The front door leads with #1; the design serves all three by layer.

### Front door (locked)

Scrollytelling "state of the nation": a curated top-to-bottom narrative that teaches as you
scroll. Each anchor is a real number with plain-language meaning (deuda per cápita · qué es;
IPC del mes · qué significa para ti; el mayor contrato del mes). Editorial in *sequencing*,
strictly factual in *selection*.

### Chosen approach: threads as the spine

Reorganize the whole IA around ~5 durable citizen threads. The scrollytelling home crowns
them; each thread is a curated narrative-plus-explore landing weaving several datasets;
source pages become the deep layer reachable *within* a thread; EntityTrail is the
connective tissue. Top-level nav: 17 items → ~5 threads + persistent search.

| Thread | Citizen question | Primary datasets (deep layer) |
|---|---|---|
| **Dinero** | ¿A dónde va el dinero público? | trazabilidad, presupuestos, contratos, subvenciones, fondos UE, organizaciones (contrapartes) |
| **Economía** | ¿Cómo me afecta la economía? | indicadores (IPC, deuda, paro, salario, PIB) + explicaciones en lenguaje llano |
| **Integridad** | ¿Es honesto quien me representa? | declaraciones, puertas giratorias, procesos judiciales, nombramientos institucionales |
| **Poder** | ¿Quién manda y cómo decide? | gobierno, partidos, diputados, senado, votaciones, iniciativas |
| **Tu territorio** | ¿Qué pasa donde vivo? | gasto autonómico (CCAA), gasto municipal, tus representantes por provincia |

**"Personas" stops being a top-level group.** People and organizations become connective
*entities* that appear as actors inside every thread, reached primarily via global search
and via the threads where they act.

### Premises (agreed)

1. The redesign ADDS an intent layer; it does NOT delete source sections. Every source page
   survives as the deep layer. Richness preserved; only the entry changes.
2. **Curation by mechanical rule, never opinion.** Each anchor's selection rule is factual
   and sourced. The narrative teaches *what a number means*, never *asserts a scandal*.
   **Vote divergence is NOT a front-door anchor — deep-page / analytical only** (see fix
   note below and AGENTS.md §2).
3. **Named-entity lookup is a fixture, not a section:** persistent, instant global search
   from every screen.
4. **EntityTrail becomes both an embedded component AND a standalone surface** (out of the
   detail-page basement), but stays tier 3 — not the front door. Reuses existing trail
   queries; needs a non-graph (list/table) fallback for accessibility + small screens.
5. **Future data scope is governed by "does it complete a story we already tell," not "is it
   available."** New data must deepen an existing thread, not add a 21st directory item.
   *This supersedes "ingest what's available" as the scoping rule for all future data work
   (see the Data Gaps Register below — re-read it through this lens).*

### Divergence-on-homepage: root cause fixed (2026-05-25)

Agents repeatedly tried to put vote divergence on the homepage. Drivers: AGENTS.md §2
instructed "build UI to highlight divergences"; CLAUDE.md flagged `get_divergences()` as the
only named "Key function"; DESIGN.md reserved the signal color exclusively for divergences (now broadened — see 2026-05-25 decision);
the live homepage renders a divergence section. **Patched:** AGENTS.md §2 (scoped to
deep-page/data-modeling, "No pongas recuentos de divergencias en la home") + CLAUDE.md note.
**Build status:** fixed 2026-05-25. `DESIGN.md` now scopes signal color to highlighted
evidence / sourced anomalies / exception counts, and the homepage divergence section was
removed from `web/src/app/page.tsx`.

### Phase D foundation slice (shipped 2026-05-25, "persona primero" revision live)

- `web/src/lib/thread-config.ts` — source of truth for the **three** intent threads:
  **Personas, Dinero, Economía**. The territorial spend views stay live as deep links inside Dinero (`/territorio`, `/ccaa`, `/municipios`); `/poder` and `/integridad` no longer exist as routes.
- Top-level nav generated from thread config; 17 items → 3 thread menus + search.
  Existing source routes stable and listed as deep links inside their menus.
- Thread routes live: `/personas`, `/dinero`, `/economia`.
  All three have live-data anchor cards (`ThreadLanding` + `ThreadAnchorCard`) and source indexes.
  - `/personas` — gobierno, iniciativas, puertas giratorias anchors.
  - `/dinero` — registros de gasto, mayor contrato del mes, fondos UE anchors, plus territorial spend entries (`/territorio`, `/ccaa`, `/municipios`).
  - `/economia` — IPC mensual, deuda pública, tasa de paro anchors.
- Home (`/`) rebuilt: hero + freshness strip + `ThreadCard` grid (one card per thread).
  Clean, no `NarrativeSection` per thread — cards link directly to thread landings.
- `RevealSection` client component: fade + 12px rise on IntersectionObserver,
  `prefers-reduced-motion` → instant, `<noscript>` CSS safety net.
- `ContextBreadcrumb` auto-derives "Inicio › Thread › Section" from pathname + `SECTION_META.groupLabel`.
- Mobile drawer: inline `SearchForm` at top; auto-closes on pathname change.
- `EntityTrail` embedded: links to `/rastro/[type]/[id]` standalone surface.
- Sitemap includes the three thread routes plus the territorial spend routes.

### Phase D navigation consolidation (shipped 2026-06-09)

- Header and mobile navigation expose only the three hubs, persistent search and portal utilities.
- Redundant indexes are consolidated as hub views: diputados/directorio-asistencia-divergencias, dinero/resumen-trazabilidad, economía/resumen-series-calculadoras and territorio/mapa-autonómico-municipal.
- Legacy index URLs redirect permanently while preserving filters. Detail URLs remain stable.
- Thread landings put exploration choices before supporting figures; breadcrumbs and footer links use canonical hub URLs.

### Execution notes

- **Routing:** ✅ All existing source paths stable. Three thread routes live; the territorial spend views remain as deep links under Dinero.
- **Search:** ✅ Global FTS covers all entity types. Client debounce via `/api/search/suggest`. `/buscar` full-page search.
- **Thread anchors:** ✅ ISR `revalidate = 3600`. Stale/empty fallbacks in place per thread.
- **Mobile + motion:** ✅ `RevealSection` + `prefers-reduced-motion`. Desktop: 3 thread dropdowns. Mobile: drawer with inline search + 3 thread groups.
- **EntityTrail standalone:** ✅ `/rastro/[type]/[id]` built. Embedded card links to it. Accessible list format.
- **Locale:** Single-locale (Spanish). No i18n layer.

### Success criteria

- No-name visitor reaches a relevant, understood answer in one scroll + one click (vs.
  parsing a 17-item directory today).
- Named visitor reaches that entity from any screen via search in one action.
- Every source page stays reachable; zero orphaned datasets; nav top level 17 → ~5 + search.
- A written curation rule exists for every home anchor: thesis explicit, source attached, eurozone-defensible.
- A one-line scoping test exists for any new dataset ("which thread does it deepen?").
- No divergence surface anywhere on the home.

### Open questions (resolved)

1. **Dual-home datasets** — resolved by hallway test: organizaciones → Dinero, instituciones → Integridad (cross-listed Poder), CCAA/municipios → Territorio, iniciativas → Poder.
2. **4 or 5 threads** — revisited: the real product did not support a standalone territorial thread. Territorial spend now lives canonically under Dinero.
3. **Scrollytelling depth** — resolved: lean "calm sectioned" shipped.
4. **`/distorsion`** — resolved: lives under Personas/Decisiones as the electoral-rule context for how votes become seats.
5. **DESIGN.md signal-color broadening** — ✅ approved 2026-05-25. Scope: highlighted evidence, sourced anomalies, exception counts. Vote-divergence home recaps excluded.

### Hallway test results (2026-05-25)

5 personas, 3 mismatches found and fixed:

| Persona | Want | Clicked | Correct | Fix |
|---|---|---|---|---|
| María (jubilada) | IPC / pensión | Economía | Economía | ✅ no fix |
| Carlos (autónomo) | Contratos a empresas | **Integridad** | Dinero | Dinero description now signals watchdog intent |
| Elena (enfermera) | Puertas giratorias | Integridad | Integridad | ✅ no fix |
| Ramón (agricultor) | Fondos UE por región | **Dinero** | Dinero | La entrada territorial de gasto vive dentro de Dinero |
| Sofía (funcionaria) | Nombramientos TC | **Poder** | Integridad | Instituciones cross-listed in Poder as "Organismos de control" |

Revisión posterior: **no mantener Territorio como hilo principal mientras solo exponga gasto**. El acceso territorial al gasto queda absorbido por Dinero y `territorio` pasa a ser una vista profunda de mapa.

Taxonomy now locked. SECTION_META groupLabel unchanged (breadcrumbs show primary thread).

### Hallway test results (2026-06-01 — three-thread IA)

Re-run against **Personas · Dinero · Economía** after thread landing polish. Five personas, one copy tweak:

| Persona | Want | Clicks | Correct | Fix |
|---|---|---|---|---|
| María (jubilada) | IPC / pensión | Economía | Economía | ✅ no fix |
| Carlos (autónomo) | Contratos a empresas | Dinero | Dinero | ✅ no fix |
| Elena (enfermera) | Puertas giratorias | Personas | Personas | ✅ no fix |
| Ramón (agricultor) | Fondos UE por región | Dinero | Dinero | Dinero thread question now mentions territorio |
| Sofía (funcionaria) | Nombramientos TC | Personas | Personas | ✅ no fix; rastro breadcrumbs fixed (Poder → Personas) |

---

## Current Status (2026-05-25)

The project has advanced faster than the original phased plan. Here's where everything stands:

### ✅ Phase A — Economic Literacy (COMPLETE)

- `web/src/lib/indicator-explanations.ts` with typed `IndicatorExplanation` interface
- Plain-language explanations for IPC, IPC_VAR_MENSUAL, IPC_VAR_ANUAL
- One-liner subtitles on index cards, long explanations + "¿Qué significa esto para ti?" on detail pages
- `CopyLinkButton` component for shareable per-indicator deep links
- `.limit(500)` on `getIndicators()`
- `content:audit` CI rule: every indicator_code must have an explanation entry
- vitest tests for explanations + copy-link behavior
- La cobertura inicial solo tenía 3 indicadores IPC; ahora Economía incluye INE ampliado, IPC por subgrupos y deuda Eurostat. Los gaps vivos son ingresos públicos/recaudación, SEPE y afiliación.

### ✅ Phase B — Data Closure: Declarations + SEPI (COMPLETE)

- 566 structured declaration records for 349 politicians (via OCR + OpenData pipelines)
- 12 SEPI subsidiaries with board data surfaced on `/organizaciones/[id]`
- OCR pipeline (`declaraciones_ocr.py`) handles `bienes_rentas` and `intereses_economicos` PDFs
- OpenData pipeline (`opendata_intereses.py`) ingests machine-readable docacteco JSON
- 197 ETL tests pass
- CI workflow runs OCR (25 PDFs/day + 150/week) + OpenData + search refresh
- **Remaining OCR**: continues in CI — daily 25 + weekly 150 PDFs (`--resume`)

### ✅ Phase B.5 — Judicial Accountability (COMPLETE)

- `etl/src/judicial/wikipedia.py` — scrapes the Wikipedia annex of Spanish corruption cases
  - 160 named cases with procedural status, territory, organizations, crimes
  - 96 organization actors extracted, reviewed, and party-matched (63 linked to `parties` table)
  - Individual person extraction from case pages via `--extract-people` flag (wiki page parsing for "Imputados"/"Acusados" sections)
  - Matching now covers both `organizations` AND `parties` tables
- `etl/src/judicial/cgpj.py` — ingests CGPJ aggregate statistics
- `etl/src/judicial/review.py` — review gate for approving/rejecting actor links
- `corruption_case_actors` now has `party_id` FK → entity_trail connects judicial cases to politicians via party membership
- Added `'wikipedia'` to allowed `corruption_cases.source_type` values
- Wikipedia scraper + CGPJ scraper added to weekly CI (with `--extract-people`)

### ✅ Phase C v1/v2/v3 — Unified Entity Graph (COMPLETE)

- `v_entity_summary` materialized view with organization + person totals
- `get_entity_trail()` SQL function: returns connected people, orgs, AND judicial cases for any entity
  - Connections: SEPI appointments, revolving doors, BORME directorships, government positions, power relationships, contract/subsidy counterparties, **judicial cases** (via party membership), **CNMC lobbying groups** (for organizations)
  - BORME officers now also appear in organization entity trails (people working at this company)
  - Judicial cases appear as "Casos judiciales" group in EntityTrail UI
- `EntityTrail` React component: renders cross-entity connections with 3 groups (Personas, Organizaciones, Casos judiciales)
- Integration: added to `/organizaciones/[id]` and `/diputados/[id]` with Suspense loading
- Search: entity trail data available

**Remaining**: BORME and CNMC pipelines need more data. Surfaces auto-populate as
the daily and weekly self-hosted batches accumulate reviewed coverage.

### 🚧 BORME Company Directors (IN PROGRESS — bulk run started 2026-05-25)

- Schema + ETL (`src/borme/officers.py`) + UI done
- **209 officers across 17 orgs** (up from 9 officers / 2 orgs after manual bulk run)
- ~722 companies + ~2,200 public bodies remaining to process
- OpenMercantil free tier: 200 req/day — bulk runs limited by API quota
- Improvements added 2026-05-25: municipal position filtering, match validation, better token matching
- Fuzzy matching to politicians implemented (0.85 confidence threshold, 0 matches so far)
- Daily CI processes 100 orgs/batch; weekly CI 200; bulk runs accelerate when API quota allows
- **Remaining**: Continue ingestion until coverage is useful; surface matches on politician pages

### ✅ CNMC Lobbying Register (surfacing shipped 2026-06-01)

- Schema + scraper (`src/lobbying/rgi.py`) and public surfaces are complete.
- Historical hosted snapshot: 618 groups, 33 candidate links, 28 reviewed and 5 rejected.
- Self-hosted snapshot on 2026-06-09: 100 groups and 4 pending links. The prior
  review decisions were not present after the rebuild and must not be recreated
  automatically.
- **Remaining**: rerun the source ETL to restore coverage, then review candidate
  links manually. New reviewed/rejected decisions are now retained and backed up.

---

## Data Gaps Register

| Data Source | Current Status | Priority | Notes |
|---|---|---|---|
| Asset/income declarations | ✅ Complete | Done | OCR + OpenData pipelines shipping weekly |
| SEPI subsidiary boards | ✅ Complete | Done | 12 subsidiaries with board data |
| BORME company directors | 🚧 In progress | Now | Ingesting 200/week; EntityTrail surfaces org→people connections |
| Corruption proceedings + contract links | ✅ Complete | Done | 160 cases + 96 reviewed actors (63 party-matched); EntityTrail connected; person extraction live |
| Lobbying register (CNMC RGI) | 🚧 Rebuilding coverage | Now | Pipeline and UI complete; self-hosted coverage/reviews must be repopulated from source and manual review. |
| Economic indicators (salario, paro, PIB) | ✅ Complete | Done | `indicadores_ampliados.py`: PIB, PIB_VAR_ANUAL, TASA_PARO, PARADOS, SALARIO_MEDIO (379 rows); explanations in place |
| Deuda pública | ✅ Complete | Done | `bde.py` via Eurostat: 31 years of data; explanation added |
| Ingresos públicos / recaudación (AEAT o IGAE) | Not started | **Now** (Phase E hito 2.5) | Sin esta serie La Cadena no puede mostrar el déficit como hueco gasto-ingresos; AEAT publica informes mensuales de recaudación, IGAE ingresos no financieros |
| Beneficiarios de prestaciones por desempleo (SEPE) | Not started | Next | Para el "cruce laboral" (beneficiarios ↑ con parados ↓); SEPE publica estadísticas mensuales |
| Afiliación Seguridad Social | Not started | Next | Tercera serie del cruce laboral; Seg. Social publica medias mensuales |
| Ministerial meeting agendas | Not started | Later | Partially on SAGE portal |
| Historical budget execution | Not started | Later | Intervención General publishes monthly reports |
| Lobbying meetings (SAGE) | Not started | Later | Ministerial agenda disclosures |

---

## What To Do Now (updated 2026-05-25)

### ✅ DONE: Phase D — Information Architecture redesign

Full foundation slice shipped. See "Phase D foundation slice" section above for details.
All web CI checks pass (lint, ui:audit, content:audit, build). Deployed to dev branch.

### ✅ DONE: 5-person hallway test (2026-06-01)

Three-thread IA validated. See table above.

### ✅ DONE: Merge dev → main (2026-06-01)

Fast-forward merge to `main` pushed; production deploy triggered. Supabase migrations applied (`20260701000000`, `20260703000000`). Entity summary refreshed; **28 CNMC lobbying links reviewed**.

### ✅ DONE: Judicial entity graph connection (Steps 1-4)

- `corruption_case_actors` now has `party_id` → 63/96 actors matched to political parties
- `get_entity_trail()` includes judicial cases (via party membership), CNMC lobbying, and BORME officers on org pages
- EntityTrail UI shows "Casos judiciales" group
- Wikipedia scraper: party matching + `--extract-people` person extraction from case pages
- Migration: `20260625000000_judicial_entity_graph.sql` applied

### ✅ DONE: Economic indicators (Step 5)

- `etl/src/ine/indicadores_ampliados.py`: PIB, PIB_VAR_ANUAL, TASA_PARO, PARADOS, SALARIO_MEDIO
- 379 data points ingested across 5 indicators
- Explanations in `indicator-explanations.ts` for all 8 indicator codes
- `content:audit` now checks all 3 ETL files (indicadores.py, indicadores_ampliados.py, bde.py)
- CI updated: `indicadores_ampliados` weekly, `wikipedia --extract-people` weekly
- `db.py` fixed: Supabase pooler read-write session override

### ✅ DONE: Economía depth — calculadora de poder adquisitivo (2026-06-05)

First step in deepening the **audience-#1** thread (citizen "¿qué me afecta?"), which had
lagged behind the researcher-tier data work. Pure IA/UI, no new ETL — reuses the existing
IPC general-index series ("IPC", 20y history via `nult=240`), so it passes the scoping rule
("deepens an existing thread").

- `web/src/lib/purchasing-power.ts` — pure CPI-ratio adjustment helper + `web/src/lib/purchasing-power.test.ts` (6 vitest cases).
- `web/src/components/indicators/PurchasingPowerCalculator.tsx` — client tool: "¿Cuánto vale hoy el dinero de antes?" Importe + año → equivalente hoy, inflación acumulada, inflación media anual, poder de compra perdido. 100% client-side (no server work per request). Geist Mono on all numbers, signal color on the hero figure, factual labels only.
- `getIpcIndexSeries()` in `lib/data/conexiones.ts` — full IPC index series (the 120-pt `getIndicatorPoints` cap is too short for multi-decade spans).
- `ThreadLanding` gained an optional `feature` slot (above the source index); calculator surfaces on `/economia` and embedded on `/indicadores/IPC`.
- All web CI checks pass (lint, ui:audit, content:audit, build) + vitest.

### ✅ DONE: Economía depth — calculadora "tu salario vs IPC" (2026-06-05)

Second step in deepening the **audience-#1** thread. Pure IA/UI, no new ETL — reuses the
existing IPC general-index series + SALARIO_MEDIO data. Passes the scoping rule.

- `web/src/lib/salary-vs-ipc.ts` — salary-vs-inflation logic with optional current-salary gap calculation + `web/src/lib/salary-vs-ipc.test.ts` (11 vitest cases).
- `web/src/components/indicators/SalaryVsIpcCalculator.tsx` — client tool: "Tu salario vs la inflación". Inputs: reference salary + frequency + year + optional current salary. Outputs: equivalent today, inflation accumulated, annualized inflation, gap in € and %, real value of current salary. 100% client-side.
- Surfaces on `/economia` (alongside `PurchasingPowerCalculator`) and embedded on `/indicadores/SALARIO_MEDIO`.
- All web CI checks pass (lint, ui:audit, content:audit, build) + vitest.

**Next candidates to deepen Economía further:** ingresos públicos/recaudación para cerrar el cruce gasto-ingresos; SEPE + afiliación para el cruce laboral.

### ✅ DONE: Accountability surfacing — divergencias, trazabilidad, fix de link (2026-06-05)

Pure IA/UI slice. No new ETL — reuses queries existentes que no tenían consumidor UI.

- **Nueva página `/divergencias`** — ranking top 50 de diputados por votos divergentes a su grupo parlamentario. Reutiliza `getDivergenceRanking()` + `v_divergence_ranking`. Foto, partido, count. Señal color en números. Descripción factual neutra (AGENTS.md §2: excepción como dato analítico, nunca como titular de portada). Incluida en nav bajo Personas › Decisiones.
- **Fix de link en `/votaciones`** — el link "Ver divergencias de voto →" apuntaba incorrectamente a `/distorsion` (distorsión electoral D'Hondt). Ahora apunta a `/divergencias` con texto "Ranking de divergencias de voto →".
- **Trazabilidad en `/iniciativas/[id]`** — se amplió `getInitiativeDetail` para traer `origin_type`, `eu_directive_ref`, `budget_veto_used`. Se añadieron filas condicionales al detalle: origen (ej. "Proyecto del Gobierno", "Transposición de directiva UE"), referencia de directiva UE, y "Veto presupuestario utilizado". Todo factual y trazable a la fuente.
- Nota: `/corrupcion/[id]` **ya** renderiza los vínculos revisados con contratos/subsidios/organizaciones (`v_corruption_contract_links_public`) en la sección "Vínculos revisados". No requirió cambios.

### ✅ DONE: Lobbying register surfacing (2026-06-05)

Pure IA/UI — the ETL (`src/lobbying/rgi.py`) ya terminó hace semanas.

- `web/src/lib/data/lobbying.ts` — `getLobbyingGroupsPage`, `getLobbyingGroupById`, `getLobbyingCategories`.
- `/grupos-de-interes` — tabla paginada (50/page) de 618 registros CNMC. Búsqueda por nombre (server-side `ilike`) + filtros por categoría (pills). Descripción factual: "organizaciones inscritas que declaran intentar influir en reguladores o poderes públicos".
- `/grupos-de-interes/[id]` — detalle: objetivos, actividades, áreas de interés, representante legal, contacto, dirección, vínculos revisados con organizaciones del portal.
- Añadido a Personas › Conducta en thread-config y nav-config.
- Todos los checks pasan: lint, ui:audit, content:audit, build, vitest.

### 1. Continue BORME bulk ingestion (rate-limited)

Bulk run 2026-05-25 increased BORME from 9 to 209 officers (17 orgs).
OpenMercantil free tier caps at 200 req/day — run `--limit 200 --resume` daily
until the ~722 remaining companies are processed. Public bodies (2,200)
are lower priority since most won't have Mercantil Registry entries.

CNMC lobbying links must be repopulated on the self-hosted instance. Run
`--resume`, then use the review CLI; never infer approval from confidence alone.

### 2. OCR batch completion

Remaining PDFs drain via daily CI (25/batch) + weekly CI (150/batch). Not blocking anything.

### ✅ DONE: Economía depth — deuda per cápita contextualization (2026-06-05)

Third step in deepening the **audience-#1** thread. Pure IA/UI, zero new ETL — reuses the
existing BDE debt series (`bde.py`, 31 years via Eurostat) + approximate INE population data
hardcoded in `lib/debt-per-capita.ts` (avoids a new ETL pipeline for a single static series).

- `web/src/lib/debt-per-capita.ts` — helper with population lookup (linear interpolation between INE data points), `computeDebtPerCapita()`, `getDebtContext()` (10-year change), `monthsOfSalary()`. Population data sourced from INE official figures 1995-2024.
- `web/src/lib/debt-per-capita.test.ts` — 12 vitest cases covering interpolation, per-capita calculation, context extraction, and salary-months conversion.
- `web/src/components/indicators/DebtPerCapitaContext.tsx` — embeddable card: hero per-capita figure (Geist Mono), sparkline of last 10+ years, 10-year change percentage (signal color if increased), contextual line: "equivale a X meses del salario medio bruto anual" when salary data is available.
- `/economia` — new ThreadAnchorCard "Deuda per cápita · YYYY" showing the latest per-capita amount.
- `/indicadores/DEUDA_PUBLICA` — `DebtPerCapitaContext` embedded below the explanation section. Fetches latest `SALARIO_MEDIO` for contextual comparison.
- All web CI checks pass (lint, ui:audit, content:audit, build) + vitest (47 tests total).

### ✅ DONE: `/asistencia` — ranking global de asistencia a plenos (2026-06-05)

Pure IA/UI, zero new ETL — reuses `v_attendance_summary` which already powers individual deputy profiles.

- `web/src/lib/data/attendance.ts` — `getAttendanceRanking()` with JOIN to politicians + memberships + parties. Party filter. Pagination 50/page.
- `/asistencia` — paginated table with numeric ranking, photo, name, party (color dot), total sessions, sessions present, attendance %. Color-coded %: green ≥90%, normal 75-90%, signal <75%. Party filter pills.
- Added to Personas › Cargos in thread-config and nav-config.
- All web CI checks pass (lint, ui:audit, content:audit, build) + vitest.

### ✅ DONE: IPC subgrupos COICOP — "Tu cesta de la compra" (2026-06-05)

Fourth step in deepening the **audience-#1** thread. New ETL pipeline + client calculator.

- `etl/src/ine/ipc_subgrupos.py` — ingests 14 INE Tempus3 series (general index + 12 COICOP subgroups). Codes discovered via SERIES_TABLA/76125 endpoint. 3,360 data points. Added to CI weekly.
- `web/src/lib/ipc-basket.ts` — `DEFAULT_BASKET_WEIGHTS` (approximate INE official weights), `computeBasketInflation()` (weighted personalized inflation), `getAvailableYears()`.
- `web/src/lib/ipc-basket.test.ts` — 6 vitest cases.
- `web/src/components/indicators/IpcBasketCalculator.tsx` — client tool with 12 weight sliders, year selector, reset to INE basket button. Results: personalized basket inflation %, general IPC inflation %, gap. Breakdown table by subgroup. Color-coded: signal if basket > general, green if basket < general.
- Integrated in `/economia` feature slot (first of the three calculators) and `/indicadores/IPC`.
- Added 12 subgroup explanations to `indicator-explanations.ts`. Updated `content-audit.mjs` to include `ipc_subgrupos.py`.
- All web CI checks pass (lint, ui:audit, content:audit, build) + vitest (53 tests total).

### ✅ DONE: Budget provenance labels — `source_kind` on `/presupuestos/[section]/[program]` (2026-06-05)

Pure IA/UI, zero new ETL — reuses existing `source_kind` field computed in `v_budget_summary`.

- `components/presupuestos/BudgetProvenanceBadge.tsx` — badge ámbar "Prorrogado desde XXXX" / "Prórroga oficial · en vigor XXXX". `BudgetProvenanceNote` — explicación factual sobre qué significa (sin presupuesto aprobado, cifras del año anterior siguen en vigor automáticamente).
- `/presupuestos/[section]/[program]` — border ámbar + badge prominente + nota explicativa en cada año de histórico con prórroga.
- `/presupuestos/[section]` — border ámbar + badge visible en cards de programa.
- `/presupuestos` — contador "En prórroga" en StatGrid con hint explicativa cuando aplica.
- All web CI checks pass (lint, ui:audit, content:audit, build) + vitest.

### ✅ DONE: Global `/distorsion` page — dinámica con comparativa (2026-06-05)

Replaced hardcoded 2023 data with dynamic DB-backed elections.

- `etl/data/election_results.yml` — curated seed data from Ministerio del Interior for 2019-11-10 and 2023-07-23 general elections (results + provincial thresholds).
- `supabase/migrations/20260705000000_election_results.sql` — `election_results` and `election_provinces` tables.
- `etl/src/elections/ingest.py` — pipeline that reads YAML and upserts to DB. Added to CI weekly + dry-run.
- `web/src/lib/data/elections.ts` — `getElectionDates`, `getElectionResults`, `getElectionProvinces`.
- `/distorsion` — fully rewritten:
  - Election selector pills (2019 vs 2023).
  - Dynamic tabs: votes per seat, % votes vs % seats, provincial threshold.
  - `ElectionCompare` component: compare two elections side-by-side with seat change and vote % change per party.
- Integrated into Personas › Decisiones navigation so the built page is reachable from the canonical IA, not only from sitemap/direct URL.
- All web CI checks pass (lint, ui:audit, content:audit, build) + vitest.

### NEXT (ACTIVE): Phase E — La Cadena (designed 2026-06-10)

Design approved in office-hours session 2026-06-10 (full doc in-repo:
`docs/designs/2026-06-10-la-cadena.md`;
wireframe in-repo: `docs/sketches/cadena-wireframe.html`). Diagnosis: the
problem is **coherence, not data** — series are ingested but presented as
inventory, without direction. The thesis is a lens that orders what exists,
NOT a site redesign.

Editorial policy D5 executed (2026-06-10): ideological word-blocklist removed
from AGENTS.md / CLAUDE.md / content-audit; replaced by espina narrativa +
sourced, eurozone-defensible claims; legal-risk terms (corrupto/culpable/
delincuente) kept. Ships as its own PR, separate from feature milestones.

Milestones:
1. **Quick wins `/indicadores`**: IPC general anual (variación de medias
   anuales; ~20 años en BD, `nult` ampliable) como primer chart; subgrupos
   e intermensual plegados; salario medio real (EAES deflactado por IPC
   medio anual); componente reusable `AnnualSeriesChart` con `SourceFootnote`
   obligatorio. Aceptación: el argumento real de pensiones/inflación se puede
   mandar como chart capturable.
2. **Evolución del gasto**: normalización de ministerios elevada a clave de
   serie temporal continua por *política de gasto* (ministerio = anotación);
   crédito presupuestado por año (etiquetado como tal — la ejecución IGAE NO
   está ingerida, sigue en Data Gaps) + deuda viva (stock) en paralelo.
2.5. **Ingesta de ingresos públicos** (añadido tras el assignment del
   2026-06-10): `etl/src/igae/ingresos.py` o AEAT recaudación — desbloquea
   el cruce central (gasto vs ingresos, hueco = déficit → deuda). Hallazgo
   del assignment: la unidad compartible es el **cruce anotado** (2-3 series
   + nota que disuelve la paradoja aparente); La Cadena es el cruce insignia.
   Casos reales recogidos: "264.000 beneficiarios de prestaciones más con
   134.000 parados menos" (necesita SEPE + afiliación, en Data Gaps) y
   "el gobierno gasta X pero recibe X−n" (necesita ingresos, este hito).
3. **La Cadena en home (encima del Atlas) + recibo generativo**: 3 bandas en
   eje de años compartido (rango canónico 2016+); fuente quemada en píxeles —
   **deuda = Eurostat (Maastricht), no BdE** pese al nombre `bde.py`;
   `/api/og` con whitelist `serie={ipc|deuda|gasto|salario_real|cadena}
   &desde&hasta`, 400 en otro caso, caché immutable 24h. Restricción: Satori
   no renderiza recharts → el ChainChart necesita SVG generable en servidor
   (el spike de Observable Plot debe renderizar dentro de `/api/og`).
   v1 sale con las bandas actuales (gasto, deuda, IPC) sin bloquearse en 2.5;
   v2 convierte la banda 1 en gasto+ingresos superpuestos con el déficit
   sombreado cuando los ingresos estén ingeridos.
4. **Audit invertido (4b)**: content:audit *exige* `SourceFootnote` en
   componentes de la cadena (`web/src/components/chain/` + importadores de
   `AnnualSeriesChart`).
5. **Pasada anti-sloppy** de /indicadores, /presupuestos y home según
   DESIGN.md (candidata a /design-review). Separada a propósito.

### Quality audit 2026-07-05

Checks ejecutados en local:

- Web: `npm run ui:audit`, `npm run content:audit`, `npm test`.
- ETL: `PYTHONPATH=src python -m pytest tests/`.

Hallazgos:

- Las rutas públicas y navegación pasan los guardrails actuales: no hay sección de nav sin `page.tsx`, las páginas tienen `loading.tsx`, y las explicaciones cubren 22/22 indicadores definidos por ETL.
- La capa ETL está más avanzada que la documentación antigua: Economía ya usa INE ampliado, IPC subgrupos y Eurostat; Distorsión usa resultados electorales curados; Territorio usa atlas, catálogo municipal y geolocalización de receptores.
- `/estado-datos` no etiquetaba ni vigilaba como críticas varias fuentes ya programadas: `ine.ipc_subgrupos`, `ine.bde`, `territorio.atlas`, `territorio.org_geolocation`, `elections.ingest`, `congreso.public_officials` y fotos de cargos públicos.
- README/NEXT aún contenían restos de la política editorial anterior a D5 ("sin editorializar", "neutralidad"), contradictorios con AGENTS.md.

Acciones cerradas en esta pasada:

- `web/src/lib/etl-pipelines.ts` cubre las etiquetas de todos esos pipelines programados y añade frescura crítica para Economía ampliada, IPC subgrupos, deuda, atlas territorial, geolocalización de receptores y resultados electorales.
- `web/src/lib/etl-pipelines.test.ts` fija esa cobertura para evitar regresiones.
- README/NEXT quedan alineados con D5: tesis explícita, fuente oficial pegada a cada cifra y términos de riesgo legal controlados por `content:audit`.

Antes de codificar (assignment): escribir el mensaje exacto que habría
ganado la discusión de pensiones/inflación — enlace + chart descritos. Ese
mensaje es el test de aceptación del hito 1.

### Continue BORME / CNMC expansion (background)

BORME company directors and CNMC lobbying links continue to accumulate in weekly CI. No active dev work needed — data grows organically. Surface is already built (`/organizaciones/[id]` shows both when linked).

### ✅ DONE: Surface judicial data on party pages

`/partidos/[id]` already calls `getPartyJudicialCases()` and renders a "Casos judiciales"
tab (conditional on data) + `EntityTrail` with `EntityTrailSkeleton` fallback. Done.

---

## Open Questions

1. **Declaration PDF format diversity:** ✅ Resolved — OCR pipeline (`easyocr`) handles format diversity; OpenData pipeline covers machine-readable cases.
2. **Supabase Free storage:** ✅ Audited during Phase B. OCR stores extracted text (not PDFs). Within limits.
3. **Economic explanations authorship:** Reviewed by GPT-5.5. `content:audit` checks indicator explanation coverage and legal-risk terms; D5 replaced neutrality with explicit thesis + source-backed defensibility.
4. **Phase C performance:** ✅ Resolved — `v_entity_summary` materialized view implemented. Cold starts handled with loading skeletons.
5. **Aviso de hidratación React #418:** 🟡 Anotado, no cerrado (decisión del 20-09-2026). Se corrigieron tres desajustes reales del marcado; el aviso residual aparece con el árbol servido y el hidratado idénticos y encaja con [react/react#37584](https://github.com/react/react/issues/37584), sin corrección publicada. Impacto comprobado: ninguno. Medición y opciones descartadas en [`docs/operations/2026-09-20-hidratacion.md`](docs/operations/2026-09-20-hidratacion.md); repetir el barrido al actualizar React o Next.

---

## CI Status Notes

- **Web CI** (`npm test`, `lint`, `ui:audit`, `content:audit`, `build`): ✅ Passing on push/PR to main
- **ETL check** (`pytest`, `--dry-run`): ✅ Passing on push/PR to main
- **ETL daily** (diputados, asistencia, INE base, contratos, BDNS, territorio, geolocalización, fotos, BORME, OCR, search): 04:00 UTC on the VPS runner
- **ETL weekly** (cods, declaraciones, iniciativas, gobierno, responsables, cargos públicos, presupuestos, UE, senado, OCR, BORME, lobbying, OpenData, judicial, INE ampliado, IPC subgrupos, deuda Eurostat, elecciones, search): Mondays 06:00 UTC on the VPS runner
- **Critical backup**: 02:30 UTC daily, encrypted, 30-day artifact retention
- **Auth health**: 03:15 UTC daily, read-only
- **Data freshness** (`/api/data-health`, 37 critical sources): every 6 hours; a delayed or failed
  source fails the workflow.
- All production database writers share one concurrency group.
- Home and `/estado-datos` report critical-source delay separately from database availability.
- The deploy compares `/api/health`'s `revision` against the pushed SHA, so a build that did not
  actually replace the running one fails the job instead of passing silently.
- One self-hosted runner serves migrations, deploys and every ETL batch, so a long batch queues the
  rest behind it. Don't cancel a batch mid-run to free it: that leaves the pipeline's row stuck in
  `running` until the 8-hour cleanup.

---

## GSTACK REVIEW REPORT (historical — 2026-05-22)

All 6 decisions (D1-D6) implemented. Architecture findings addressed. Test coverage increased.
Performance fixes applied. See git history for details.

<!--
Original plan sequence: A → B → C.
Actual execution: A, B, B.5 foundation, C v1/v2 all shipped in parallel.
Remaining: B.5 population, C UI slice, BORME/lobbying surface, OCR completion.
-->
