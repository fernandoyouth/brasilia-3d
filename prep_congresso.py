#!/usr/bin/env python3
import os, json, numpy as np
from shapely.geometry import shape
from shapely.strtree import STRtree
D = os.path.expanduser("~/Brasilia3D/data"); S = os.path.expanduser("~/Brasilia3D/scene")
recs = json.load(open(f"{D}/imoveis_funcionais/congresso_geo.json"))
X0, Y0 = json.load(open(f"{S}/meta.json"))["origem"]
t = np.load(f"{S}/terrain.npz"); Z = t["Z"]; tx0, ty0, R = float(t["x0"]), float(t["y0"]), float(t["res"])
def zg(x, y):
    j = min(max((x - X0 - tx0)/R, 0), Z.shape[1]-1.001); i = min(max((y - Y0 - ty0)/R, 0), Z.shape[0]-1.001); return float(Z[int(i), int(j)])
eds = [f for f in json.load(open(f"{D}/edificacoes.geojson"))["features"] if f["geometry"]]
eg = [shape(f["geometry"]) for f in eds]; tree = STRtree(eg)
def item(casa, end, cat, fonte, poly, h):
    poly = poly if poly.geom_type == "Polygon" else poly.convex_hull; c = poly.centroid
    return {"casa": casa, "endereco": end, "categoria": cat, "fonte": fonte, "h": h, "z": zg(c.x, c.y),
            "ring": [[x - X0, y - Y0] for x, y in list(poly.exterior.coords)[:-1]], "c": [c.x - X0, c.y - Y0]}
out = []
for r in recs:
    lot = shape(r["lote_geom"]).buffer(0)
    idx = [i for i in tree.query(lot, predicate="intersects") if eg[i].intersection(lot).area > 0.3*eg[i].area]
    poly = max((eg[i] for i in idx), key=lambda p: p.area) if idx else lot
    h = max((eds[i]["properties"].get("ed_alt_aprox") or 0 for i in idx), default=18.0)
    out.append(item(r["casa"], r["endereco"], r["categoria"], r["fonte"], poly, h))
for nome, casa, cat in (("RESIDÊNCIA OFICIAL CÂMARA DOS DEPUTADOS", "Câmara", "residência oficial da Presidência da Câmara"),
                        ("RESIDÊNCIA OFICIAL DO SENADO", "Senado", "residência oficial da Presidência do Senado")):
    for f, gm in zip(eds, eg):
        if (f["properties"].get("ed_nome") or "").strip().upper() == nome:
            out.append(item(casa, nome.title(), cat, "Cadastro de edificações IDE-DF (nome do prédio)", gm, f["properties"].get("ed_alt_aprox") or 6.0))
json.dump(out, open(f"{S}/congresso.json", "w"), ensure_ascii=False)
print(len(out), "itens;", sum(1 for o in out if o["casa"] == "Câmara"), "Câmara,", sum(1 for o in out if o["casa"] == "Senado"), "Senado")
