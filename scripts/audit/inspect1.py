import sys, glob, os, collections
import pyogrio, geopandas as gpd
from shapely.validation import explain_validity

d = sys.argv[1]
for shp in sorted(glob.glob(os.path.join(d, "*.shp"))):
    name = os.path.basename(shp)
    info = pyogrio.read_info(shp)
    print("=" * 80)
    print(name, "| features:", info["features"], "| geom:", info["geometry_type"],
          "| encoding:", info.get("encoding"), "| crs:", info["crs"])
    print("fields:", list(zip(info["fields"], info["dtypes"])))
    gdf = gpd.read_file(shp)
    print("bounds:", [round(x, 5) for x in gdf.total_bounds])
    print("geom types:", gdf.geom_type.value_counts(dropna=False).to_dict())
    print("null geoms:", int(gdf.geometry.isna().sum()), "empty:", int(gdf.geometry.is_empty.sum()))
    inv = gdf[~gdf.geometry.is_valid]
    print("invalid geoms:", len(inv))
    for i, r in inv.head(15).iterrows():
        print("   ", i, {c: r[c] for c in gdf.columns[:4] if c != "geometry"}, explain_validity(r.geometry)[:80])
    # duplicate geometries
    wkb = gdf.geometry.apply(lambda g: g.wkb if g is not None else None)
    dupg = wkb.duplicated(keep=False)
    print("duplicate geometries (rows):", int(dupg.sum()))
    attrs = [c for c in gdf.columns if c != "geometry"]
    print("fully duplicated attribute rows:", int(gdf[attrs].duplicated(keep=False).sum()))
    for c in attrs:
        s = gdf[c]
        nn = int(s.isna().sum()) + (int((s.astype(str).str.strip() == "").sum()) if s.dtype == object else 0)
        print(f"  {c:12s} dtype={s.dtype} nulls/blank={nn} unique={s.nunique()} sample={list(s.dropna().unique()[:6])}")
    # area for polygons in UTM 51S
    if gdf.geom_type.str.contains("Polygon").any():
        a = gdf.to_crs(32751).area / 1e6
        print("area km2: total=%.1f min=%.4f max=%.1f" % (a.sum(), a.min(), a.max()))
        print("vertex count total:", int(gdf.geometry.apply(lambda g: len(g.exterior.coords) if g.geom_type=="Polygon" else sum(len(p.exterior.coords) for p in g.geoms)).sum()))
