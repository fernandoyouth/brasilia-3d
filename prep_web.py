#!/usr/bin/env python3
"""Dados compactos para o mapa 3D na web: plano de Lúcio Costa, população 2010 por setor e gabarito das SQ.
Coordenadas locais (x leste, y norte, z altitude) com a origem do modelo; z do chão pelo terrain.npz."""
import json, os
import numpy as np
H = os.path.expanduser("~/Brasilia3D")
T = np.load(f"{H}/scene/terrain.npz")
Z, x0, y0, res = T["Z"], float(T["x0"]), float(T["y0"]), float(T["res"])


def chao(x, y):
    j = (x - x0) / res; i = (y - y0) / res
    i0, j0 = int(np.clip(np.floor(i), 0, Z.shape[0] - 2)), int(np.clip(np.floor(j), 0, Z.shape[1] - 2))
    fi, fj = np.clip(i - i0, 0, 1), np.clip(j - j0, 0, 1)
    z = (Z[i0, j0] * (1 - fi) * (1 - fj) + Z[i0 + 1, j0] * fi * (1 - fj) + Z[i0, j0 + 1] * (1 - fi) * fj + Z[i0 + 1, j0 + 1] * fi * fj)
    return round(float(z), 1)


# conferência: base do bloco C da 309 Sul
d = next(x for x in json.load(open(f"{H}/scene/congresso.json")) if x["endereco"] == "SQS 309 BL C")
c = np.array(d["ring"]).mean(0)
print("conferencia z", d["z"], chao(*c))

r2 = lambda a: [round(float(v), 1) for v in a]
PL = json.load(open(f"{H}/scene/plano.json"))
plano = {"eixo_monumental": [r2(p) for p in PL["eixo_monumental"][::2]],
         "eixo_rodoviario": [r2(p) for p in PL["eixo_rodoviario"][::2]],
         "triangulo": [r2(p) for p in PL["triangulo"]],
         "escalas": {k: [[r2(p) for p in anel[::3]] for anel in v["aneis"]] for k, v in PL["escalas"].items()}}
