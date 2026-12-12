# Timor-Leste GeoKit — Proposed Architecture

*Status: **PROPOSAL, revised 2026-12-11 with the owner's decisions** (see [GEOKIT_MIGRATION_PLAN.md §0](GEOKIT_MIGRATION_PLAN.md#0-decisions-record)). Implementation not started.*
*Inputs: [GEOKIT_TECHNICAL_AUDIT.md](GEOKIT_TECHNICAL_AUDIT.md), [GEOKIT_DATA_INVENTORY.md](GEOKIT_DATA_INVENTORY.md).*

> **Decisions that shape this document:** new `timor-geokit` repository · HDX COD-AB v01 is the source of record for levels 1–3; legacy files are kept for history and old codes only · Atauro stays an administrative post of Dili until an official boundary exists · **aldeia points are not imported** (the aldeia level is configured but empty) · **no name corrections**: source spellings are stored verbatim · existing consumers hold no FKs to `timor_geodata`, so there is no ID-crosswalk machinery · distribution via **git tags only** · raw data **committed to Git** (no LFS) · hosting on **DigitalOcean** · code license still undecided.

## 1. Goals and design principles

GeoKit is a **reference geography service and library** for Timor-Leste: administrative units, their hierarchy, boundaries, names, codes and provenance, exposed both as a reusable Django package and as a REST API.

Principles that follow from the audit:

1. **Truth is versioned and attributed.** Every geometry, name and code row points to the dataset release it came from. Nothing is "just there".
2. **Never invent.** No synthesized boundaries, machine-translated names or guessed codes. Missing data stays visibly missing (null plus status), never filled.
3. **Time-aware.** Units are created, renamed, split, merged and re-parented (Atauro 2022, Decree-Law 16/2017, the reported ~2024 posts). The model represents validity periods and change events.
4. **Hierarchy is data, not code.** Levels are configurable rows, not four hard-coded tables.
5. **Points are not polygons.** Containment queries use only polygon boundaries. Reference points (aldeia locations, centroids) are a separate, explicitly approximate concept.
6. **Imports are boring.** They are staged, validated, diffed, applied atomically, idempotent and loud on failure.
7. **Reusable first.** Core apps ship as an installable package. The deployable service is a thin project around them.

## 2. Model options evaluated

### Option A — single normalized `Location` / `AdministrativeUnit` table with a self-referencing parent

| Advantages | Disadvantages |
|---|---|
| One table for search, reverse geocoding, hierarchy and export. Cross-level queries need no UNIONs | Level-specific rules ("a suco's parent must be a post") need constraints or triggers instead of FK types |
| Levels can be added or renamed (e.g. a special-region type, a future level) without migrations | Less self-documenting Python API (`unit.level == ...`) |
| History, names, codes and provenance attach once, generically | Risk of a "god table" if level-specific attributes accumulate |
| Natural fit for P-codes (`TLS.001.001.001`) and tree queries | |

### Option B — separate `Municipality`, `AdministrativePost`, `Suco`, `Aldeia` models

| Advantages | Disadvantages |
|---|---|
| Explicit, typed FKs (`Suco.administrative_post`). Simple for beginners | Four copies of names, codes, history, geometry and provenance logic, as on `tls_adm` today |
| Per-level fields are easy to add | Search, reverse geocoding and "units of any level by code" need UNIONs across four tables |
| | A structural change (Atauro moving levels, RAEOA status, a new level) means a schema migration |
| | Hard to represent a unit that changes type or level over time |

### Option C — hybrid (**recommended**)

One normalized `AdministrativeUnit` table plus configurable `AdministrativeLevel` rows. Names, codes, boundaries, reference points and history live in **satellite tables**. Thin **proxy models** (`Municipality`, `AdministrativePost`, `Suco`, `Aldeia`) give each level its own managers, admin and API, and integrity is enforced in the database.

Why C:

- It keeps A's single query surface. Reverse geocoding is one indexed `ST_Covers` over one table.
- It keeps B's ergonomics: `Suco.objects.filter(parent=post)` and the `/sucos/` endpoint work as expected.
- Satellite tables let a unit keep its identity (UUID) while its boundary, names, codes or parent change over time.
- Integrity checks (parent depth = child depth − 1; one current boundary per unit) are enforced by DB constraints and a trigger, not by Python alone.

## 3. Repository and project structure

The structure in the brief is a sound *service* layout. GeoKit also has to be **installed into other Django projects**, and an `apps/` folder inside a project is awkward to pip-install. The proposal therefore separates the **package** (`src/geokit/`) from the **reference deployment** (`config/`).

