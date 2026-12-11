# Changelog

All notable changes to this project are documented here. Versions are released as git tags.

## [Unreleased]

### Added
- Phase 1 skeleton: `geokit` package with app shells (`core`, `provenance`, `geography`, `ingest`, `api`),
  reference deployment in `config/`, Docker/compose (PostGIS 17-3.5), CI on GitHub Actions.
- Raw source data committed with sha256 manifests: HDX COD-AB v01 and the legacy `timor_geodata`
  District/Subdistrict/Suco shapefiles.
- Audit and architecture documents in `docs/`, ADRs 0001–0004, audit scripts in `scripts/audit/`.