pop = []
for s in json.load(open(f"{H}/scene/populacao.json")):
    if s["pop"] <= 0:
        continue
    for r in s["rings"]:
        r = np.array(r); cc = r.mean(0)
        pop.append({"p": s["pop"], "d": s["dens"], "z": chao(*cc), "r": [r2(v) for v in r[::max(1, len(r) // 40)]]})
moda = {100: 8, 200: 9, 300: 8, 400: 4}
gab = []
for b in json.load(open(f"{H}/scene/gabarito_sq.json"))["blocos"]:
    dd = b["pav"] - moda[b["faixa"]]
    if abs(dd) < 2:
        continue
    cc = np.array(b["ring"]).mean(0)
    gab.append({"e": b["end"], "pav": b["pav"], "regua": moda[b["faixa"]], "h": round(b.get("alt") or 3 * b["pav"], 1),
                "z": chao(*cc), "r": [r2(v) for v in b["ring"]]})
from shapely.geometry import shape
from shapely.ops import unary_union
lg = unary_union([shape(f["geometry"]) for f in json.load(open(f"{H}/data/lagos.geojson"))["features"]]).simplify(6)
polys = [lg] if lg.geom_type == "Polygon" else list(lg.geoms)
polys = [p for p in polys if p.area > 2e5]
X0, Y0 = 190600, 8251400
loc = lambda cs: [[round(x - X0 if abs(x) > 1e5 else x, 1), round(y - Y0 if abs(y) > 1e6 else y, 1)] for x, y in cs]
lago = [[loc(p.exterior.coords)] + [loc(h.coords) for h in p.interiors] for p in polys]
print("lago", len(lago), sum(len(p[0]) for p in lago))
# imóveis do Congresso (Câmara e Senado já publicam) — só endereço do bloco
cong = []
for d in json.load(open(f"{H}/scene/congresso.json")):
    cong.append({"casa": d["casa"], "e": d["endereco"], "cat": d.get("categoria", ""), "h": round(d.get("h") or 18, 1),
                 "z": round(d["z"], 1), "r": [r2(v) for v in d["ring"]]})
# Forças Armadas: só blocos citados como PNR em fontes públicas das próprias Forças (amostra, não inventário)
FORCAS = [("Exército", "SQS 209 BL G", "Comando Militar do Planalto, notícia de entrega de PNR revitalizados (jan/2022)"),
          ("Exército", "SQS 209 BL I", "Comando Militar do Planalto, notícia de entrega de PNR revitalizados (jan/2022)"),
          ("Marinha", "SQS 113 BL G", "Com7ºDN, Notícias do Cerrado nº 24 (censo ocupacional dos PNR, 2025)"),
          ("Marinha", "SQS 113 BL I", "Com7ºDN, Notícias do Cerrado nº 24 (censo ocupacional dos PNR, 2025)")]
from shapely.geometry import shape as _shape
lotes = json.load(open(f"{H}/data/lotes_registrados.geojson"))["features"]
forcas = []
for forca, end, fonte in FORCAS:
    q, bl = end.split(" BL ")
    alvo = [f for f in lotes if (f["properties"].get("pu_end_usual") or "").upper().endswith(f"{q} BL {bl}") or
            (f["properties"].get("pu_end_usual") or "").upper().endswith(f"{q} BLOCO {bl}")]
    if not alvo:
        print("nao achei", end); continue
    g = _shape(alvo[0]["geometry"]); g = g if g.geom_type == "Polygon" else max(g.geoms, key=lambda x: x.area)
    ring = [[x - 190600, y - 8251400] for x, y in g.exterior.coords]
    cc = np.array(ring).mean(0)
    forcas.append({"f": forca, "e": end, "fonte": fonte, "h": 22, "z": chao(*cc), "r": [r2(v) for v in ring]})
print("congresso", len(cong), "forcas", len(forcas))
# UnB: blocos confirmados nas ofertas da Fila Virtual da SPI/UnB (ago-out/2026) e quadras citadas pela própria UnB
import re as _re
from shapely.ops import unary_union as _uu
UNB_BLOCOS = {"SQN 109": "IJ", "SQN 212": "CEFI", "SQN 214": "BCEFIJK", "SQN 310": "EG"}
UNB_QUADRAS = [("SQN 205", "imóveis funcionais para servidores"), ("SQN 206", "imóveis funcionais para servidores"),
               ("SQN 107", "imóveis para locação (citada pela UnB)")]
def lote(end):
    for f in lotes:
        e = (f["properties"].get("pu_end_usual") or "").upper()
        if e.endswith(end):
            g = _shape(f["geometry"]); return g if g.geom_type == "Polygon" else max(g.geoms, key=lambda x: x.area)
def loc_ring(g):
    return [[round(x - 190600, 1), round(y - 8251400, 1)] for x, y in g.exterior.coords]
unb_b = []
for q, bls in UNB_BLOCOS.items():
    for bl in bls:
        g = lote(f"{q} BL {bl}")
        if g is None: print("unb nao achei", q, bl); continue
        r = loc_ring(g); cc = np.array(r).mean(0)
        unb_b.append({"e": f"{q} BL {bl}", "z": chao(*cc), "h": 22, "r": r})
def quadra(q):
    gs = [_shape(f["geometry"]) for f in lotes if _re.search(r"\b" + q + r" BL\b", (f["properties"].get("pu_end_usual") or "").upper())]
    return _uu(gs).convex_hull.buffer(28) if gs else None
unb_q = []
for q, desc in UNB_QUADRAS:
    g = quadra(q)
    if g is None: print("unb quadra nao achei", q); continue
    r = loc_ring(g.simplify(3)); cc = np.array(r).mean(0)
    unb_q.append({"e": q, "desc": desc, "z": chao(*cc), "r": r})
g206, g208 = quadra("SQN 206"), quadra("SQN 208")
q207 = None
if g206 is not None and g208 is not None:
    c = (np.array(g206.centroid.coords[0]) + np.array(g208.centroid.coords[0])) / 2 - (190600, 8251400)
    q207 = {"c": [round(float(c[0]), 1), round(float(c[1]), 1)], "z": chao(*c)}
print("unb blocos", len(unb_b), "quadras", len(unb_q), "q207", q207)
out = {"lago": lago, "congresso": cong, "forcas": forcas, "unb": {"blocos": unb_b, "quadras": unb_q, "q207": q207}, "plano": plano, "populacao": pop, "gabarito": gab}
p = f"{H}/renders/pagina/web/dados.json"
json.dump(out, open(p, "w"), ensure_ascii=False, separators=(",", ":"))
print("ok", len(pop), len(gab), os.path.getsize(p) / 1e3, "kB")