```
timor-geokit/
├── pyproject.toml              # package metadata + optional deps [api], [ingest], [dev]; uv/pip-tools lock
├── uv.lock                     # (or requirements/*.txt compiled from pyproject)
├── README.md
├── LICENSE                     # code license: UNDECIDED, file added once chosen
├── NOTICE.md                   # data attributions (WHO / OCHA HDX CC BY-IGO, etc.)
├── CHANGELOG.md
├── manage.py
├── Dockerfile                  # multi-stage; GDAL/GEOS/PROJ runtime
├── docker-compose.yml          # postgis + web (+ optional pg_tileserv later)
├── .env.example
├── .pre-commit-config.yaml     # ruff, ruff-format, mypy, check-added-large-files
├── .github/workflows/
│   ├── ci.yml                  # lint, type-check, tests on postgis service container
│   ├── release.yml             # on git tag: build image, attach data exports to GitHub release
│   └── deploy.yml              # push image to DigitalOcean Container Registry, deploy
├── .do/app.yaml                # DigitalOcean App Platform spec (web + release job)
│
├── config/                     # reference deployment project (NOT part of the wheel)
│   ├── settings/
│   │   ├── base.py
│   │   ├── dev.py
│   │   ├── test.py
│   │   └── prod.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── src/geokit/                 # the installable package
│   ├── __init__.py             # __version__
│   ├── conf.py                 # GEOKIT_* settings with defaults (languages, SRIDs, simplification)
│   ├── core/                   # shared, framework-level code
│   │   ├── models.py           # UUIDModel, TimeStampedModel, TemporalModel (valid_from/valid_to)
│   │   ├── languages.py        # BCP-47 codes: tet, pt, id, en
│   │   ├── text.py             # name normalization (unaccent/casefold) used by search
│   │   └── exceptions.py
│   ├── provenance/             # who said so, when, under what license
│   │   ├── models.py           # DataSource, DatasetRelease, ImportRun, ValidationIssue
│   │   ├── admin.py
│   │   └── migrations/
│   ├── geography/              # the domain
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── levels.py       # AdministrativeLevel, UnitType
│   │   │   ├── units.py        # AdministrativeUnit + proxies (Municipality, …)
│   │   │   ├── names.py        # UnitName
│   │   │   ├── codes.py        # CodeScheme, UnitCode
│   │   │   ├── spatial.py      # Boundary, ReferencePoint
│   │   │   └── history.py      # UnitParentHistory, ChangeEvent, ChangeEventUnit
│   │   ├── selectors/          # read-side queries (no side effects)
│   │   │   ├── hierarchy.py    # ancestors, children, subtree
│   │   │   ├── search.py       # trigram + unaccent name search
│   │   │   └── spatial.py      # locate (point-in-polygon), nearest reference point
│   │   ├── services/           # write-side domain operations (transactional)
│   │   │   ├── lifecycle.py    # create/retire/rename/re-parent with history
│   │   │   └── geocoding.py    # reverse-geocode composition (uses selectors)
│   │   ├── admin.py            # GISModelAdmin, read-mostly
│   │   ├── migrations/
│   │   └── tests/
│   ├── ingest/                 # data pipelines
│   │   ├── sources/            # one adapter per source format
│   │   │   ├── base.py         # SourceAdapter protocol → canonical records
│   │   │   ├── hdx_codab.py    # tls_admin{1..3}.shp (adm{N}_pcode/_name/_srcid)
│   │   │   └── legacy_timor_geodata.py   # District/Subdistrict/Suco shapefiles (codes + history)
│   │   │                       # (no point-layer adapter in v1: aldeia points are excluded)
│   │   ├── validators/         # geometry.py, hierarchy.py, codes.py, names.py, coverage.py
│   │   ├── pipeline.py         # fetch → stage → validate → diff → apply
│   │   ├── manifests.py        # read data/sources/*.yaml, verify sha256
│   │   ├── reports.py          # Markdown/JSON run reports
│   │   ├── management/commands/
│   │   │   ├── geokit_fetch.py
│   │   │   ├── geokit_import.py     # --plan (default) | --apply
│   │   │   ├── geokit_validate.py
│   │   │   └── geokit_export.py     # GeoJSON / GeoPackage / CSV
│   │   └── tests/fixtures/     # tiny synthetic layers (not real boundaries)
│   ├── api/
│   │   ├── urls.py             # mounts v1
│   │   └── v1/
│   │       ├── serializers/    # units.py, boundaries.py (GeoJSON), geocoding.py, provenance.py
│   │       ├── views/          # viewsets + function views for locate/reverse
│   │       ├── filters.py      # django-filter FilterSets
│   │       ├── pagination.py
│   │       ├── urls.py
│   │       └── tests/
│   (no compat app: current consumers hold no FKs to timor_geodata; a migration guide suffices)
│
├── data/
│   ├── sources/                # COMMITTED manifests, one per release
│   │   ├── hdx-codab-tls-v01.yaml        # url, sha256, license, retrieved_at, publisher, caveats
│   │   └── legacy-timor-geodata-2023.yaml
│   ├── raw/                    # COMMITTED to Git (plain, no LFS); immutable, never edited in place
│   │   ├── hdx-codab-tls-v01/            # tls_admin_boundaries.shp.zip (~6 MB)
│   │   └── legacy-timor-geodata-2023/    # District/Subdistrict/Suco (+ Aldeia archived, not imported)
│   ├── staging/                # gitignored; scratch
│   └── exports/                # gitignored; build outputs (attached to tagged GitHub releases)
│
├── docs/
│   ├── GEOKIT_*.md             # this audit set
│   ├── adr/                    # Architecture Decision Records (0001-hybrid-model.md, …)
│   ├── data/                   # per-source notes, licensing, known issues
│   └── api/                    # generated OpenAPI snapshot + usage guide
├── scripts/
│   └── audit/                  # reproducible inspection scripts (GeoPandas)
└── tests/
    ├── integration/            # full pipeline against PostGIS with fixture data
    └── contract/               # OpenAPI schema snapshot, golden lookups on real data
```

### Purpose of each major part

