import sys, os, geopandas as gpd
h, r = sys.argv[1], sys.argv[2]; U = 32751
a3 = gpd.read_file(os.path.join(h, "tls_admin3.shp")).to_crs(U); s = gpd.read_file(os.path.join(r, "Suco.shp")).dissolve("SUCOCODE").reset_index().to_crs(U)
a3["code"] = a3.adm3_srcid.str[2:].astype(int)
m = s.merge(a3[["code", "adm3_name", "adm3_pcode", "geometry"]], left_on="SUCOCODE", right_on="code", how="outer", indicator=True)
print("srcid<->SUCOCODE join:", m._merge.value_counts().to_dict())
m = m[m._merge == "both"]
m["sd"] = [a.symmetric_difference(b).area / 1e6 for a, b in zip(m.geometry_x, m.geometry_y)]
m["ra"] = gpd.GeoSeries(m.geometry_x).area / 1e6; m["ha"] = gpd.GeoSeries(m.geometry_y).area / 1e6
print("per-suco symdiff km2: median %.4f max %.3f; sucos with >0.1 km2 diff: %d" % (m.sd.median(), m.sd.max(), (m.sd > 0.1).sum()))
print(m.sort_values("sd", ascending=False)[["SUCOCODE", "SUCONAME", "ra", "ha", "sd"]].head(8).round(3).to_string(index=False))
print("HDX parts for Sabuli/Tirilolo/Tutuala/Fatumaquerec:", {n: (len(g.geoms) if g.geom_type == "MultiPolygon" else 1) for n, g in zip(a3.adm3_name, a3.geometry) if n in ("Sabuli", "Tirilolo", "Tutuala", "Fatumaquerec")})
a1 = gpd.read_file(os.path.join(h, "tls_admin1.shp")); print("HDX adm1 names:", sorted(a1.adm1_name))
a2 = gpd.read_file(os.path.join(h, "tls_admin2.shp")); print("HDX adm2 Covalima:", sorted(a2[a2.adm1_name=="Covalima"].adm2_name))
