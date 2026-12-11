# ADR-0004: Deployment on DigitalOcean

- Status: Accepted
- Date: 2026-12-11

## Decision
- DigitalOcean Managed PostgreSQL (target PostgreSQL 17 + PostGIS 3.5, confirmed at provisioning),
  TLS required, with `postgis`, `pg_trgm`, `unaccent` and `btree_gist` enabled.
- The application runs as a Docker image (GDAL included) on App Platform, with a pre-deploy `migrate` job.
  A Droplet with docker compose is the fallback.
- Images are pushed to DigitalOcean Container Registry, tagged with the git tag; rollback = redeploy the
  previous tag.
- Separate staging and production databases. Data imports are run manually (`--plan`, review,
  `--apply`), never automatically on deploy.

## Consequences
- Local and CI databases are pinned to `postgis/postgis:17-3.5` to match production.
- If `btree_gist` turns out to be unavailable, exclusion constraints are replaced with trigger checks.
