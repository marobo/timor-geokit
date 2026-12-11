import sys, os, re, unicodedata
import pandas as pd, geopandas as gpd, numpy as np
from shapely.ops import unary_union

pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); pd.set_option("display.max_columns", 20)
d = sys.argv[1]
rd = lambda n: gpd.read_file(os.path.join(d, n))
dist, sub, sub2, suco, ald = rd("District.shp"), rd("Subdistrict.shp"), rd("subdistricts.shp"), rd("Suco.shp"), rd("Aldeia.shp")
U = 32751
def norm(s): return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().strip()

print("## District table"); print(dist[["DISTCODE", "DISTNAME", "REGION"]].sort_values("DISTCODE").to_string(index=False))
print("\n## Name/case mismatches district names across layers")
dn = {norm(x) for x in dist.DISTNAME}; print("dist:", sorted(dist.DISTNAME)); print("sub DISTNAME:", sorted(sub.DISTNAME.unique())); print("suco DISTNAME:", sorted(suco.DISTNAME.unique()))
print("in suco not in dist (normalized):", {norm(x) for x in suco.DISTNAME} - dn)

print("\n## Code hierarchy checks")
print("sub SUBDSTCODE//100 == DISTCODE:", (sub.SUBDSTCODE // 100 == sub.DISTCODE).all())
print("suco SUCOCODE//100 == SUBDSTCODE mismatches:", int((suco.SUCOCODE // 100 != suco.SUBDSTCODE).sum()))
print(suco[suco.SUCOCODE // 100 != suco.SUBDSTCODE][["SUCOCODE", "SUCONAME", "SUBDSTCODE", "SUBDISTRCT", "DISTNAME"]].to_string())
print("suco SUBDSTCODE//100 == DISTCODE mismatches:", int((suco.SUBDSTCODE // 100 != suco.DISTCODE).sum()))
m = suco.merge(sub[["SUBDSTCODE", "SUBDISTRCT", "DISTNAME"]], on="SUBDSTCODE", how="left", suffixes=("", "_sub"))
mm = m[(m.SUBDISTRCT.map(norm) != m.SUBDISTRCT_sub.map(norm)) | (m.DISTNAME.map(norm) != m.DISTNAME_sub.map(norm))]
print("suco rows whose names disagree with Subdistrict for same code:", len(mm)); print(mm[["SUCOCODE", "SUCONAME", "SUBDSTCODE", "SUBDISTRCT", "SUBDISTRCT_sub", "DISTNAME", "DISTNAME_sub"]].drop_duplicates("SUBDSTCODE").to_string())

print("\n## Suco multi-feature codes (same SUCOCODE >1 rows)")
g = suco.groupby("SUCOCODE").filter(lambda x: len(x) > 1)
g = g.assign(km2=g.to_crs(U).area / 1e6)
print(g[["SUCOCODE", "SUCONAME", "SUBDISTRCT", "DISTNAME", "POLYGON_HA", "km2"]].sort_values("SUCOCODE").to_string())
print("\n## Suco duplicate names (different codes)")
nm = suco.drop_duplicates("SUCOCODE"); dd = nm[nm.SUCONAME.map(norm).duplicated(keep=False)].sort_values("SUCONAME")
print(dd[["SUCONAME", "SUCOCODE", "SUBDISTRCT", "DISTNAME"]].to_string())
print("\n## Suco code gaps per subdistrict (codes 1..max not present)")
gaps = []
for sc, grp in nm.groupby("SUBDSTCODE"):
    nums = sorted(grp.SUCOCODE % 100); missing = sorted(set(range(1, max(nums) + 1)) - set(nums))
    if missing: gaps.append((sc, grp.SUBDISTRCT.iloc[0], missing))
print(gaps)
print("unique suco codes:", nm.SUCOCODE.nunique(), "unique (name,subdist):", nm.assign(n=nm.SUCONAME.map(norm)).drop_duplicates(["n", "SUBDSTCODE"]).shape[0])
print("POLYGON_HA vs computed ha: median abs diff %:", float(np.median(np.abs(suco.POLYGON_HA - suco.to_crs(U).area / 1e4) / (suco.to_crs(U).area / 1e4) * 100)))

print("\n## subdistricts.shp (used by importer) vs Subdistrict.shp")
print("split names:", sub2[sub2.SUBDISTR.duplicated(keep=False)].assign(km2=lambda x: x.to_crs(U).area / 1e6)[["SUBDISTR", "NEWSBDCODE", "km2"]].to_string())
s2 = sub2.dissolve("NEWSBDCODE").reset_index()
j = s2.merge(sub[["SUBDSTCODE", "SUBDISTRCT", "geometry"]], left_on="NEWSBDCODE", right_on="SUBDSTCODE", how="outer", indicator=True)
print("code join:", j._merge.value_counts().to_dict())
j = j[j._merge == "both"]
diffs = []
for _, r in j.iterrows():
    a = gpd.GeoSeries([r.geometry_x], crs=4326).to_crs(U).iloc[0]; b = gpd.GeoSeries([r.geometry_y], crs=4326).to_crs(U).iloc[0]
    diffs.append((r.NEWSBDCODE, r.SUBDISTR, r.SUBDISTRCT, round(a.symmetric_difference(b).area / 1e6, 4), norm(r.SUBDISTR) == norm(r.SUBDISTRCT)))
df = pd.DataFrame(diffs, columns=["code", "subdistricts", "Subdistrict", "symdiff_km2", "name_eq"])
print("max symdiff km2:", df.symdiff_km2.max(), "| name mismatches:"); print(df[~df.name_eq].to_string())
print(df.sort_values("symdiff_km2", ascending=False).head(5).to_string())

print("\n## Topology: suco coverage vs district / subdistrict")
uS, uD, uB = [unary_union(x.to_crs(U).geometry) for x in (suco, dist, sub)]
print("suco∪ area %.2f, district∪ %.2f, subdistrict∪ %.2f km2" % (uS.area / 1e6, uD.area / 1e6, uB.area / 1e6))
print("symdiff suco∪ vs district∪ km2: %.4f" % (uS.symmetric_difference(uD).area / 1e6))
# overlaps between sucos
sp = suco.to_crs(U); sj = gpd.sjoin(sp, sp, predicate="overlaps")
sj = sj[sj.index < sj.index_right]
ov = [(sp.loc[i].SUCONAME, sp.loc[k].SUCONAME, sp.loc[i].geometry.intersection(sp.loc[k].geometry).area) for i, k in zip(sj.index, sj.index_right)]
ov = [o for o in ov if o[2] > 1]
print("suco pairs overlapping >1 m2:", len(ov), "total m2:", round(sum(o[2] for o in ov), 1), sorted(ov, key=lambda o: -o[2])[:5])
# suco containment in its subdistrict
spc = sp.copy(); spc["pt"] = spc.representative_point()
bj = gpd.sjoin(spc.set_geometry("pt"), sub.to_crs(U)[["SUBDSTCODE", "geometry"]].rename(columns={"SUBDSTCODE": "sp_sub"}), predicate="within")
print("suco rep-point falls in subdistrict with different code:", int((bj.SUBDSTCODE != bj.sp_sub).sum()))
print("holes/gaps: district∪ interior rings count:", sum(len(p.interiors) for p in (uD.geoms if uD.geom_type == "MultiPolygon" else [uD])))
print("parts of country (district∪):", len(uD.geoms) if uD.geom_type == "MultiPolygon" else 1)

print("\n## Aldeia")
print("Descriptio full sample:", ald.Descriptio.iloc[0][:600])
print("Dist_Code non-null rows:"); print(ald[ald.Dist_Code.notna()][["Name", "Dist_Code"]].to_string())
ap = ald.to_crs(U)
aj = gpd.sjoin(ap, sp[["SUCOCODE", "SUCONAME", "SUBDSTCODE", "DISTCODE", "geometry"]], predicate="within", how="left")
print("aldeia points outside every suco polygon:", int(aj.SUCOCODE.isna().sum()))
out = aj[aj.SUCOCODE.isna()].copy()
if len(out):
    dists = out.geometry.apply(lambda p: sp.distance(p).min())
    print("  distance to nearest suco (m): min %.0f median %.0f max %.0f" % (dists.min(), dists.median(), dists.max()))
    print(out.assign(dist_m=dists.round())[["Name", "dist_m"]].sort_values("dist_m", ascending=False).head(10).to_string())
print("sucos with zero aldeia points:", int(len(set(nm.SUCOCODE) - set(aj.SUCOCODE.dropna().astype(int)))))
per = aj.groupby("SUCOCODE").size(); print("aldeias per suco: min %d median %d max %d" % (per.min(), per.median(), per.max()))
print("aldeia points per district (spatial):", aj.groupby("DISTCODE").size().to_dict())
dupn = aj.assign(n=aj.Name.map(norm)).groupby(["SUCOCODE", "n"]).size()
print("same aldeia name repeated within same suco (spatial):", int((dupn > 1).sum()), "groups;", dupn[dupn > 1].head(15).to_dict())
# close points with same name
from scipy.spatial import cKDTree
xy = np.c_[ap.geometry.x, ap.geometry.y]; t = cKDTree(xy); pairs = t.query_pairs(50)
print("aldeia point pairs within 50 m:", len(pairs), "of which same name:", sum(norm(ald.Name[i]) == norm(ald.Name[k]) for i, k in pairs))
print("names with odd characters:", sorted({n for n in ald.Name if re.search(r"[^A-Za-z \-'/().çãéíóúâêôÇ]", n)})[:30])
print("names leading/trailing spaces:", int((ald.Name != ald.Name.str.strip()).sum()), "| suco:", int((suco.SUCONAME != suco.SUCONAME.str.strip()).sum()))
print("aldeia names all-caps:", int((ald.Name == ald.Name.str.upper()).sum()))