| Path | Responsibility |
|---|---|
| `config/` | A deployable reference project: settings per environment, URL routing, ASGI/WSGI. Other projects can ignore it |
| `src/geokit/core` | Base abstract models (UUID PK, timestamps, temporal validity), language registry and text normalization. No domain logic |
| `src/geokit/provenance` | Sources, releases (version, publication date, checksum, license), import runs and validation issues. Kept separate so every other app can reference it without circular imports |
| `src/geokit/geography` | The domain: levels, units, names, codes, boundaries, reference points, history. `selectors/` = queries, `services/` = state changes. Admin is read-mostly: edits go through import or services so history stays intact |
| `src/geokit/ingest` | Everything that turns external files into canonical records. Adapters isolate source quirks (field names, encodings). Validators are pure functions that produce `ValidationIssue`s. The pipeline owns transactions |
| `src/geokit/api` | DRF API, versioned by URL (`/api/v1/`). Serializers never contain business logic; views call selectors and services |
| `data/sources` | Committed, human-reviewable manifests: the auditable record of *what* was imported |
| `data/raw` | The exact source files, committed. The manifest's sha256 values verify they were never altered. A new source version is a new folder, never an overwrite |
| `docs/adr` | Records decisions such as "why hybrid" and "why HDX v01 first" |
| `scripts/audit` | The GIS inspection scripts used for this audit, re-runnable on new releases |
| `tests/` | Cross-app integration and contract tests. Unit tests live next to each app |

**Packaging:** one distribution named `timor-geokit` (import name `geokit`), released **by git tag only** (no PyPI or private index). Consumers pin a tag: `pip install "timor-geokit[api] @ git+https://github.com/<org>/timor-geokit.git@v0.1.0"`. The base install pulls in Django and PostGIS support only. Extras: `[api]` adds DRF, drf-gis and drf-spectacular; `[ingest]` adds pyogrio and PyYAML. Raw data stays out of the wheel (`data/` is not a package), so installs stay small.

## 4. Data model

### 4.1 Key decisions

| Topic | Decision |
|---|---|
| Primary keys | UUIDv4 on every table. A unit's UUID is its **stable public identifier** and persists through boundary, name and parent changes. A *new* UUID is issued only when a new unit comes into existence (creation, split or merge), and a `ChangeEvent` links predecessors to successors |
| Levels | `AdministrativeLevel` rows (`depth` 0–4: country, municipality, administrative_post, suco, aldeia) with multilingual labels and an `expected_geometry` hint. A **`UnitType`** (e.g. `municipality`, `special_administrative_region`) is separate from level, so RAEOA can sit at depth 1 without becoming a different level |
| Hierarchy | `parent` FK (current parent, denormalized for speed) **plus** `UnitParentHistory` with validity ranges (authoritative over time). `path` = materialized ancestry string of UUIDs (`/u0/u1/u2/`) with a `text_pattern_ops` index for fast subtree queries. The service layer maintains it |
| Geometry | `Boundary.geom`: `MultiPolygon`, SRID 4326, always multi (fixes the split-suco problem). `geom_simplified`: topology-preserving simplification produced at release build time (a shared-arc tool such as mapshaper or TopoJSON, so neighbouring units do not gap). Metric values (`area_km2`) are computed geodesically (`geom::geography`), because TL spans UTM zones 51 and 52 |
| Points | `ReferencePoint` (`Point`, 4326) with `kind` = `settlement` (aldeia location), `centroid`, `seat` (administrative seat), `label`. Never used for containment. **Table exists in v1 but holds no aldeia data** (aldeia points excluded by decision) |
| Names | `UnitName` rows: language (`tet`, `pt`, `id`, `en`, or `und` when the source language is unknown), `name`, `name_normalized` (unaccented, casefolded, for search), `kind` (`official`, `alternate`, `historical`, `source_variant`), `is_preferred`, validity range, `release` FK. A partial unique index allows one preferred name per (unit, language) for the current period. **No corrections in v1:** the HDX spelling is the preferred name *verbatim* (including apparent typos such as `Rrailaco Leten`). Differing legacy spellings are stored as `source_variant` rows, so search finds both. Conflicts are listed in the import report and are never resolved by GeoKit |
| Codes | `CodeScheme` rows (`hdx_pcode`, `who_srcid`, `legacy_suco_code`, and later official government codes) with authority, `is_official` flag and URL. `UnitCode` rows: (scheme, value, unit, validity, release). Unique (scheme, value) for the current period. **No official government code is recorded until a primary source supplies one** |
| Provenance | `DataSource` (publisher, homepage, license) → `DatasetRelease` (version label, publication date, retrieved_at, sha256 manifest, caveats text, status) → referenced by every Boundary, UnitName, UnitCode, ReferencePoint and ParentHistory row |
| Validation status | `validation_status` on Unit, Boundary, Name and ReferencePoint: `unverified` · `source_asserted` (taken as published) · `validated` (passed GeoKit QA) · `officially_confirmed` (matched to a primary legal source) · `disputed` · `superseded`. Defaults are conservative: HDX data starts as `source_asserted` |
| History | Temporal tables (`valid_from` / `valid_to`, half-open ranges, `valid_to IS NULL` = current) on Boundary, UnitName, UnitCode and UnitParentHistory; `ChangeEvent` + `ChangeEventUnit` for creation, abolition, split, merge, rename, re-parent and reclassification, with `effective_date` and `legal_reference` (e.g. "Decree-Law 16/2017"). Admin edit audit via `django-simple-history` on core tables (who changed what) |
| Timestamps | `created_at` / `updated_at` on every table (from `core.TimeStampedModel`) |

### 4.2 Entity-relationship diagram

