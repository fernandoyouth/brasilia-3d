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
# Ministérios: o cadastro traz cada fileira como um polígono só. Refaço as lâminas (102 x 17 m, a cada 93 m,
# perpendiculares ao eixo) a partir das projeções registradas (EMI BL ...) e completo as que faltam onde o
# polígono do cadastro tem prédio; o resto do polígono vira anexos mais baixos.
import math as _m
from shapely.geometry import Polygon as _Poly, Point as _Pt
TH = _m.radians(-17.3); UU = np.array([_m.cos(TH), _m.sin(TH)]); VV = np.array([-UU[1], UU[0]]); CN = np.array([2571.0, -263.0])
edf = json.load(open(f"{H}/data/edificacoes.geojson"))["features"]
merg = [(_shape(f["geometry"]), f["properties"]) for f in edf if (f["properties"].get("ed_nome") or "").upper() == "MINISTÉRIOS"]
emi = {(f["properties"].get("pu_end_usual") or ""): _shape(f["geometry"]) for f in lotes if (f["properties"].get("pu_end_usual") or "").startswith("EMI BL")}
def emi_em(u, v):
    for nome, g in emi.items():
        c = np.array(g.centroid.coords[0]) - (190600, 8251400) - CN
        if abs(c @ UU - u) < 20 and abs(c @ VV - v) < 30: return nome, g
    return None, None
blocos_min, anexos_min = [], []
for g, p in merg:
    hb = float(p.get("ed_alt_aprox") or 43)
    a = np.array(g.exterior.coords) - (190600, 8251400) - CN
    vrow = 192 if (a @ VV).mean() > 0 else -220
    us = a @ UU
    lam = []
    for k in range(-6, 12):
        u = -993 + 93 * k
        if u < us.min() - 10 or u > us.max() + 10: continue
        nome, lg = emi_em(u, vrow)
        if lg is None:
            c = CN + UU * u + VV * vrow + (190600, 8251400)
            if not g.buffer(5).contains(_Pt(*c)): continue
            cs = [c + UU * du + VV * dv for du, dv in ((-8.5, -51), (8.5, -51), (8.5, 51), (-8.5, 51))]
            lg = _Poly(cs); nome = "Ministério (lâmina sem projeção registrada)"
        lam.append(lg)
        r = [[round(x - 190600, 1), round(y - 8251400, 1)] for x, y in lg.exterior.coords]
        cc = np.array(r).mean(0)
        blocos_min.append({"e": nome.replace("EMI BL", "Esplanada dos Ministérios, Bloco"), "z": chao(*cc), "h": round(hb, 1), "r": r})
    resto = g.difference(_uu([x.buffer(1.5) for x in lam]))
    # anexos só do lado de fora das lâminas (atrás de cada fileira), não entre elas
    sg = 1 if vrow > 0 else -1
    v_in = vrow + sg * 54
    fora = _Poly([tuple(CN + UU * u + VV * v + (190600, 8251400)) for u, v in ((-2500, v_in), (800, v_in), (800, v_in + sg * 900), (-2500, v_in + sg * 900))])
    resto = resto.intersection(fora)
    for pp in (resto.geoms if hasattr(resto, "geoms") else [resto]):
        if pp.area < 300: continue
        r = [[round(x - 190600, 1), round(y - 8251400, 1)] for x, y in pp.simplify(1).exterior.coords]
        cc = np.array(r).mean(0)
        anexos_min.append({"z": chao(*cc), "h": 14, "r": r})
print("ministerios: laminas", len(blocos_min), "anexos", len(anexos_min))
# gramado da Esplanada (canteiro central, aproximado: 100 m para cada lado do eixo, da Catedral ao Congresso)
gram = {"nu": 48, "nv": 8, "v": []}
for i in range(gram["nv"] + 1):
    for j in range(gram["nu"] + 1):
        u = -1260 + (930 * j / gram["nu"]); v = -100 + 200 * i / gram["nv"]
        x, y = CN + UU * u + VV * v
        gram["v"].append([round(float(x), 1), round(float(y), 1), round(chao(x, y) + 0.5, 2)])
# ciclovias (IDE-DF, Sistema Cicloviário) na área tombada + 1,5 km
cic = []
area_c = _uu([_shape(f["geometry"]) for f in json.load(open(f"{H}/data/area_tombada.geojson"))["features"]]).buffer(1500)
for f in json.load(open(f"{H}/data/ciclovias.geojson"))["features"]:
    g = f["geometry"]
    if not g: continue
    gg = _shape(g).intersection(area_c)
    if gg.is_empty: continue
    p = f["properties"]
    for ln in (gg.geoms if hasattr(gg, "geoms") else [gg]):
        if ln.geom_type != "LineString" or ln.length < 15: continue
        ln = ln.simplify(1.5)
        pts = [[round(x - 190600, 1), round(y - 8251400, 1), round(chao(x - 190600, y - 8251400), 1)] for x, y in ln.coords]
        cic.append({"t": p.get("cvia_tipologia") or "", "n": p.get("cvia_nome_trecho") or "", "a": p.get("cvia_ano_construcao") or "",
                    "km": round(ln.length / 1000, 2), "p": pts})
print("ciclovias", len(cic), round(sum(c["km"] for c in cic), 1), "km")
out = {"lago": lago, "ciclovias": cic, "ministerios": {"blocos": blocos_min, "anexos": anexos_min}, "gramado": gram, "congresso": cong, "forcas": forcas, "unb": {"blocos": unb_b, "quadras": unb_q, "q207": q207}, "plano": plano, "populacao": pop, "gabarito": gab}
p = f"{H}/renders/pagina/web/dados.json"
json.dump(out, open(p, "w"), ensure_ascii=False, separators=(",", ":"))
print("ok", len(pop), len(gab), os.path.getsize(p) / 1e3, "kB")
