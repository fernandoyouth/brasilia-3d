#!/usr/bin/env python3
"""Agrupa imóveis funcionais por projeção (lote) e prepara volumes de destaque para o Blender."""
import os, json, collections, numpy as np
from shapely.geometry import shape, mapping
from shapely.strtree import STRtree
D = os.path.expanduser("~/Brasilia3D/data"); S = os.path.expanduser("~/Brasilia3D/scene")
recs = json.load(open(f"{D}/imoveis_funcionais/funcionais_geo.json"))
meta = json.load(open(f"{S}/meta.json")); X0, Y0 = meta["origem"]
env = json.load(open(f"{D}/envelope.json"))
t = np.load(f"{S}/terrain.npz"); Z = t["Z"]; tx0, ty0, R = float(t["x0"]), float(t["y0"]), float(t["res"])
def zg(x, y):
    j = min(max((x - X0 - tx0)/R, 0), Z.shape[1]-1.001); i = min(max((y - Y0 - ty0)/R, 0), Z.shape[0]-1.001)
    return float(Z[int(i), int(j)])
eds = [f for f in json.load(open(f"{D}/edificacoes.geojson"))["features"] if f["geometry"]]
eg = [shape(f["geometry"]) for f in eds]; tree = STRtree(eg)
grupos = {}
for r in recs:
    if "x" not in r: continue
    k = r["lote"]
    g = grupos.setdefault(k, {"lote": k, "geom": r["lote_geom"], "orgaos": collections.Counter(), "situacao": collections.Counter(), "n": 0})
    g["orgaos"][r["orgao"]] += 1; g["situacao"][r["situacao"]] += 1; g["n"] += 1
out, fora = [], 0
for k, g in grupos.items():
    lot = shape(g["geom"]).buffer(0); c = lot.centroid
    if not (env[0] <= c.x <= env[2] and env[1] <= c.y <= env[3]): fora += g["n"]; continue
    idx = tree.query(lot, predicate="intersects")
    hs = [eds[i]["properties"].get("ed_alt_aprox") or 0 for i in idx if eg[i].intersection(lot).area > 0.3*eg[i].area]
    foot = [eg[i] for i in idx if eg[i].intersection(lot).area > 0.3*eg[i].area]
    poly = max(foot, key=lambda p: p.area) if foot else lot
    poly = poly.convex_hull if poly.geom_type != "Polygon" else poly
    ring = [[x - X0, y - Y0] for x, y in list(poly.exterior.coords)[:-1]]
    org = g["orgaos"].most_common(1)[0][0]
    out.append({"lote": k, "ring": ring, "h": max(hs) if hs else 18.0, "z": zg(c.x, c.y), "orgao": org,
                "orgaos": dict(g["orgaos"]), "situacao": dict(g["situacao"]), "n": g["n"],
                "vagos": g["situacao"].get("Vago", 0), "c": [c.x - X0, c.y - Y0]})
json.dump(out, open(f"{S}/funcionais.json", "w"), ensure_ascii=False)
print("projeções no modelo:", len(out), "| unidades:", sum(o["n"] for o in out), "| unidades fora da área do modelo:", fora)
print(collections.Counter(o["orgao"] for o in out), "| projeções com vago:", sum(1 for o in out if o["vagos"]))
print("mistas (mais de um órgão):", sum(1 for o in out if len(o["orgaos"]) > 1))
