# Changelog

All notable changes to this project are documented here. Versions are released as git tags.

## [Unreleased]

### Added
- Phase 1 skeleton: `geokit` package with app shells (`core`, `provenance`, `geography`, `ingest`, `api`),
  reference deployment in `config/`, Docker/compose (PostGIS 17-3.5), CI on GitHub Actions.
- Raw source data committed with sha256 manifests: HDX COD-AB v01 and the legacy `timor_geodata`
  District/Subdistrict/Suco shapefiles.
- Audit and architecture documents in `docs/`, ADRs 0001–0004, audit scripts in `scripts/audit/`.
- Phase 2 core schema:
  - `core`: `UUIDModel`, `TimeStampedModel`, `TemporalModel`, `ValidationStatus`, `Language`,
    `normalize_name`; migration creating `postgis`, `pg_trgm`, `unaccent`, `btree_gist`
    (`IF NOT EXISTS`; never dropped on reverse).
  - `provenance`: `DataSource`, `DatasetRelease` (one active release per source), `ImportRun`,
    `ValidationIssue`.
  - `geography`: `AdministrativeLevel`, `UnitType`, `AdministrativeUnit` (+ `Country`,
    `Municipality`, `AdministrativePost`, `Suco`, `Aldeia` proxies), `UnitName`, `CodeScheme`,
    `UnitCode`, `Boundary`, `ReferencePoint`, `UnitParentHistory`, `ChangeEvent`,
    `ChangeEventUnit`.
  - Database-enforced rules: valid, non-empty geometry; no overlapping validity periods
    (exclusion constraints); one current boundary, preferred name per language and code value;
    parent exactly one level up, required below depth 0; unit type matches level (and a
    type's level, like a level's depth, is locked once units use it); `path` maintained by
    trigger for the whole subtree.
  - Seeded configuration: 5 levels, 6 unit types (incl. `special_administrative_region`),
    5 code schemes (none official). No units.
  - CI checks that every migration reverses.