```mermaid
erDiagram
    DATA_SOURCE ||--o{ DATASET_RELEASE : publishes
    DATASET_RELEASE ||--o{ IMPORT_RUN : "imported by"
    IMPORT_RUN ||--o{ VALIDATION_ISSUE : reports

    ADMINISTRATIVE_LEVEL ||--o{ ADMINISTRATIVE_UNIT : classifies
    UNIT_TYPE ||--o{ ADMINISTRATIVE_UNIT : types
    ADMINISTRATIVE_UNIT ||--o{ ADMINISTRATIVE_UNIT : "parent (current)"
    ADMINISTRATIVE_UNIT ||--o{ UNIT_PARENT_HISTORY : "child in"
    ADMINISTRATIVE_UNIT ||--o{ UNIT_PARENT_HISTORY : "parent in"
    ADMINISTRATIVE_UNIT ||--o{ UNIT_NAME : "is named"
    ADMINISTRATIVE_UNIT ||--o{ UNIT_CODE : "is coded"
    CODE_SCHEME ||--o{ UNIT_CODE : defines
    ADMINISTRATIVE_UNIT ||--o{ BOUNDARY : "is bounded by"
    ADMINISTRATIVE_UNIT ||--o{ REFERENCE_POINT : "is located at"
    CHANGE_EVENT ||--|{ CHANGE_EVENT_UNIT : involves
    ADMINISTRATIVE_UNIT ||--o{ CHANGE_EVENT_UNIT : "participates"
    ADMINISTRATIVE_UNIT ||--o{ VALIDATION_ISSUE : "concerns"

    DATASET_RELEASE ||--o{ BOUNDARY : "source of"
    DATASET_RELEASE ||--o{ UNIT_NAME : "source of"
    DATASET_RELEASE ||--o{ UNIT_CODE : "source of"
    DATASET_RELEASE ||--o{ REFERENCE_POINT : "source of"
    DATASET_RELEASE ||--o{ UNIT_PARENT_HISTORY : "source of"

    DATA_SOURCE {
        uuid id PK
        string key UK "hdx-codab-tls"
        string publisher "WHO via OCHA HDX"
        string homepage_url
        string license_code "CC-BY-IGO"
        string license_url
        text attribution_text
        timestamptz created_at
        timestamptz updated_at
    }
    DATASET_RELEASE {
        uuid id PK
        uuid source_id FK
        string version_label "v01"
        date publication_date
        date reference_date
        timestamptz retrieved_at
        jsonb file_manifest "name, sha256, bytes"
        text caveats
        string status "staged|active|superseded|rejected"
        timestamptz created_at
        timestamptz updated_at
    }
    IMPORT_RUN {
        uuid id PK
        uuid release_id FK
        string mode "plan|apply"
        string status "running|succeeded|failed|rolled_back"
        jsonb summary "created/updated/retired counts"
        string code_version "git sha"
        string started_by
        timestamptz started_at
        timestamptz finished_at
    }
    VALIDATION_ISSUE {
        uuid id PK
        uuid import_run_id FK
        uuid unit_id FK "nullable"
        string rule "geom.overlap, name.duplicate..."
        string severity "error|warning|info"
        text message
        jsonb details
        string resolution "open|accepted|corrected|wontfix"
    }
    ADMINISTRATIVE_LEVEL {
        uuid id PK
        string key UK "suco"
        int depth UK "0..4"
        jsonb labels "tet, pt, id, en"
        string expected_geometry "polygon|point|none"
    }
    UNIT_TYPE {
        uuid id PK
        string key UK "special_administrative_region"
        uuid level_id FK
        jsonb labels
    }
    ADMINISTRATIVE_UNIT {
        uuid id PK "stable public id"
        uuid level_id FK
        uuid unit_type_id FK
        uuid parent_id FK "current parent, nullable"
        string path "materialized /uuid/uuid/"
        string slug "display handle, not an id"
        date valid_from
        date valid_to "null = current"
        string validation_status
        timestamptz created_at
        timestamptz updated_at
    }
    UNIT_PARENT_HISTORY {
        uuid id PK
        uuid unit_id FK
        uuid parent_id FK
        uuid release_id FK
        date valid_from
        date valid_to
    }
    UNIT_NAME {
        uuid id PK
        uuid unit_id FK
        string language "tet|pt|id|en|und"
        string name
        string name_normalized
        string kind "official|alternate|historical|source_variant"
        bool is_preferred
        uuid release_id FK
        string validation_status
        date valid_from
        date valid_to
    }
    CODE_SCHEME {
        uuid id PK
        string key UK "hdx_pcode"
        string authority
        bool is_official
        string pattern "regex"
    }
    UNIT_CODE {
        uuid id PK
        uuid unit_id FK
        uuid scheme_id FK
        string value
        uuid release_id FK
        date valid_from
        date valid_to
    }
    BOUNDARY {
        uuid id PK
        uuid unit_id FK
        uuid release_id FK
        geometry geom "MultiPolygon 4326"
        geometry geom_simplified "MultiPolygon 4326"
        float area_km2 "geodesic"
        string validation_status
        date valid_from
        date valid_to
        timestamptz created_at
    }
    REFERENCE_POINT {
        uuid id PK
        uuid unit_id FK
        uuid release_id FK
        geometry location "Point 4326"
        string kind "settlement|centroid|seat|label"
        string validation_status
        date valid_from
        date valid_to
    }
    CHANGE_EVENT {
        uuid id PK
        string event_type "create|abolish|split|merge|rename|reparent|reclassify"
        date effective_date
        string legal_reference
        string legal_reference_url
        text description
    }
    CHANGE_EVENT_UNIT {
        uuid id PK
        uuid event_id FK
        uuid unit_id FK
        string role "predecessor|successor|subject"
    }
```

