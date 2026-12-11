# Timor-Leste GeoKit — Migration Plan

*Status: **PROPOSAL, revised 2026-12-11 with the owner's decisions (§0)**. No step below has been executed.*
*Depends on: [GEOKIT_ARCHITECTURE.md](GEOKIT_ARCHITECTURE.md). Evidence: [GEOKIT_TECHNICAL_AUDIT.md](GEOKIT_TECHNICAL_AUDIT.md), [GEOKIT_DATA_INVENTORY.md](GEOKIT_DATA_INVENTORY.md).*

## 0. Decisions record

| # | Question | Decision (2026-12-11) | Consequence in this plan |
|---|---|---|---|
| Q1 | New repo or branch? | **New `timor-geokit` repository** | `timor_geodata` is tagged and left as-is; GeoKit starts with fresh history |
| Q2 | Source of record | **HDX COD-AB v01** for municipalities, posts and sucos. Legacy files for history and old codes only | Legacy geometry stored as superseded history; legacy codes as extra code schemes |
| Q3 | Atauro | **Wait for an official boundary** | Atauro stays a post of Dili; HDX caveat surfaced via the API; no `ChangeEvent` yet |
| Q4 | Aldeia points | **Leave out** | No aldeia units in v1; `Aldeia.shp` archived only; reverse geocoding stops at suco |
| Q5 | Name corrections | **"No evidence"**, read as: no approver and no evidence source | No corrections register. HDX names stored verbatim as preferred; legacy spellings kept as variants; conflicts only reported. *To confirm (see §9)* |
| Q6 | Consumers | Some projects use `timor_geodata`, **none hold FKs** to its models | No compat app, no ID crosswalk. A short consumer migration guide instead |
| Q7 | License | **Unknown** | No LICENSE file until decided. CC BY-IGO attribution is implemented anyway (required by the data license) |
| Q8 | Distribution | **Git tags only** | `pip install git+…@vX.Y.Z`; GitHub releases carry exports |
| Q9 | Platform | **DigitalOcean**; Django 5.2 LTS / PostgreSQL 17 / PostGIS 3.5 not objected to | Managed PostgreSQL + App Platform (architecture §8). Versions are checked against DigitalOcean's offering at provisioning |
| Q10 | Raw data storage | **Git** (plain, no LFS) | `data/raw/` committed (~16 MB total today; GitHub's per-file limit is 100 MB) |

## 1. Strategy in one paragraph

Build GeoKit as a **new repository and a new set of Django apps**, not on top of the legacy app. New app labels (`geokit_geography`, `geokit_provenance`, …) get a fresh migration history, so **legacy tables (`timor_geodata_*`) are never altered or dropped** by GeoKit. Data enters only through the new pipeline, in plan mode first, from checksummed raw files committed to the repo. Current consumers hold no foreign keys to the legacy models, so they can switch by replacing name-based lookups with GeoKit API or ORM calls, then remove the legacy app on their own schedule. Every phase can be stopped without harming what came before.

## 2. Component disposition

### 2.1 Retain

| Component | How it is retained |
|---|---|
| Bundled shapefiles (`District`, `Subdistrict`, `Suco`) | Copied unchanged into `data/raw/legacy-timor-geodata-2023/` with a sha256 manifest. Used as the **source of legacy codes** (`DISTCODE`/`SUBDSTCODE`/`SUCOCODE`), as a historical (superseded) boundary layer, and for regression comparisons |
| `Aldeia.shp` | Archived in the same folder **for the record only. Not imported** (decision Q4) |
| Code hierarchy knowledge | Becomes the `legacy_*_code` code schemes. Its 1:1 crosswalk to HDX `adm3_srcid` is verified (442/442) |
| `Subdistrict.shp.xml` lineage | Quoted in `docs/data/legacy-timor-geodata.md` as provenance evidence |
| README installation knowledge (PostGIS, GeoDjango setup) | Rewritten into the new README / docs |
| Git history of `timor_geodata` | Preserved in the legacy repo, tagged `v0.1-legacy`. GeoKit lives in a new repository (Q1); its README links back |

### 2.2 Refactor

| Component | Into |
|---|---|
| Four `import_*_shapefiles` commands | One `geokit_import` pipeline with source adapters (`hdx_codab.py`, `legacy_timor_geodata.py`) |
| `admin.py` (`OSMGeoAdmin`) | `GISModelAdmin`-based, read-mostly admin per proxy model, with useful filters (level, parent, status) |
| Intent of the `tls_adm` branch (adopt HDX COD-AB) | The `hdx_codab` adapter, targeting the *current* HDX schema (`tls_admin{N}`, `adm{N}_pcode/_name/_srcid`, UTF-8) |

### 2.3 Replace

| Component | Replacement | Reason |
|---|---|---|
| `District`, `Subdistrict`, `Suco`, `Aldeia` models | `AdministrativeUnit` + satellites + proxies | No hierarchy, codes, provenance or history (audit TD-01/02/07/08) |
| `TLS_adm0..3` (PR #2) | Same | Parallel duplicate model set with defects T1–T8. **Not merged** |
| `subdistricts.shp` as an import source | `Subdistrict.shp` (legacy) / HDX admin2 | Duplicate rows, wrong code page, no parent |
| Submodule / copy-and-`rm -rf .git` distribution | `timor-geokit` package installed from a git tag | Updatable, versioned, dependency-declared |

## 3. Implementation roadmap

Each phase ends with a review gate. Estimates assume one developer and are indicative.

### Phase 0 — Decisions and freeze (≈ 1 day)
1. ~~Answer the open questions~~ (done, §0). Confirm the two remaining points in §9.
2. Tag the legacy repo: `git tag v0.1-legacy f951804` (non-destructive; pushing the tag needs your OK).
3. Record the PR #2 disposition (close with a pointer to GeoKit, or leave open as reference). **Do not merge.**
4. Write ADR-0001 (hybrid model), ADR-0002 (HDX v01 as source of record; aldeia excluded; names verbatim), ADR-0003 (package vs service layout; git-tag distribution), ADR-0004 (DigitalOcean deployment).
**Exit:** approved ADRs.

### Phase 1 — Skeleton and tooling (≈ 3–4 days)
1. Create the new `timor-geokit` repository with the layout from architecture §3. Locally, the GeoKit project root currently also contains the `timor_geodata/` checkout; the new repo is initialised so that checkout is *not* part of it (moved beside it, or ignored, per your preference).
2. Add `pyproject.toml`, lockfile, ruff/mypy/pre-commit, Dockerfile, `docker-compose.yml` (PostGIS), `.env.example`, `config/settings/{base,dev,test,prod}.py`, `NOTICE.md` (CC BY-IGO attribution).
3. Commit `data/raw/hdx-codab-tls-v01/` and `data/raw/legacy-timor-geodata-2023/` with their manifests (sha256 verified).
4. CI: lint, type-check and an empty test suite on a `postgis/postgis` service container.
**Exit:** `docker compose up` gives a running empty project; CI is green.

### Phase 2 — Core schema (≈ 1 week)
1. `core` abstract models; `provenance` models; `geography` models (levels, types, units, names, codes, boundaries, reference points, history).
2. Migrations create the extensions (`postgis`, `pg_trgm`, `unaccent`, `btree_gist`), constraints, partial unique indexes, the exclusion constraints and the parent-depth trigger.
3. Seed migration for `AdministrativeLevel` (country, municipality, administrative_post, suco, aldeia) and `CodeScheme` rows (`hdx_pcode`, `who_srcid`, `legacy_district_code`, `legacy_post_code`, `legacy_suco_code`). These are configuration, not geographic data. **No units are seeded.**
4. Unit tests for constraints (invalid geometry rejected, overlapping validity rejected, wrong-depth parent rejected).
**Exit:** the schema is reviewed; `makemigrations --check` is clean.

### Phase 3 — Ingestion pipeline (≈ 1.5–2 weeks)
1. `data/sources/hdx-codab-tls-v01.yaml` and `legacy-timor-geodata-2023.yaml`: URL, sha256 per file, license, publication and retrieval dates, verbatim caveats.
2. Adapters: `hdx_codab` and `legacy_timor_geodata` (reads `Subdistrict.shp`, **not** `subdistricts.shp`; forces cp1252 for the legacy DBFs; skips `Aldeia.shp`).
3. Validators covering the issues found in the audit (overlaps such as Fatumaquerec, slivers, split features, area/attribute mismatch such as Tutuala `POLYGON_HA`, duplicate names within a parent such as `Maina II`, encoding anomalies such as `LIQUIﾇﾁ`).
4. Pipeline stages: verify → stage → validate → diff → apply. `--plan` is the default. `--apply` is required to write.
5. Dry runs:
   - HDX v01 → expected plan: create 1 + 13 + 65 + 442 units, 0 errors. Apparent typos (`Rrailaco`, `Lleolima`, `Ppurugoa`, …) are stored **verbatim** and listed in the report. They are not fixed.
   - Legacy release → adds legacy code schemes to the same units by code match (442/442 expected), legacy spellings as `source_variant` names, and superseded historical boundaries.
**Exit:** plan reports are reviewed and approved by you *before* the first `--apply` in any shared environment.

### Phase 4 — Domain selectors and services (≈ 1 week)
Hierarchy (current and `at=`), search (trigram + unaccent, over preferred names and source variants), locate (`ST_Covers`), nearest-boundary fallback, reverse geocoding (down to suco; aldeia always `null` in v1), and lifecycle services (rename, re-parent, split, merge) that write `ChangeEvent`s.
**Exit:** golden tests pass on real data (counts 13/65/442; `(125.5786, -8.5536)` → Dili / Vera Cruz / Colmera; `(125.5089, -8.9926)` → Ainaro / Ainaro / Ainaro).

### Phase 5 — API v1 and exports (≈ 1–1.5 weeks)
DRF viewsets per architecture §6, drf-gis serializers, filters, pagination, problem+json errors, throttling, ETags, OpenAPI docs, a schema snapshot test, and `geokit_export` (GeoJSON/GPKG/CSV with attribution).
**Exit:** OpenAPI is reviewed; p95 `/locate/` < 50 ms on dev hardware.

### Phase 6 — Consumer migration guide (≈ 1–2 days)
Current consumers hold no FKs to `timor_geodata` models (Q6), so no compat app or ID crosswalk is needed.
1. `docs/MIGRATING_FROM_TIMOR_GEODATA.md`: a mapping table (legacy `District`/`Subdistrict`/`Suco` fields → GeoKit levels, names, codes); how to replace name-string lookups with the API or `geokit` selectors; differences consumers will see (13 vs 14 municipality caveat, HDX spellings, `Fohorem` → `Forohem`, aldeia not provided, multi-part sucos now single records).
2. Consumers who stored legacy *names* (not IDs) can resolve them with `/search/`, which also matches legacy spellings stored as source variants.
3. Removing the legacy app from a consumer project stays the consumer's choice, preceded by `pg_dump -t 'timor_geodata_*'`.
**Exit:** one real consumer project switched in a branch, without data loss.

### Phase 7 — Release and deployment (≈ 3–4 days)
1. Tag `v0.1.0` (git tags only; no PyPI). GitHub release with data exports, the validation report and `NOTICE.md`.
2. Provision DigitalOcean: Managed PostgreSQL (staging + production), extensions enabled, App Platform app from the container image, a `migrate` pre-deploy job.
3. Run `geokit_import --plan` on staging; you review the report; `--apply`; smoke tests; then production.
4. Announce the deprecation window for `timor_geodata` (proposal: 6 months).

### Phase 8 — Data currency (ongoing; gated on sources)
Only with primary sources in hand:
- Atauro as a municipality (effective 2022-01-01): **waits for an official boundary dataset** (Q3). Then: new release + `ChangeEvent` + legal reference.
- Sucos created by Decree-Law 16/2017: add only when boundary GIS or an official list is obtained.
- Administrative posts reportedly created ~2024: verify against the *Jornal da República* first.
- Aldeia register and boundaries (official source, e.g. INETL census 2022 geography or the Ministério da Administração Estatal). Until then, no aldeia data (Q4).
- Tetun, Indonesian and English names from a documented toponymic source (no machine translation).
- Name spelling fixes: only if an authoritative source becomes available *and* someone is named to approve them (Q5).

## 4. Database migration considerations

| Concern | Approach |
|---|---|
| Coexistence | New app labels with their own migration history. GeoKit never ships a migration touching `timor_geodata_*` |
| Removing legacy tables | The *consumer's* responsibility, in their own project, after it has switched to GeoKit and a backup exists. The guide documents `migrate timor_geodata zero` only as an optional last step, preceded by `pg_dump -t 'timor_geodata_*'` |
| Extensions | `CREATE EXTENSION IF NOT EXISTS` in migration 0001. On DigitalOcean Managed PostgreSQL the default `doadmin` user can create the supported extensions; verify `btree_gist` during provisioning (fallback: trigger-based checks) |
| Large data | Geometry is loaded through staging tables and `INSERT … SELECT`, not ORM loops |
| Reversibility | Every schema migration has a working `reverse`. Data loads are not migrations: they are import runs, reversible by release switching (§7) |
| Zero-downtime | Release activation is a single transaction that flips `valid_to` / `status`, so readers see either the old or the new release, never a mix |

## 5. Dataset migration considerations

1. **Initial active release:** HDX COD-AB v01 for levels 1–3 (Q2), status `source_asserted`, with the HDX caveats copied verbatim into `DatasetRelease.caveats` and exposed by `/releases/`. Atauro remains a post of Dili (Q3).
2. **Legacy release:** contributes legacy code schemes, legacy spellings (as `source_variant` names) and superseded historical boundaries. Its geometry differs from HDX by 22.7 km² along the border and coast, and has the Fatumaquerec overlaps. Neither matters, because it is never the current geometry.
3. **Aldeia points:** **excluded** (Q4). The file is archived in `data/raw/` for the record. Note that committing it to a repo makes it visible to anyone who can read the repo, and its license is unknown; keep the repo private, or leave the file out of the commit, until that is clarified.
4. **Names:** stored verbatim; HDX spelling is preferred; no corrections (Q5). The 20 suco-name conflicts (data inventory §5.1) are visible as variants and in the import report.
5. **Codes:** HDX P-codes and srcids are stored under their own schemes with `is_official = false`. Official government codes are added only from a primary source.
6. **Licensing:** CC BY-IGO attribution in API responses, exports and `NOTICE.md`, required regardless of the (undecided) code license.

## 6. Testing strategy

| Layer | Tests |
|---|---|
| Unit | Validators on synthetic geometries (overlap, sliver, invalid ring, wrong SRID, split feature); name normalization; code pattern checks; adapters' field mapping on tiny fixture files (synthetic, not real boundaries) |
| Model / DB | Constraints and triggers (wrong-depth parent, overlapping validity, two current boundaries, invalid geometry insert) |
| Pipeline integration | Full fetch→apply on fixture releases. **Idempotency:** a second apply with the same sha256 is a no-op. **Atomicity:** an injected failure mid-apply leaves the DB unchanged. **Loud failure:** non-zero exit and an `ImportRun.status = failed` |
| Golden data | On the real HDX v01 release committed in `data/raw/`: counts, legacy code match 442/442, zero aldeia units, known coordinate lookups, zero `error`-severity issues, an expected warning list (snapshot) |
| API contract | OpenAPI snapshot diff; response shape tests; GeoJSON validity (RFC 7946, lon/lat order); pagination and filters; throttling |
| Consumer switch | One real consumer project switched in a branch: its name-based lookups resolve via GeoKit, including legacy spellings |
| Performance | `/locate/` and `/search/` p95 budget checks in a nightly job |
| Migrations | `makemigrations --check`; migrate forward and backward on an empty DB in CI |

## 7. Rollback and recovery

| Scenario | Rollback |
|---|---|
| Bad schema migration (pre-release) | `migrate geokit_geography <previous>`. All migrations are reversible. CI proves the reverse path |
| Bad data release applied | `geokit_import --activate <previous_release_id>`: one transaction restores `valid_to = NULL` on the previous release's rows and closes the bad ones. The bad release is marked `rejected`. Nothing is deleted, so it can be re-examined |
| Catastrophic DB issue | DigitalOcean managed daily backups + point-in-time recovery, plus a `pg_dump` (custom format) before every `--apply`; documented restore runbook; tested quarterly |
| Consumer switch fails | Legacy tables were never touched by GeoKit, and consumers have no FKs to them, so the consumer simply reverts its code change |
| API regression | Versioned URLs (`/api/v1/`); breaking changes only in `/api/v2/`; redeploy the previous image tag from DigitalOcean Container Registry |

## 8. Risks

| Risk | Mitigation |
|---|---|
| HDX v01 is not authoritative for admin 3 (its own caveat) | Status `source_asserted`; caveats exposed via the API; Phase 8 sourcing |
| Atauro / 2017 / 2024 changes modelled incorrectly | Only with legal references; `ChangeEvent` records them; temporal queries keep the old structure available |
| Users see HDX typos (`Rrailaco Leten`, `Lleolima`) as preferred names | Accepted consequence of "no corrections". Legacy spellings are searchable variants; the API exposes all names |
| Undecided code license blocks reuse by other teams | Choose a license before tagging `v0.1.0` (see §9) |
| Raw data in a public repo includes `Aldeia.shp` (unknown license) | Keep the repo private, or don't commit that file, until its license is known |
| Scope creep (tiles, GraphQL, editing UI) | Explicitly out of v1; ADR for each later addition |
| Team unfamiliarity with temporal modelling | Services encapsulate history writes; admin is read-mostly; docs and tests |

## 9. Remaining points to confirm

Q1–Q10 are answered (§0). Two points still need a short confirmation:

- **Name corrections (Q5):** the plan reads "no evidence" as *no corrections at all*: HDX names verbatim, legacy spellings as variants. Correct?
- **Code license (Q7):** can stay undecided through Phases 1–6, but should be chosen before `v0.1.0` is tagged and shared. Without one, other projects have no legal right to reuse the code.

Two smaller choices, needed at Phase 1:
- Is the new repository private or public, and under which GitHub account or organisation?
- Should the local `timor_geodata/` checkout move out of the `timor-geokit` folder before the new repo is initialised there?
