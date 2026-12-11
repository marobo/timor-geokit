import sys, os, glob, unicodedata
import pyogrio, geopandas as gpd, pandas as pd
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
h, r = sys.argv[1], sys.argv[2]
U = 32751
def norm(s): return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().strip()
for f in sorted(glob.glob(os.path.join(h, "*.shp"))):
    i = pyogrio.read_info(f); g = gpd.read_file(f)
    print("=" * 70); print(os.path.basename(f), i["features"], i["geometry_type"], i["crs"], "cpg:", open(f[:-4] + ".cpg").read().strip())
    print("fields:", list(i["fields"]))
    print("invalid:", int((~g.is_valid).sum()), "empty:", int(g.is_empty.sum()), "geomtypes:", g.geom_type.value_counts().to_dict())
    print(g.drop(columns="geometry").head(2).to_string())
a3 = gpd.read_file(os.path.join(h, "tls_admin3.shp")); a2 = gpd.read_file(os.path.join(h, "tls_admin2.shp"))
suco = gpd.read_file(os.path.join(r, "Suco.shp")); sub = gpd.read_file(os.path.join(r, "Subdistrict.shp"))
print("\nadmin3 name cols with nulls:", {c: int(a3[c].isna().sum()) for c in a3.columns if c != "geometry"})
src = [c for c in a3.columns if "src" in c.lower() or "id" in c.lower()]
print("candidate source-id cols:", src)
# geometry comparison: dissolve repo suco by code and match by largest overlap
rs = suco.dissolve("SUCOCODE").reset_index().to_crs(U); hs = a3.to_crs(U)
ov = gpd.overlay(rs[["SUCOCODE", "SUCONAME", "geometry"]], hs, how="intersection", keep_geom_type=True)
ov["a"] = ov.area
best = ov.sort_values("a", ascending=False).drop_duplicates("SUCOCODE")
rs["area"] = rs.area
best = best.merge(rs[["SUCOCODE", "area"]], on="SUCOCODE")
best["share"] = best.a / best.area
namecol = [c for c in a3.columns if c.lower().startswith("adm3_") and ("en" in c.lower() or "name" in c.lower())]
print("admin3 name col guess:", namecol)
print("matched repo sucos:", len(best), "share>0.999:", int((best.share > 0.999).sum()), "min share:", round(best.share.min(), 4))
if namecol:
    nc = namecol[0]
    best["name_eq"] = best.SUCONAME.map(norm) == best[nc].map(norm)
    print("name differences:", int((~best.name_eq).sum()))
    print(best[~best.name_eq][["SUCOCODE", "SUCONAME", nc, "share"]].head(40).to_string())
print("symdiff suco∪ total km2: %.3f" % (rs.union_all().symmetric_difference(hs.union_all()).area / 1e6))
print("hdx admin3 invalid detail / area km2 total: %.1f" % (hs.area.sum() / 1e6))
print("hdx admin3 overlaps total m2:", round(sum(x.area for x in [hs.geometry[i].intersection(hs.geometry[k]) for i, k in gpd.sjoin(hs, hs, predicate="overlaps").pipe(lambda s: zip(s.index, s.index_right)) if i < k]), 1))
p = gpd.read_file(os.path.join(h, "tls_adminpoints.shp")); print("\nadminpoints by level:", p.iloc[:, :3].head(3).to_string(), p.columns.tolist())