### 4.3 Constraints and indexes (PostgreSQL / PostGIS)

| Table | Constraint / index | Purpose |
|---|---|---|
| `boundary` | `GIST (geom)`; partial `GIST (geom) WHERE valid_to IS NULL` | Fast point-in-polygon on current data |
| `boundary` | Partial unique `(unit_id) WHERE valid_to IS NULL` | One current boundary per unit |
| `boundary` | `CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom))`; SRID 4326 and MultiPolygon enforced by the column type `geometry(MultiPolygon,4326)` | Invalid geometry cannot be stored |
| `boundary` | Exclusion constraint `EXCLUDE USING gist (unit_id WITH =, daterange(valid_from, valid_to) WITH &&)` (needs `btree_gist`) | No overlapping validity periods |
| `reference_point` | `GIST (location)` | Nearest-point queries (`<->` KNN) |
| `administrative_unit` | `btree (level_id, valid_to)`; `btree (path text_pattern_ops)`; `btree (parent_id)` | Listing by level and subtree queries |
| `administrative_unit` | Trigger: `parent.level.depth = level.depth - 1`; parent required for depth > 0 and forbidden at depth 0; `unit_type.level = level`; sets `path` and rewrites it for the subtree on re-parenting | Hierarchy integrity across levels; `path` is maintained by the database, not the service layer |
| `administrative_level` | Trigger: `depth` cannot change while units use the level | Keeps the depth rule true for existing rows |
| `unit_code` | Partial unique `(scheme_id, value) WHERE valid_to IS NULL`; partial unique `(unit_id, scheme_id) WHERE valid_to IS NULL` | A code resolves to one current unit; a unit has one current code per scheme |
| `unit_name` | `GIN (name_normalized gin_trgm_ops)` (needs `pg_trgm`, `unaccent`) | Fuzzy, accent-insensitive search |
| `unit_name` | Partial unique `(unit_id, language) WHERE is_preferred AND valid_to IS NULL` | One preferred name per language |
| `unit_parent_history` | Exclusion constraint on `(unit_id, daterange)` | One parent at a time |

Every temporal table also has `CHECK (valid_to > valid_from)` when both are set. `valid_from IS NULL` means the start is unknown.

Extensions: `postgis`, `pg_trgm`, `unaccent`, `btree_gist`. Created with `IF NOT EXISTS` by `geokit_core` migration 0001; never dropped on reverse.

*As built in Phase 2 (2026-12-12): migrations `geokit_core.0001`, `geokit_provenance.0001–0002`, `geokit_geography.0001–0003`.*

### 4.4 Example: how current data maps

| Source | Becomes |
|---|---|
| HDX `tls_admin3` row `TLS.001.001.001`, `Ainaro`, `TL010101`, MultiPolygon | `AdministrativeUnit` (level=suco, parent=post `TLS.001.001`) + `Boundary` (release=HDX v01, `source_asserted`) + `UnitName(lang='pt', kind='official', name='Ainaro')` + `UnitCode(hdx_pcode, 'TLS.001.001.001')` + `UnitCode(who_srcid, 'TL010101')` |
| Legacy `Suco.shp` `SUCOCODE=10101` (2 rows if multi-part) | Matched to the same unit through `who_srcid` ↔ `legacy_suco_code` (verified 1:1 for all 442). Adds `UnitCode(legacy_suco_code, '10101')`. The legacy geometry (parts dissolved into one MultiPolygon) is stored as a **historical** Boundary (`validation_status='superseded'`, closed validity), never as the current one |
| HDX name `Rrailaco Leten` vs legacy `Railaco Leten` | Preferred name = `Rrailaco Leten` (HDX, verbatim). Legacy `Railaco Leten` = `UnitName(kind='source_variant')`. Both are searchable; the conflict appears in the import report as an `info` issue. **GeoKit does not decide which is right** |
| Legacy `Aldeia.shp` | **Not imported.** Archived in `data/raw/legacy-timor-geodata-2023/` for the record only. The `aldeia` level exists with zero units |
| Atauro 2022 | **Not modelled yet.** Atauro remains an administrative post of Dili (as in HDX v01), and the HDX caveat about Atauro is exposed via `/releases/`. The change will be recorded (`ChangeEvent` + legal reference + new boundary release) when an official boundary dataset is available |

## 5. Services and query semantics

| Capability | Implementation | Semantics |
|---|---|---|
| Hierarchy | `selectors.hierarchy.ancestors(unit)`, `children(unit, at=date)` | Uses `parent`/`path` for current data and `UnitParentHistory` for `?at=YYYY-MM-DD` |
| Search | `selectors.search.search(q, level=None, lang=None)` | `unaccent(lower(q))` trigram similarity plus prefix match on `name_normalized`, ranked by similarity, then level depth. Returns the matched name and its language |
| Point-in-polygon (locate) | `selectors.spatial.locate(lon, lat, at=None)` | `ST_Covers(geom, point)` on current boundaries, all polygon levels, ordered by depth. `ST_Covers` (not `ST_Contains`) so points exactly on a boundary are not lost. Ties on shared edges are reported, not hidden |
| Off-shore / gap points | Same selector | If no polygon covers the point, return `match_type: "nearest"` with distance (geodesic) to the nearest boundary, up to a configurable limit (e.g. 2 km). Otherwise return an empty result |
| Reverse geocoding | `services.geocoding.reverse(lon, lat)` | Composes `locate` results into municipality → post → suco plus a formatted address. **Resolves to suco, the deepest level with polygons.** `aldeia` is always `null` with a `limits` note. (The nearest-settlement lookup is designed but disabled until an aldeia source is approved) |
| GeoJSON | DRF-GIS `GeoFeatureModelSerializer` | RFC 7946: lon/lat order, WGS 84, `application/geo+json` |
| Exports | `geokit_export` | GeoJSON, GeoPackage and CSV per level and release, with attribution embedded |

