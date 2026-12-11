# ADR-0002: Data sources and data policy

- Status: Accepted
- Date: 2026-12-11

## Decision
1. **HDX COD-AB v01** (WHO; CC BY-IGO) is the source of record for municipalities, administrative posts
   and sucos.
2. The **legacy `timor_geodata` shapefiles** are kept for history and old codes only. Their geometry is
   stored as superseded history, never as current boundaries.
3. **Atauro** remains an administrative post of Dili until an official boundary dataset is available.
4. **Aldeia points are not imported** and `Aldeia.shp` is not committed (no provenance; license
   unknown; this is a public repository).
5. **No name corrections.** Source names are stored verbatim; HDX spellings are preferred, including
   apparent typos. Differing legacy spellings are stored as source variants. Conflicts are reported,
   never resolved.
6. **Never invent** boundaries, codes or translated names.
7. Raw source files are committed to Git (no LFS), unmodified, with sha256 manifests in `data/sources/`.

## Consequences
- Reverse geocoding resolves to suco only.
- Some preferred names contain known source typos; search still finds the legacy spellings.
- CC BY-IGO attribution is mandatory in API responses, exports and `NOTICE.md`.
