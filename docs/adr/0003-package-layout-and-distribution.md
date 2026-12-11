# ADR-0003: Package layout and distribution

- Status: Accepted
- Date: 2026-12-11

## Decision
- The reusable Django apps live in an installable package, `src/geokit/` (distribution `timor-geokit`).
  The deployable service is a thin project in `config/`, excluded from the wheel.
- New app labels (`geokit_*`) with a fresh migration history; legacy `timor_geodata_*` tables are never
  touched.
- Distribution is by **git tags only** (`pip install git+https://github.com/marobo/timor-geokit.git@vX.Y.Z`).
- Code license: **MIT**. Data keeps its own licenses (see `NOTICE.md`).
- Dependency management with uv (`pyproject.toml` + `uv.lock`).

## Consequences
- Other Django projects can depend on a pinned tag. No package index is needed.
- Current `timor_geodata` consumers hold no FKs to its models, so no compatibility app or ID crosswalk
  is built; a migration guide suffices.