## 6. API architecture

### 6.1 Stack

| Concern | Choice | Rationale |
|---|---|---|
| Framework | **Django REST Framework** | Mature; first-class GeoDjango ecosystem; the team already uses Django |
| GIS serialization | **djangorestframework-gis** (`GeoFeatureModelSerializer`, `GeometryField`, `InBBoxFilter`, `DistanceToPointFilter`) | Produces RFC 7946 FeatureCollections and integrates with django-filter |
| Filtering | django-filter | Declarative query parameters |
| Docs | **drf-spectacular** → OpenAPI 3.1, Swagger UI / Redoc at `/api/docs/` | Schema snapshot is tested in CI |
| Large geometry | `?geometry=none|simplified|full` (default `none` for lists, `simplified` for single-boundary GeoJSON) | Full suco layer = 214k vertices |
| Caching | `ETag` = active release id + query hash; `Cache-Control: public, max-age` | Data changes only on release |
| Future mapping | Vector tiles via `ST_AsMVT` endpoint or pg_tileserv/Martin sidecar | Planned, not in v1 |

Alternatives considered: GraphQL (Strawberry/Graphene) adds little for a tree-and-lookup API; django-ninja is lighter but has a weaker GIS ecosystem. Both can be revisited later.

### 6.2 Endpoints (`/api/v1/`)

| Method & path | Purpose |
|---|---|
| `GET /levels/` | Configured levels and unit types |
| `GET /units/` | Any unit. Filters: `level`, `parent`, `code`, `scheme`, `at`, `status`, `bbox`, `geometry` |
| `GET /units/{uuid}/` | Unit detail (names, codes, parent, provenance) |
| `GET /units/by-code/{scheme}/{value}/` | Resolve a code (e.g. `hdx_pcode/TLS.001.001.001`) |
| `GET /units/{uuid}/hierarchy/` | Ancestors and direct children |
| `GET /units/{uuid}/boundary/` | GeoJSON Feature (`?geometry=simplified|full`) |
| `GET /units/{uuid}/history/` | Change events, names, parents and boundaries over time |
| `GET /municipalities/` · `GET /municipalities/{uuid}/` | Level alias (proxy model) |
| `GET /administrative-posts/?municipality={uuid}` | Posts, optionally filtered |
| `GET /administrative-posts/{uuid}/sucos/` | Sucos in a post |
| `GET /sucos/{uuid}/aldeias/` | Aldeias in a suco. **In v1 it returns an empty list with a `notice`**: the route is fixed now so clients don't break when aldeia data arrives |
| `GET /boundaries/?level=suco&parent={uuid}` | FeatureCollection (paginated; `geometry=simplified` default) |
| `GET /search/?q=maubise&level=suco&lang=pt` | Name search |
| `GET /locate/?lat=-8.9926&lon=125.5089` | Point-in-polygon: all covering units |
| `GET /reverse-geocode/?lat=-8.9926&lon=125.5089` | Address-like composition down to suco |
| `GET /releases/` · `GET /releases/{uuid}/` | Provenance, license, caveats |
| `GET /schema/` · `GET /docs/` | OpenAPI |

Conventions: UUIDs in URLs; `Accept-Language` or `?lang=` picks `display_name`, falling back in the order requested language → `pt` → any; RFC 9457 problem+json errors; read-only and anonymous by default; throttled; `X-GeoKit-Release` response header.

### 6.3 Example responses

*Values below come from HDX COD-AB v01 and the audited files. **UUIDs are illustrative placeholders**. Tetun, Indonesian and English names are `null` because no audited source supplies them. The `attribution` field is mandatory: CC BY-IGO requires attribution as a condition of using the HDX data, whatever code license is chosen.*

**`GET /api/v1/municipalities/`**

```json
{
  "count": 13,
  "next": null,
  "previous": null,
  "release": {"id": "6f1c…", "source": "hdx-codab-tls", "version": "v01"},
  "results": [
    {
      "id": "3b7e2a10-0000-4000-8000-000000000001",
      "level": "municipality",
      "unit_type": "municipality",
      "display_name": "Ainaro",
      "codes": {"hdx_pcode": "TLS.001", "who_srcid": "TL01"},
      "parent": {"id": "…", "display_name": "Timor-Leste"},
      "validation_status": "source_asserted",
      "url": "https://geokit.example/api/v1/municipalities/3b7e2a10-0000-4000-8000-000000000001/"
    }
  ]
}
```

**`GET /api/v1/municipalities/{id}/`**

