# ADR-0001: Hybrid administrative-unit model

- Status: Accepted
- Date: 2026-12-11

## Context
The legacy app used four unrelated models with no foreign keys (audit TD-01). The abandoned `tls_adm`
branch added a second parallel set. GeoKit needs cross-level search and point-in-polygon lookup, stable
identifiers, history (Atauro 2022, Decree-Law 16/2017) and configurable levels.

## Decision
One `AdministrativeUnit` table with configurable `AdministrativeLevel` and `UnitType` rows. Names,
codes, boundaries, reference points and parent history live in satellite tables with validity periods
and a release FK. Proxy models (`Municipality`, `AdministrativePost`, `Suco`, `Aldeia`) give each level
its own managers, admin and API. Integrity (parent depth, one current boundary) is enforced in PostgreSQL.

## Consequences
- One indexed query for reverse geocoding and search. Structural changes need no schema migration.
- Level rules are enforced by constraints and triggers, not by FK types.
- See `docs/GEOKIT_ARCHITECTURE.md` §2 and §4.
