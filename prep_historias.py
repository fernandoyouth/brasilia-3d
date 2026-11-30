#!/usr/bin/env python3
"""Histórias com dados.
1) Gabarito das superquadras: regra (Portaria Iphan 166/2016, mantida pelo PPCUB, LC 1.041/2024):
   6 pavimentos sobre pilotis nas SQ 100, 200 e 300; 3 pavimentos sobre pilotis nas SQ 400.
   Real: número de pavimentos (ed_num_pav) do cadastro de edificações da IDE-DF, por bloco (lote registrado).
2) População: Censo 2010 por setor censitário (IDE-DF/IPEDF), recortada pela Área Tombada.
Saídas: scene/gabarito_sq.json, scene/populacao.json, renders/pagina/historias_resumo.json"""
import json, re, os, collections
import numpy as np
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely.strtree import STRtree

H = os.path.expanduser("~/Brasilia3D")
D = f"{H}/data"
X0, Y0 = 190600, 8251400
meta = json.load(open(f"{H}/scene/meta.json")) if os.path.exists(f"{H}/scene/meta.json") else {}
tomb = unary_union([shape(f["geometry"]) for f in json.load(open(f"{D}/area_tombada.geojson"))["features"]])
T = prep(tomb)

# ---------- 1) gabarito ----------
lotes = [f for f in json.load(open(f"{D}/lotes_registrados.geojson"))["features"]]
RX = re.compile(r"\bSQ(?:D)?([SN])\s*(\d{3})\s+BL(?:OCO)?\s*([A-Z0-9]+)")
blocos = []
for f in lotes:
    e = (f["properties"].get("pu_end_usual") or "").upper()
    m = RX.search(e)
    if not m:
        continue
    g = shape(f["geometry"])
    if not T.contains(g.representative_point()):
        continue
    asa, q, bl = m.groups()
    faixa = int(q) // 100 * 100
    if faixa not in (100, 200, 300, 400):
        continue
    blocos.append({"end": f"SQ{asa} {q} BL {bl}", "asa": asa, "quadra": int(q), "faixa": faixa, "g": g})
ed = json.load(open(f"{D}/edificacoes.geojson"))["features"]
eg = [shape(f["geometry"]) for f in ed]
tree = STRtree(eg)
for b in blocos:
    idx = tree.query(b["g"])
    best, area = None, 0
    for i in idx:
        a = eg[i].intersection(b["g"]).area
        if a > area:
            best, area = i, a
    if best is None or area < 0.3 * min(eg[best].area, b["g"].area):
        b["pav"] = None
        continue
    p = ed[best]["properties"]
    b["pav"] = p.get("ed_num_pav")
    b["alt"] = p.get("ed_alt_aprox")
    b["ed_id"] = p.get("objectid")
ok = [b for b in blocos if b.get("pav")]
regra = {100: 6, 200: 6, 300: 6, 400: 3}
dist = collections.defaultdict(collections.Counter)
for b in ok:
    dist[b["faixa"]][b["pav"]] += 1
print("blocos SQ na área tombada:", len(blocos), "com edificação casada:", len(ok))
for fx in (100, 200, 300, 400):
    print(fx, sorted(dist[fx].items()))
# o cadastro conta o térreo em pilotis como pavimento? mede pela moda de cada faixa
moda = {fx: dist[fx].most_common(1)[0][0] for fx in dist}
print("moda por faixa:", moda)
off = moda[100] - regra[100]           # deslocamento do cadastro (pilotis contado = 1)
out = []
for b in ok:
    lim = regra[b["faixa"]] + off
    c = np.array(b["g"].centroid.coords[0]) - (X0, Y0)
    out.append({"end": b["end"], "faixa": b["faixa"], "pav": b["pav"], "limite_cadastro": lim,
                "dif": b["pav"] - lim, "alt": b.get("alt"), "ed_id": b.get("ed_id"),
                "ring": (np.array(b["g"].exterior.coords if b["g"].geom_type == "Polygon" else
                                  max(b["g"].geoms, key=lambda x: x.area).exterior.coords) - (X0, Y0)).round(2).tolist(),
                "c": c.round(1).tolist()})
json.dump({"regra": regra, "deslocamento_cadastro": off, "blocos": out}, open(f"{H}/scene/gabarito_sq.json", "w"))
res_g = {
    "n_blocos": len(out),
    "por_faixa": {str(fx): dict(sorted(dist[fx].items())) for fx in (100, 200, 300, 400)},
    "acima": sum(1 for b in out if b["dif"] > 0), "abaixo": sum(1 for b in out if b["dif"] < 0),
    "igual": sum(1 for b in out if b["dif"] == 0), "deslocamento_cadastro": off,
    "acima_lista": sorted([(b["end"], b["pav"], b["limite_cadastro"]) for b in out if b["dif"] > 0])[:60],
}

# ---------- 2) população ----------
cs = json.load(open(f"{D}/censo_setores.geojson"))["features"]
pops = []
for f in cs:
    g = shape(f["geometry"])
    if not g.intersects(tomb):
        continue
    gi = g.intersection(tomb)
    if gi.area < 0.5 * g.area:
        continue
    p = f["properties"]
    pop = (p.get("h_total") or 0) + (p.get("m_total") or 0)
    idoso = (p.get("h_idoso") or 0) + (p.get("m_idoso") or 0)
    jovem = (p.get("h_jovem") or 0) + (p.get("m_jovem") or 0)
    ha = g.area / 1e4
    geoms = [g] if g.geom_type == "Polygon" else list(g.geoms)
    rings = [(np.array(x.exterior.coords) - (X0, Y0)).round(1).tolist() for x in geoms]
    pops.append({"setor": p.get("cd_geocodi"), "pop": pop, "ha": round(ha, 2), "dens": round(pop / ha, 1) if ha else 0,
                 "idosos": idoso, "jovens": jovem, "rings": rings})
tot = sum(x["pop"] for x in pops)
print("setores:", len(pops), "população:", tot)
json.dump(pops, open(f"{H}/scene/populacao.json", "w"))
dens = sorted(pops, key=lambda x: -x["dens"])
res_p = {"n_setores": len(pops), "populacao": tot,
         "area_ha": round(sum(x["ha"] for x in pops)),
         "setores_vazios": sum(1 for x in pops if x["pop"] == 0),
         "pct_area_vazia": round(100 * sum(x["ha"] for x in pops if x["pop"] == 0) / sum(x["ha"] for x in pops), 1),
         "dens_max": dens[0]["dens"], "idosos_pct": round(100 * sum(x["idosos"] for x in pops) / tot, 1)}
json.dump({"gabarito": res_g, "populacao": res_p}, open(f"{H}/renders/pagina/historias_resumo.json", "w"),
          ensure_ascii=False, indent=1)
print(json.dumps(res_p, ensure_ascii=False))
print({k: v for k, v in res_g.items() if k != "acima_lista"})
print(res_g["acima_lista"][:30])
