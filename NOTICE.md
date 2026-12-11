# Notices and data attributions

The GeoKit **source code** is licensed under the MIT License (see `LICENSE`).

The MIT License does **not** apply to the geographic data under `data/raw/`. Each dataset keeps its own
terms, listed below and in its manifest under `data/sources/`.

## Timor-Leste – Subnational Administrative Boundaries (COD-AB), version 01

- **Source:** World Health Organization (WHO)
- **Maintained by:** OCHA Field Information Services Section (FISS); contributed by OCHA ROAP
- **Distributed via:** the Humanitarian Data Exchange (HDX), <https://data.humdata.org/dataset/cod-ab-tls>
- **License:** Creative Commons Attribution 3.0 IGO (CC BY-IGO), <https://creativecommons.org/licenses/by/3.0/igo/>
- **Files:** `data/raw/hdx-codab-tls-v01/` (unmodified, retrieved 2026-12-11)

Required attribution, reproduced in API responses and data exports:

> Boundaries: Timor-Leste Subnational Administrative Boundaries (COD-AB) v01, World Health Organization,
> distributed by OCHA via HDX, licensed under CC BY-IGO 3.0.

GeoKit stores, transforms and re-serves this data. Data served by GeoKit may differ in form from the
original (geometry simplification, re-projection, restructuring). Use of the data does not imply
endorsement by WHO or OCHA. The source states that its admin-level-3 (suco) data are "for information
only and should not be considered official", and that the 2022 creation of Atauro municipality is not
reflected.

## Legacy `timor_geodata` shapefiles

- **Origin:** <https://github.com/marobo/timor_geodata> (commit `f951804`, `shapefiles/`)
- **Lineage:** ArcGIS metadata traces the administrative-post layer to a WHO layer (2007, re-exported 2012).
- **License:** not documented by the original publisher. Included unmodified as a historical record and as
  the source of legacy codes. These files are never used as current boundaries.
- **Files:** `data/raw/legacy-timor-geodata-2023/`
