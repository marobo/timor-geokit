# Audit scripts

GeoPandas scripts used for the dataset audit of 2026-12-11 (results in `docs/GEOKIT_DATA_INVENTORY.md`).
They are standalone and not part of the package.

```sh
LEGACY=/path/to/timor_geodata/shapefiles   # includes Aldeia.shp (not committed here)
HDX=/path/to/extracted/tls_admin_boundaries  # unzip data/raw/hdx-codab-tls-v01/*.zip
uv run --no-project --with geopandas --with pyogrio --with scipy python scripts/audit/inspect1.py "$LEGACY"
uv run --no-project --with geopandas --with pyogrio --with scipy python scripts/audit/inspect2.py "$LEGACY"
uv run --no-project --with geopandas --with pyogrio --with scipy python scripts/audit/inspect3.py "$LEGACY"
uv run --no-project --with geopandas --with pyogrio python scripts/audit/inspect_hdx.py "$HDX" "$LEGACY"
uv run --no-project --with geopandas --with pyogrio python scripts/audit/inspect_hdx2.py "$HDX" "$LEGACY"
uv run --no-project --with geopandas --with pyogrio python scripts/audit/examples.py "$HDX" "$LEGACY"
```

| Script | Checks |
|---|---|
| `inspect1.py` | Per-layer counts, geometry types, CRS, extent, validity, duplicates, field profiles |
| `inspect2.py` | Code hierarchy, split features, duplicate names, layer comparison, overlaps, aldeia coverage |
| `inspect3.py` | DBF code pages, aldeia duplicates, sucos without points |
| `inspect_hdx.py` / `inspect_hdx2.py` | HDX schema; HDX vs legacy codes, names and geometry |
| `examples.py` | Real values used in the API examples |
