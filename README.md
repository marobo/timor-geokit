# Timor-Leste GeoKit

Reliable administrative-boundary data and geographic services for applications working in Timor-Leste:
municipalities, administrative posts and sucos, with their hierarchy, boundaries, names, codes and
provenance. It ships as a reusable GeoDjango package (`geokit`) and as a REST API service.

> **Status: early development (Phase 1 of the [migration plan](docs/GEOKIT_MIGRATION_PLAN.md)).**
> The repository skeleton, tooling and source data are in place. Models, import pipeline and API
> come next. The design is in [docs/GEOKIT_ARCHITECTURE.md](docs/GEOKIT_ARCHITECTURE.md).

GeoKit succeeds the [`timor_geodata`](https://github.com/marobo/timor_geodata) Django app.

## Data at a glance

| Level | Units | Source of record |
|---|---|---|
| Municipality | 13 | HDX COD-AB v01 (WHO), CC BY-IGO |
| Administrative post | 65 | HDX COD-AB v01 |
| Suco | 442 | HDX COD-AB v01 ("for information only" per the source) |
| Aldeia | not provided | No source with documented provenance and license yet |

Known limits: Atauro is still shown as a post of Dili (it became a municipality on 2022-01-01, but no
official boundary dataset is available yet), and sucos created by Decree-Law 16/2017 are not included.
Place names are stored exactly as published by the source, without corrections. See
[docs/GEOKIT_DATA_INVENTORY.md](docs/GEOKIT_DATA_INVENTORY.md).

## Requirements

- Python 3.12+, [uv](https://docs.astral.sh/uv/)
- PostgreSQL 17 with PostGIS 3.5 (or Docker)
- GDAL, GEOS and PROJ libraries

## Quick start

With Docker:

```sh
docker compose up --build
curl http://localhost:8000/healthz/
```

Without Docker (local PostgreSQL + PostGIS):

```sh
cp .env.example .env          # then edit .env, see below
uv sync --all-extras
createdb geokit
uv run python manage.py migrate
uv run pytest
uv run python manage.py runserver
```

After copying `.env.example`, edit `.env`:

- `DATABASE_URL`: the example credentials (`geokit:geokit`) match the Docker database only. For a local
  server, use your own role, e.g. `postgis://<your-user>@localhost:5432/geokit` for Postgres.app.
- **macOS:** point GeoDjango at a working GDAL/GEOS by uncommenting `GDAL_LIBRARY_PATH` and
  `GEOS_LIBRARY_PATH`. Otherwise Django loads the first `libgdal` it finds (often Homebrew's), and if
  that install is broken you get `OSError: dlopen(.../libgdal.dylib) ... Library not loaded`.
  Postgres.app ships working universal builds at the paths shown in `.env.example`.
- If your local GDAL is older than 3.9 (Postgres.app ships 3.8), Django's `gis.W001` security check
  warns. Silence it **locally only** with `DJANGO_SILENCED_SYSTEM_CHECKS=gis.W001`. CI and production
  use GDAL 3.10 and must not set it.

## Using GeoKit in another Django project

GeoKit is distributed as git tags (no PyPI):

```sh
pip install "timor-geokit[api] @ git+https://github.com/marobo/timor-geokit.git@v0.1.0"
```

Installation instructions for host projects will be added with the first tagged release.

## Repository layout

| Path | Contents |
|---|---|
| `src/geokit/` | The reusable package |
| `config/` | Reference deployment (settings, URLs, WSGI/ASGI) |
| `data/sources/` | Source manifests: origin, license, dates, checksums |
| `data/raw/` | Unmodified source files (verified against the manifests by the test suite) |
| `docs/` | Audit, architecture, migration plan, decision records (`docs/adr/`) |
| `scripts/audit/` | GIS inspection scripts used for the data audit |

## License

Code: [MIT](LICENSE). Data: each dataset keeps its own license. HDX COD-AB data is CC BY-IGO and
requires attribution; see [NOTICE.md](NOTICE.md).
