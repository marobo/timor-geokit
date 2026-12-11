import sys, os, geopandas as gpd
from shapely.geometry import Point
h, r = sys.argv[1], sys.argv[2]; U = 32751
a1 = gpd.read_file(os.path.join(h, "tls_admin1.shp")); a2 = gpd.read_file(os.path.join(h, "tls_admin2.shp")); a3 = gpd.read_file(os.path.join(h, "tls_admin3.shp"))
ald = gpd.read_file(os.path.join(r, "Aldeia.shp"))
print(a1[a1.adm1_name=="Ainaro"][["adm1_pcode","adm1_srcid","area_sqkm"]].to_string(), a1[a1.adm1_name=="Ainaro"].geometry.iloc[0].bounds)
print(a2[a2.adm1_name=="Ainaro"][["adm2_pcode","adm2_srcid","adm2_name","area_sqkm"]].to_string())
print(a3[a3.adm2_pcode=="TLS.001.001"][["adm3_pcode","adm3_srcid","adm3_name","area_sqkm"]].to_string())
s = a3[a3.adm3_pcode=="TLS.001.001.001"]
pts = gpd.sjoin(ald, s, predicate="within"); print("aldeia pts in Ainaro suco:", pts.Name.tolist(), [(round(g.x,5), round(g.y,5)) for g in pts.geometry][:3])
for lon, lat in [(125.5786, -8.5536), (125.5089, -8.9926)]:
    p = gpd.GeoDataFrame(geometry=[Point(lon, lat)], crs=4326)
    j = gpd.sjoin(p, a3, predicate="within"); print((lon,lat), j[["adm3_name","adm3_pcode","adm2_name","adm1_name"]].to_dict("records"))
    d = ald.to_crs(U).distance(p.to_crs(U).geometry.iloc[0]); i = d.idxmin(); print("  nearest aldeia point:", ald.Name[i], round(d[i]))