```json
{
  "id": "3b7e2a10-0000-4000-8000-000000000001",
  "level": "municipality",
  "unit_type": "municipality",
  "display_name": "Ainaro",
  "names": [
    {"language": "pt", "name": "Ainaro", "kind": "official", "is_preferred": true, "source_release": "hdx-codab-tls@v01"}
  ],
  "names_by_language": {"tet": null, "pt": "Ainaro", "id": null, "en": null},
  "codes": [
    {"scheme": "hdx_pcode", "value": "TLS.001", "is_official": false},
    {"scheme": "who_srcid", "value": "TL01", "is_official": false},
    {"scheme": "legacy_district_code", "value": "1", "is_official": false}
  ],
  "parent": {"id": "…", "display_name": "Timor-Leste", "level": "country"},
  "children_count": 4,
  "area_km2": 803.03,
  "bbox": [125.42406, -9.22222, 125.72528, -8.75576],
  "valid_from": "2020-09-11",
  "valid_to": null,
  "validation_status": "source_asserted",
  "provenance": {
    "boundary_release": "hdx-codab-tls@v01",
    "license": "CC-BY-IGO",
    "attribution": "Boundaries: WHO, via OCHA HDX (COD-AB Timor-Leste v01)."
  },
  "links": {
    "boundary": "/api/v1/units/3b7e2a10-…/boundary/",
    "hierarchy": "/api/v1/units/3b7e2a10-…/hierarchy/",
    "administrative_posts": "/api/v1/administrative-posts/?municipality=3b7e2a10-…"
  }
}
```

