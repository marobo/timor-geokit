# Timor-Leste GeoKit — Geographic Data Inventory

*Audit date: 2026-12-11. Status: findings only; no data was imported, modified or corrected.*

## 1. Method

| Item | Detail |
|---|---|
| Repository inspected | `marobo/timor_geodata`, branch `master` @ `f951804`, plus remote branch `tls_adm` @ `64595d1` (PR #2) |
| Tools | GDAL 3.12.4 (bundled in pyogrio wheels), Fiona 1.10.1, GeoPandas 1.2.1, Shapely 2.2.0, SciPy, run in an isolated virtualenv. The system `ogrinfo` is broken on the audit machine (`dyld: libx265.216.dylib not loaded`), so the bundled-GDAL wheels were used instead |
| Metric calculations | Areas/distances computed in EPSG:32751 (WGS 84 / UTM 51S). Timor-Leste spans 124.04°E–127.34°E, which crosses into UTM zone 52; eastern areas carry a planar scale error of up to roughly 0.5 %. The figures are accurate enough for QA but are not authoritative areas |
| External reference | HDX "Timor-Leste – Subnational Administrative Boundaries" (COD-AB), metadata via the CKAN API (`package_show?id=cod-ab-tls`) and the current `tls_admin_boundaries.shp.zip` resource, downloaded 2026-12-11 for comparison only |
| Scripts | `inspect1.py`, `inspect2.py`, `inspect3.py`, `inspect_hdx.py`, `inspect_hdx2.py`, `examples.py` (kept outside the repository; can be added under `scripts/audit/` on approval) |

## 2. Summary table — datasets in the repository (`shapefiles/`)

| Layer (file) | Admin level | Features | Geometry | CRS | Codes present | Used by importer? |
|---|---|---|---|---|---|---|
| `District.shp` | Municipality (pre-2014 term "district") | 13 | Polygon (11) + MultiPolygon (2) | EPSG:4326 (GCS_WGS_1984 .prj) | `DISTCODE` 1–13, `REGION` 1–5 | Yes (`import_district_shapefiles`, name only) |
| `Subdistrict.shp` | Administrative post | 65 | Polygon (61) + MultiPolygon (4) | EPSG:4326 | `SUBDSTCODE`, `DISTCODE` | **No** (orphaned) |
| `subdistricts.shp` | Administrative post (duplicate) | 69 rows / 65 units | Polygon (69, single-part) | EPSG:4326 | `NEWSBDCODE` only | **Yes** (`import_subdistrict_shapefiles`, name only) |
| `Suco.shp` | Suco | 456 rows / 442 units | Polygon (456, single-part) | EPSG:4326 | `SUCOCODE`, `SUBDSTCODE`, `DISTCODE` | Yes (names only; codes discarded) |
| `Aldeia.shp` | Aldeia | 2,683 | **Point** (2,683) | EPSG:4326 | none usable (`ID_Aldeia` 100 % null) | Yes (name only) |

**Common extent** (all polygon layers): `124.04465, -9.50465, 127.34212, -8.12687` (lon/lat, WGS 84).
Aldeia points: `124.06667, -9.47573, 127.31836, -8.13493`.

**No `.cpg` file exists for any layer.** Encoding is inferred from the DBF Language Driver ID (LDID) byte:

| DBF | LDID | Meaning | Effect |
|---|---|---|---|
| District, Subdistrict, Suco, Aldeia | `0x57` | ANSI / Windows-1252 | Decodes correctly (`Liquiçá`) |
| `subdistricts.dbf` | `0x13` | **Japanese CP932** | Decodes `LIQUIÇÁ` as `LIQUIﾇﾁ` (mojibake). The bytes are Latin-1, but the header lies |

## 3. Aldeia: points or polygons?

**Points only. The repository contains no aldeia polygon boundaries.** HDX COD-AB has none either: it stops at admin 3 (suco). GeoKit therefore **cannot** answer "which aldeia contains this coordinate". It can only report the nearest aldeia *reference point*, and it must label that result as approximate.

Evidence that nearest-point assignment is unsafe: the test coordinate `125.5786, -8.5536` (central Dili) falls inside suco **Colmera** (Vera Cruz, Dili). Colmera has *no* aldeia points in this dataset, so the nearest point ("Formosa", 394 m away) belongs to a different suco.

## 4. Per-dataset detail

### 4.1 `District.shp` (13 features)

- Fields: `DISTNAME` (UPPER CASE), `DISTCODE` (int), `REGION` (int 1–5), `CENTROID_X/Y`, `Colorcode`, `Shape_Leng`, `Shape_Area` (degrees², ArcGIS-derived).
- Codes: 1 Ainaro, 2 Aileu, 3 Baucau, 4 Bobonaro, 5 Covalima, 6 Dili, 7 Ermera, 8 Liquica, 9 Lautem, 10 Manufahi, 11 Manatuto, 12 Oecusse, 13 Viqueque.
- Valid geometries: 13/13. Null/empty: 0. Duplicates: 0. Vertices: 85,500.
- Union of districts: 6 parts (mainland, Oecusse exclave, Atauro, Jaco and islets), no interior holes. Area about 14,918.9 km² (UTM 51S).
- Issues: names are unaccented and upper-case (`LIQUICA` vs `Liquiçá` in the other layers). `REGION` and `Colorcode` have no documentation. The Atauro municipality (2022) and the RAEOA status of Oecusse are not represented.
- Provenance: no metadata file. The same lineage as `Subdistrict.shp` is inferred from identical extents and codes, but cannot be confirmed.

### 4.2 `Subdistrict.shp` (65 features) — best-quality admin-2 layer, currently unused

- Fields: `SUBDSTCODE` (e.g. 101), `DISTCODE`, `DISTNAME`, `SUBDISTRCT`, `REGION`, `CENTROID_X/Y`, `Shape_*`.
- Valid: 65/65. Duplicates: 0. Unique codes: 65. Vertices: 118,591.
- Code integrity: `SUBDSTCODE // 100 == DISTCODE` holds for all 65 rows.
- Lineage (`Subdistrict.shp.xml`): created 2007-03-21 in ArcGIS from `Admin Boundaries\tl-who-ad2-ply.shp` (a WHO admin-2 layer), re-exported on 2012-11-23 into `C:\iGIS\R4D\01_Geodatabase\AdministrativeDevision.gdb`. This links it to the same WHO source that HDX names.
- Name differences from other layers: `Fohorem` (here) vs `Forohem` (Suco.shp and HDX); `Maucatar` vs `MAUKATAR`/`Maukatar`.

### 4.3 `subdistricts.shp` (69 rows) — redundant duplicate, used by the importer

- Fields: `SUBDISTR` (UPPER CASE), `NEWSBDCODE`, `Shape_*`. **No district code or district name.**
- Geometry per code is identical to `Subdistrict.shp` (max symmetric difference 0.0001 km² after dissolving by code).
- Four units are split across two rows (multi-part stored as separate features):

| Name | Code | Parts (km²) |
|---|---|---|
| CRISTO REI | 606 | 61.19 + 3.95 |
| ILIOMAR | 903 | 301.90 + 0.097 |
| METINARO | 603 | 90.996 + 0.0046 (sliver) |
| TUTUALA | 905 | 299.30 + 11.14 (Jaco island) |

- Encoding defect: LDID 0x13 makes `LIQUIÇÁ` decode as `LIQUIﾇﾁ`.
- Lineage (`subdistricts.shp.xml`): created 2009-06-10, modified 2010-03-15, path `D:\AdmMapCorrect\DataGIS\Admin division\new subdistricts.shp`. The FGDC fields are unfilled template text ("REQUIRED: …").
- Consequence: running `import_subdistrict_shapefiles` creates **69** Subdistrict rows with upper-case names, 4 duplicate names, no link to districts, and a corrupted or failing `Liquiçá` row.

### 4.4 `Suco.shp` (456 rows, 442 sucos)

- Fields: `POLYGON_HA`, `SUCONAME`, `SUCOCODE`, `SUBDSTCODE`, `DISTCODE`, `DISTNAME`, `SUBDISTRCT`, `REGION`, `CENTROID_X/Y`, `Shape_*`.
- Valid: 456/456. Null/empty: 0. Identical geometries: 0. Vertices: 214,276 (median 362 per feature).
- **Code integrity is excellent:** `SUCOCODE // 100 == SUBDSTCODE` and `SUBDSTCODE // 100 == DISTCODE` hold for all rows. The suco numbers within each post are contiguous with no gaps. Every suco's representative point falls inside the post polygon with the matching code.
- **14 sucos are stored as 2 rows each** (multi-part polygons split into features): Caibada 30111, Bado Ho'o 30601, Baha Mori 30602, Uataco 30608, Raifun 40102, Atudara 40204, Zulo 50702, Sabuli 60301, Tirilolo 90306, Tutuala 90502, Fatucahi 100304, Caicasa 100305, Fatumaquerec 110605, Bibileo 130404. The legacy `Suco` model uses `PolygonField`, so these become 28 independent DB rows.
- Slivers: Sabuli part 0.0046 km² (0.5 ha); Tirilolo part 0.097 km².
- **Attribute/geometry mismatch:** Tutuala (90502) mainland row has `POLYGON_HA = 1.1` but its computed area is 108.6 km². In all other rows `POLYGON_HA` agrees with the computed area (median deviation 0.001 %).
- **Overlaps:** 11 suco pairs overlap by more than 1 m², totalling 0.633 km², almost all involving **Fatumaquerec (110605, Laclubar)**: with Fatucalo 0.183 km², Matorec 0.131 km², Caicasa 0.095 km², Batara 0.079 km², Orlalan 0.052 km², and others. The suco union differs from the district union by 0.634 km², consistent with these overlaps.
- Duplicate names under different codes are legitimate homonyms in different posts (e.g. Afaloicai ×3, Samalari ×3, Babulo, Fahisoi, Goulolo, Leolima, Lifau, Lour, Maumeta, Suco Liurai). **Exception:** `Maina II` appears for both 90206 and 90207 in the same post (Lautem). HDX names 90206 `Maina I`, so the repository copy probably has a typo. This needs official confirmation.
- Unique (name, post) pairs: 441 for 442 codes (because of the Maina II duplicate).

### 4.5 `Aldeia.shp` (2,683 points)

- Fields: `Name`, `Descriptio`, `ID_Aldeia`, `Dist_Code`.
- `ID_Aldeia`: 100 % null. `Dist_Code`: null in 2,670 of 2,683 rows (13 rows = 3, i.e. Baucau). `Descriptio`: identical in every row, truncated at 254 characters, and containing only the start of a KML/ArcGIS HTML popup (`<html xmlns:fo=…`). **The original attributes were lost in an earlier export**, which suggests the layer was converted from KML/Google Earth.
- **No suco, post or municipality attribute.** Hierarchy can only be *inferred* spatially. All 2,683 points fall inside some suco polygon (0 outside).
- Valid points: 2,683. Identical coordinates: 0. Pairs closer than 50 m: 2 (with different names).
- Names: 2,528 unique. 155 rows repeat a name used elsewhere. 102 names occur in more than one suco. **34 same-name pairs inside the same suco** are 90 m – 7.9 km apart (median 2.0 km). These may be duplicates or distinct hamlets; they cannot be resolved without a source.
- Name quality: uncertainty marker in the data (`Poasboi(?)`), numbered variants (`Alaua 1`, `Alaua 2`), and date-names (`1 de Setembro`, `20 de Maio`).
- Coordinates carry 10–13 decimals, which is false precision (13 decimals ≈ 10 nm). The real accuracy is unknown.
- Coverage: **16 sucos contain no aldeia point**, including Colmera, Fatuhada, Bidau Lecidere (Dili), Uaigae, Caicua (Vemase), Baguia and Maluro (Quelicai), Afabubu (Luro), Ahic (Lacluta), Orana (Turiscai), Rotuto (Same), Odomau and Saburai (Maliana), Mape and Ucecai (Zumalai), and Uacala (Baguia). Points per suco: min 1, median 5, max 33.
- **Count plausibility:** a secondary source (Wikipedia, citing the post-2024 structure) reports about 2,336 aldeias nationally. This file holds 2,683 points (about +15 %) and still leaves 16 sucos empty. That combination points to duplicates or non-aldeia settlement points and **disqualifies the layer as an authoritative aldeia register**.
- Provenance: **none** (no metadata, author, date or license).

## 5. Reference dataset: HDX COD-AB (not in the repository)

| Item | Value (from HDX CKAN API, retrieved 2026-12-11) |
|---|---|
| Title | Timor-Leste – Subnational Administrative Boundaries |
| Source | **WHO** (`dataset_source`) |
| Maintainer | OCHA Field Information Services Section (FISS); contributed by OCHA ROAP |
| License | **CC BY-IGO** (Creative Commons Attribution for Intergovernmental Organisations) |
| Version | "dataset version 01" |
| Dates | boundaries created by source 2020-01-01; valid for humanitarian use 2020-09-11; reviewed 2025-10-30; resources re-generated 2026-12-08 |
| Levels | Admin 1: 13 · Admin 2: 65 · Admin 3: 442 (no admin 4 / aldeia) |
| Files (current) | `tls_admin0..3.shp`, `tls_adminlines.shp` (824 lines), `tls_adminpoints.shp` (521 points), plus GDB/GeoJSON/XLSX. UTF-8 `.cpg` present |
| Fields | `adm{N}_pcode` (e.g. `TLS.001.001.001`), `adm{N}_name`, `adm{N}_name1..3` (all empty), `adm{N}_srcid` (e.g. `TL010101`), `lang` = `pt`, `valid_from` = 2020-09-11, `area_sqkm`, `version` |
| Official caveats (quoted) | "The island of Atauro … became an independent administrative level 1 feature on 1 January 2022. This is not reflected in this COD-AB." · "Govt Decree Law No 16/2017 (31 March 2017) – created several new administrative level 3 units (sucos). GIS data is not yet available. The data included here for Admin level 3 are for information only and should not be considered official. Admin levels 0, 1, 2 are believed to be correct, except for the case of Atauro." |

### 5.1 HDX vs repository `Suco.shp`

- `adm3_srcid` (`TL` + zero-padded code) joins **1:1** to `SUCOCODE` for all 442 sucos (0 unmatched either way). The legacy codes and HDX P-codes can therefore be cross-walked deterministically.
- HDX stores multi-part sucos as single MultiPolygon features (14 MultiPolygons), which matches the 14 split sucos above. It keeps the same slivers (Sabuli, Tirilolo: 2 parts each).
- HDX admin 3 has **0 overlaps**. The Fatumaquerec overlap was corrected (1.27 km² symmetric difference for that suco).
- Geometry differs for 24 sucos by more than 0.1 km², concentrated on the **international border and coast** (Belulic Leten 4.25 km², Fatumea 2.91, Lebos 2.60, Bene-Ufe 1.99, Cowa 1.33, Tapo/Memo 1.01, Lalawa 0.95). Total symmetric difference of the national suco union: 22.7 km². HDX adm0 area: 14,889.7 km².
- **20 name differences.** Neither side is clean:
  - Apparent HDX typos (doubled initials): `Lleolima`, `Ppurugoa`, `Rrailaco Craic`, `Rrailaco Leten`, `Rraiheu`, `Rraifun`; also `Fariuai` vs repo `Gariuai`, `Fatuessi` vs `Fatubessi`, `Mahareca` vs `Nahareca`.
  - Spelling variants (no evidence for either): `Belulic/Belulik Leten`, `Babulo/Babulu`, `Suro-Craic/Suro-Craik`, `Uai-Mori/Uai Mori`, `Uagia/Uaigia`, `Dau Udu/Dau Udo`, `Maluru/Maluro`, `Uma Ana Ulo/Ulu`, `Leimea/Lemia Sorimbalu`, `Osso-Huna/Ossu-Huna`.
  - Probable repository error: `Maina II` (90206) vs HDX `Maina I`.
- HDX admin-1 spellings: `Lautém`, `Oecussi`. Admin-2: `Forohem`, `Maukatar`.
- **Multilingual names:** HDX supplies a single name per unit (`lang = pt`). `name1..3` are empty. **No audited source provides Tetun, Indonesian or English names.**

## 6. Branch comparison: `master` vs `tls_adm`

- `git diff --stat master origin/tls_adm` touches only `admin.py`, `models.py`, `migrations/0002_tls_adm.py` and `management/commands/import_timor_geodata.py`. **No dataset files differ.**
- `tls_adm` expects `./tls_adm/tls_adm{0..3}.shp` with fields `ADM0_EN`, `ADM1_EN`, `ADM2_EN`, `ADM3_EN`. **That directory was never committed**, and the current HDX release uses different file names (`tls_admin{0..3}.shp`) and field names (lowercase `adm{N}_name`; no `_EN` fields). The branch's import cannot run against either the repository or the current HDX download.

## 7. Official structure vs dataset coverage

| Unit | In repo data | HDX COD-AB v01 | Reported current structure (secondary sources, **unverified**) |
|---|---|---|---|
| Municipalities | 13 (Atauro inside Dili; Oecusse as district) | 13 | 14 municipalities incl. Atauro (from 2022-01-01) + RAEOA special status for Oe-Cusse Ambeno |
| Administrative posts | 65 | 65 | ~70 (Wikipedia, "since 2024") |
| Sucos | 442 | 442 | ~461 (Wikipedia); Decree-Law 16/2017 created new sucos without GIS |
| Aldeias | 2,683 points, no polygons | none | ~2,336 (Wikipedia) |

The third column must be verified against primary legal sources (Jornal da República decree-laws, Ministério da Administração Estatal, INETL census 2022) before GeoKit models it. GeoKit must not create units or boundaries from it.

## 8. Reliability assessment

| Dataset | Geometry quality | Attribute quality | Provenance | Fitness for GeoKit |
|---|---|---|---|---|
| Municipality (District) | Good | Fair (case, outdated set) | Medium (WHO lineage inferred) | Usable as a historical 2004–2021 layer. Prefer HDX admin1 |
| Admin post (Subdistrict) | Good | Good (codes) | Medium (WHO, 2007/2012 lineage) | Usable. Equivalent to HDX admin2 |
| Admin post (subdistricts) | Good (same geometry) | Poor (encoding, split, no parent) | Low | **Retire** (duplicate) |
| Suco | Good, 1 overlap cluster | Good codes; some name errors | Medium | Usable as a source of legacy codes. Prefer HDX geometry (topologically clean) |
| Aldeia | Points only; unknown accuracy | Poor (no IDs, lost attributes, duplicates) | **None** | Import only as *unverified reference points*, if at all |

## 9. Sources

- HDX dataset page: <https://data.humdata.org/dataset/cod-ab-tls> (metadata retrieved via `https://data.humdata.org/api/3/action/package_show?id=cod-ab-tls`)
- Repository: <https://github.com/marobo/timor_geodata> (PR #2 "try new TLS_ADM", open)
- Secondary counts: <https://en.wikipedia.org/wiki/Administrative_posts_of_Timor-Leste>, <https://en.wikipedia.org/wiki/Sucos_of_Timor-Leste>, <https://en.wikipedia.org/wiki/Municipalities_of_Timor-Leste>
- INETL census 2022 publications (to be used as primary references): <https://inetl-ip.gov.tl/2023/02/07/population-by-municipality-census-2022/>
