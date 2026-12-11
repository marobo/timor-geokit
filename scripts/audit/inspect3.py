import sys, os, glob, unicodedata
import geopandas as gpd, pandas as pd, numpy as np
d = sys.argv[1]
def norm(s): return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().strip()
for f in sorted(glob.glob(os.path.join(d, "*.dbf"))):
    b = open(f, "rb").read(32)
    print(os.path.basename(f), "LDID byte=0x%02x" % b[29], "| .cpg present:", os.path.exists(f[:-4] + ".cpg"))
raw = open(os.path.join(d, "subdistricts.dbf"), "rb").read()
i = raw.find(b"LIQUI"); print("raw bytes LIQUI..:", raw[i:i + 9])
U = 32751
suco = gpd.read_file(os.path.join(d, "Suco.shp")); ald = gpd.read_file(os.path.join(d, "Aldeia.shp")); sub = gpd.read_file(os.path.join(d, "Subdistrict.shp"))
print("Aldeia Descriptio lengths:", ald.Descriptio.str.len().describe().to_dict())
print("\nSubdistricts list:"); print(sub.sort_values("SUBDSTCODE")[["SUBDSTCODE", "SUBDISTRCT", "DISTNAME"]].to_string(index=False))
print("\nAtauro sucos:", sorted(suco[suco.SUBDSTCODE == 604].SUCONAME.unique()))
print("Oecusse sucos count:", suco[suco.DISTCODE == 12].SUCOCODE.nunique())
print("sucos per district:", suco.drop_duplicates("SUCOCODE").groupby("DISTNAME").size().to_dict())
# aldeia same-name-within-suco distances
ap = ald.to_crs(U); sp = suco.to_crs(U)
aj = gpd.sjoin(ap, sp[["SUCOCODE", "SUCONAME", "geometry"]], predicate="within")
aj["n"] = aj.Name.map(norm)
ds = []
for (sc, n), g in aj.groupby(["SUCOCODE", "n"]):
    if len(g) > 1:
        pts = list(g.geometry); ds.append(min(pts[0].distance(p) for p in pts[1:]))
print("\nsame-name aldeia-in-suco pair distances (m): ", np.round(np.percentile(ds, [0, 25, 50, 75, 100])))
print("aldeia names appearing in >1 suco:", int((aj.groupby("n").SUCOCODE.nunique() > 1).sum()))
noal = sorted(set(suco.SUCOCODE) - set(aj.SUCOCODE))
print("sucos without aldeia points:", suco[suco.SUCOCODE.isin(noal)].drop_duplicates("SUCOCODE")[["SUCOCODE", "SUCONAME", "SUBDISTRCT"]].to_string(index=False))
# coordinate precision
x = ald.geometry.x.astype(str).str.split(".").str[1].str.len(); print("aldeia coord decimals:", x.describe().to_dict())
# shapefile parts / vertex density
print("suco vertices median per feature:", int(np.median(suco.geometry.apply(lambda g: len(g.exterior.coords)))))
print("aldeia Name dup by attributes only: ", int(ald.Name.duplicated().sum()))