*(`area_km2` above is HDX's `area_sqkm`. GeoKit recomputes it geodesically on import.)*

**`GET /api/v1/administrative-posts/{ainaro_post}/sucos/`** (trimmed)

```json
{
  "count": 7,
  "results": [
    {"id": "…", "display_name": "Ainaro",     "codes": {"hdx_pcode": "TLS.001.001.001", "legacy_suco_code": "10101"}},
    {"id": "…", "display_name": "Suro-Craik", "codes": {"hdx_pcode": "TLS.001.001.002", "legacy_suco_code": "10102"},
     "name_variants": [{"name": "Suro-Craic", "source": "legacy-timor-geodata"}]},
    {"id": "…", "display_name": "Soro",       "codes": {"hdx_pcode": "TLS.001.001.003", "legacy_suco_code": "10103"}}
  ]
}
```

**`GET /api/v1/sucos/{ainaro_suco}/aldeias/`**

```json
{
  "count": 0,
  "notice": "No aldeia data is published yet. No source with documented provenance and license is available. This endpoint will return data once one is approved.",
  "results": []
}
```

**`GET /api/v1/search/?q=maubise`**

```json
{
  "query": "maubise",
  "results": [
    {"id": "…", "level": "administrative_post", "display_name": "Maubisse", "matched_name": "Maubisse",
     "matched_language": "pt", "score": 0.78, "hierarchy": ["Timor-Leste", "Ainaro", "Maubisse"]},
    {"id": "…", "level": "suco", "display_name": "Maubisse", "matched_name": "Maubisse",
     "matched_language": "pt", "score": 0.78, "hierarchy": ["Timor-Leste", "Ainaro", "Maubisse", "Maubisse"]}
  ]
}
```

*(Illustrative. Score values depend on the trigram configuration.)*

**`GET /api/v1/locate/?lat=-8.5536&lon=125.5786`**

```json
{
  "point": {"type": "Point", "coordinates": [125.5786, -8.5536]},
  "match_type": "covers",
  "units": [
    {"level": "municipality",        "id": "…", "display_name": "Dili",      "codes": {"hdx_pcode": "TLS.006"}},
    {"level": "administrative_post", "id": "…", "display_name": "Vera Cruz", "codes": {"hdx_pcode": "TLS.006.001"}},
    {"level": "suco",                "id": "…", "display_name": "Colmera",   "codes": {"hdx_pcode": "TLS.006.001.005"}}
  ],
  "release": "hdx-codab-tls@v01"
}
```

**`GET /api/v1/reverse-geocode/?lat=-8.9926&lon=125.5089`**

```json
{
  "point": {"type": "Point", "coordinates": [125.5089, -8.9926]},
  "formatted": "Suco Ainaro, Posto Administrativo Ainaro, Município Ainaro, Timor-Leste",
  "components": {
    "municipality": {"id": "…", "name": "Ainaro"},
    "administrative_post": {"id": "…", "name": "Ainaro"},
    "suco": {"id": "…", "name": "Ainaro", "hdx_pcode": "TLS.001.001.001"},
    "aldeia": null
  },
  "limits": ["Resolution stops at suco: aldeia data is not available.",
             "Admin-3 (suco) data is 'for information only' per the source (HDX COD-AB caveat)."],
  "attribution": "Boundaries: WHO, via OCHA HDX (COD-AB v01, CC BY-IGO)."
}
```

**`GET /api/v1/units/{suco}/boundary/?geometry=simplified`**

```json
{
  "type": "Feature",
  "id": "…",
  "geometry": {"type": "MultiPolygon", "coordinates": [[[[125.50, -8.97], "…"]]]},
  "properties": {
    "level": "suco",
    "name": "Ainaro",
    "hdx_pcode": "TLS.001.001.001",
    "geometry_variant": "simplified",
    "release": "hdx-codab-tls@v01",
    "license": "CC-BY-IGO",
    "valid_from": "2020-09-11"
  }
}
```

**`GET /api/v1/units/{suco}/hierarchy/`**

```json
{
  "unit": {"id": "…", "level": "suco", "display_name": "Ainaro"},
  "ancestors": [
    {"id": "…", "level": "country", "display_name": "Timor-Leste"},
    {"id": "…", "level": "municipality", "display_name": "Ainaro"},
    {"id": "…", "level": "administrative_post", "display_name": "Ainaro"}
  ],
  "children": {"level": "aldeia", "count": 0},
  "at": "2026-12-11"
}
```

## 7. Engineering standards

| Area | Standard |
|---|---|
| Runtime | Python 3.12+; **Django 5.2 LTS** (support until April 2028); **PostgreSQL 17 + PostGIS 3.5** (check the exact versions DigitalOcean Managed PostgreSQL offers at provisioning and pin the local Docker image to match); GDAL ≥ 3.8; psycopg 3 |
| GeoDjango | `GISModelAdmin`; geometry columns typed and SRID-explicit; geodesic metrics via `geography` casts; no ORM-level geometry operations in loops (push to SQL) |
| Settings | `django-environ` (or pydantic-settings); 12-factor; `.env.example` documents every variable; secrets never committed; `DJANGO_SETTINGS_MODULE=config.settings.<env>` |
| Docker | Multi-stage build on a Debian slim base with `gdal-bin libgdal-dev libgeos libproj`; non-root user; `postgis/postgis:17-3.5` (or later) in compose; healthchecks; migrations run as an explicit job, not on container start |
| Import pipeline | (1) **verify** checks the committed files in `data/raw/<release>/` against the manifest's sha256 values; any mismatch aborts. (`geokit_fetch` exists only to add a *new* release: it downloads into a new folder for review and commit.) (2) **stage** loads raw tables into a `geokit_staging` schema (pyogrio/`ogr2ogr`) with an explicit encoding. (3) **validate** runs rules that produce `ValidationIssue`s; any `error` aborts. (4) **diff** matches by code scheme first, then by geometry overlap at ≥ 0.99 share; reports create/update/retire/conflict. (5) **apply** runs only with `--apply`, takes `pg_advisory_xact_lock`, uses one `transaction.atomic()`, and writes an `ImportRun` record. Identical sha256 already active → no-op (idempotent). Never a bare `except`. Exceptions are chained and logged with context, and the exit code is non-zero |
| Validation rules | `ST_IsValid`, empty, SRID, geometry type, duplicate geometry, overlaps above a tolerance, coverage gaps against the parent, child-within-parent (≥ 99.9 % area), code pattern and prefix consistency, unique codes, null or duplicate names within a parent, encoding sanity (non-Latin script in Latin-only fields), count diff against the previous release |
| Logging | Structured JSON logs (`structlog`); import runs persist summaries; Sentry (optional) for API errors; request IDs |
| Testing | `pytest-django`, `factory_boy`; synthetic fixture geometries for unit tests; integration tests against real PostGIS; **golden tests** on real data (13/65/442 counts; `(125.5786, -8.5536)` → Colmera; `(125.5089, -8.9926)` → Ainaro); OpenAPI schema snapshot; migrations check (`makemigrations --check`); coverage ≥ 85 % on `geography`, `ingest` and `api` |
| API docs | drf-spectacular, generated in CI, committed snapshot diffed in PRs |
| Security | Read-only public API; admin behind SSO/2FA; DRF throttling; CORS allow-list; `SECURE_*` settings in prod; dependency audit (`pip-audit`), Dependabot; upload/import never exposed over HTTP |
| Performance | GiST indexes; `geom_simplified` for lists and maps; `ST_Subdivide`d helper table for PIP if p95 latency exceeds the target; HTTP caching keyed by release; target p95 < 50 ms for `/locate/` |
| CI/CD | GitHub Actions: ruff + format + mypy (django-stubs) → tests on `postgis/postgis` service → schema snapshot → (on tag `vX.Y.Z`) build the container image, attach data exports and the validation report to the GitHub release, push the image to DigitalOcean Container Registry, deploy. Data releases are separate PRs that add `data/raw/<release>/` + `data/sources/<release>.yaml` and include the generated validation report |
| Docs | ADRs for each significant decision; `NOTICE.md` maintained with every source added |
| Licensing | Code license **undecided**: no LICENSE file until chosen (until then the code is "all rights reserved" by default, which blocks third-party reuse). Data: CC BY-IGO attribution in `NOTICE.md`, API responses and every export. This is a requirement, not an option |

## 8. Deployment (DigitalOcean)

| Component | Proposal |
|---|---|
| Database | **DigitalOcean Managed PostgreSQL** (version per §7). Enable `postgis`, `pg_trgm`, `unaccent` and `btree_gist` with `CREATE EXTENSION` (supported on managed clusters; confirm `btree_gist` availability at provisioning, otherwise replace the exclusion constraints with trigger checks). Daily backups + point-in-time recovery come with the managed service. Trusted sources restricted to the app |
| Application | **App Platform** running the Docker image (GDAL included): a `web` service (gunicorn) plus a `release` pre-deploy job running `migrate`. Imports are run manually as one-off jobs (`geokit_import --plan`, then `--apply`), never automatically on deploy. A Droplet with docker-compose is the cheaper alternative if App Platform limits get in the way |
| Images | DigitalOcean Container Registry, tagged with the git tag (`v0.1.0`), so rollback = redeploy the previous tag |
| Static / exports | Static files via WhiteNoise. Data exports attached to GitHub releases (optionally mirrored to DigitalOcean Spaces + CDN) |
| Secrets | App Platform encrypted environment variables. `.env.example` lists them |
| Environments | `staging` and `production` apps on separate databases. Every data release is applied to staging first and its plan report reviewed |
