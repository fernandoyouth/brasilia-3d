#!/usr/bin/env python3
"""Tabela de prédios para o mapa web (ficha, busca, filtros e cores).
A ordem é a mesma do prep_scene.py: o índice aqui é o edif_id das malhas no Blender e o _id no GLB."""
import json, os, re
import numpy as np
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely.strtree import STRtree

H = os.path.expanduser("~/Brasilia3D")
D = f"{H}/data"
X0, Y0 = 190600, 8251400
load = lambda k: json.load(open(f"{D}/{k}.geojson"))["features"]
meta = json.load(open(f"{H}/scene/meta.json"))
ESC = meta["escalas"]
T = np.load(f"{H}/scene/terrain.npz"); Z, tx0, ty0, res = T["Z"], float(T["x0"]), float(T["y0"]), float(T["res"])


def chao(x, y):
    j = (x - tx0) / res; i = (y - ty0) / res
    i0, j0 = int(np.clip(np.floor(i), 0, Z.shape[0] - 2)), int(np.clip(np.floor(j), 0, Z.shape[1] - 2))
    fi, fj = np.clip(i - i0, 0, 1), np.clip(j - j0, 0, 1)
    return float(Z[i0, j0] * (1 - fi) * (1 - fj) + Z[i0 + 1, j0] * fi * (1 - fj) + Z[i0, j0 + 1] * (1 - fi) * fj + Z[i0 + 1, j0 + 1] * fi * fj)


tomb = unary_union([shape(f["geometry"]) for f in load("area_tombada")])
ptomb = prep(tomb.buffer(50))

# lotes registrados (endereço)
lotes = [(shape(f["geometry"]), (f["properties"].get("pu_end_usual") or "").strip()) for f in load("lotes_registrados") if f["geometry"]]
tl = STRtree([g for g, _ in lotes])
# PPCUB: territórios e unidades de preservação
up = [(shape(f["geometry"]), f["properties"]) for f in load("ppcub_up") if f["geometry"]]
tu = STRtree([g for g, _ in up])
TPS = sorted({p["tp"] for _, p in up}, key=lambda s: int(re.sub(r"\D", "", s) or 0))
TP_NOME = {p["tp"]: p["tp_título"] for _, p in up}
UPS = sorted({f'{p["tpup"]} · {p["up_título"]}' for _, p in up})

# imóveis marcados pela geometria (o endereço do lote pode vir como PJ ou BL)
from shapely.geometry import Polygon as _Poly
marc_g = []
def marca_r(ring, bit):
    try:
        g = _Poly([(x + X0, y + Y0) for x, y in ring]).buffer(2)
        if g.is_valid and g.area > 0: marc_g.append((g, bit))
    except Exception:
        pass
for d in json.load(open(f"{H}/scene/funcionais.json")):
    marca_r(d["ring"], 1)
for d in json.load(open(f"{H}/scene/congresso.json")):
    marca_r(d["ring"], 2)
dados = json.load(open(f"{H}/renders/pagina/web/dados.json"))
for b in dados["unb"]["blocos"]:
    marca_r(b["r"], 4)
for b in dados["forcas"]:
    marca_r(b["r"], 8)
tm = STRtree([g for g, _ in marc_g])
def marcas(pt):
    f = 0
    for i in tm.query(pt, predicate="intersects"):
        f |= marc_g[i][1]
    return f

# ano: primeira mancha da Evolução das Ocupações (IDE-DF) que contém o prédio; até 1964, a estimativa prédio a prédio
evo = sorted([(int(f["properties"]["ano"]), prep(shape(f["geometry"]))) for f in load("evolucao_ocupacao") if f["geometry"]], key=lambda t: t[0])
ANOS = [a for a, _ in evo]
ex64 = set(json.load(open(f"{H}/scene/existia_1964.json"))["edif_ids"])
cols = {k: [] for k in ("e", "n", "p", "a", "s", "g", "u", "t", "x", "y", "z", "f", "ano")}
SETORES = []
bid = 0
for f in load("edificacoes"):
    g = f["geometry"]; p = f["properties"]
    if not g: continue
    shp = shape(g); c = shp.representative_point()
    if not ptomb.contains(c): continue
    m = meta["edif"][bid]
    nome, h, esc, sig = m[0], m[1], m[2], m[3]
    # endereço: lote que contém o ponto; se nenhum, o que mais se sobrepõe
    end = ""
    cand = tl.query(c, predicate="intersects")
    if len(cand):
        end = lotes[cand[0]][1]
    else:
        cand = tl.query(shp)
        best = max(cand, key=lambda i: lotes[i][0].intersection(shp).area, default=None) if len(cand) else None
        if best is not None and lotes[best][0].intersection(shp).area > .3 * shp.area:
            end = lotes[best][1]
    iu = tu.query(c, predicate="intersects")
    tp = up[iu[0]][1]["tp"] if len(iu) else ""
    upn = f'{up[iu[0]][1]["tpup"]} · {up[iu[0]][1]["up_título"]}' if len(iu) else ""
    if sig not in SETORES: SETORES.append(sig)
    cols["e"].append(end); cols["n"].append(nome)
    cols["p"].append(int(p.get("ed_num_pav") or 0)); cols["a"].append(round(float(h), 1))
    cols["s"].append(ESC.index(esc)); cols["g"].append(SETORES.index(sig))
    cols["u"].append(UPS.index(upn) if upn else -1); cols["t"].append(TPS.index(tp) if tp else -1)
    cols["x"].append(round(c.x - X0, 1)); cols["y"].append(round(c.y - Y0, 1)); cols["z"].append(round(chao(c.x, c.y), 1))
    cols["f"].append(marcas(c))
    ano = next((a for a, pg in evo if pg.contains(c)), 0)
    if ano and ano <= 1964 and bid not in ex64:
        ano = next((a for a in ANOS if a > 1964), ano)
    cols["ano"].append(ano)
    bid += 1
assert bid == len(meta["edif"]), (bid, len(meta["edif"]))
# a tabela segue a numeração das malhas do Blender (edif_id): casa cada id com o prédio mais próximo pelo centro
from scipy.spatial import cKDTree
ib = json.load(open(f"{H}/renders/pagina/web/ids_blender.json"))
shp_c = np.array([[x, y] for x, y in zip(cols["x"], cols["y"])])
kd = cKDTree(shp_c)
NB = max(int(k) for k in ib) + 1
mapa = [-1] * NB; perdidos = 0
for k, (bx, by, bh) in ib.items():
    bh = bh - 1.0                        # o Blender estende a base 1 m abaixo do chão
    tol = lambda jj: abs(cols["a"][jj] - bh) < max(1.5, .08 * bh)
    d, j = kd.query([bx, by], k=6)
    best = None
    for dd, jj in zip(d, j):
        if dd > 60: break
        if tol(jj): best = jj; break
    if best is None:   # prédios muito compridos (ex.: Ministérios): centro e ponto interno ficam longe
        d, j = kd.query([bx, by], k=40, distance_upper_bound=700)
        cand = [jj for dd, jj in zip(d, j) if np.isfinite(dd) and jj < len(cols["a"]) and tol(jj)]
        best = cand[0] if cand else None
    if best is None: perdidos += 1
    mapa[int(k)] = -1 if best is None else int(best)
print("ids do Blender", len(ib), "sem par", perdidos)
vazio = {"e": "", "n": "", "p": 0, "a": 0, "s": 4, "g": 0, "u": -1, "t": -1, "x": 0, "y": 0, "z": 0, "f": 0, "ano": 0}
cols = {k: [(v[mapa[i]] if mapa[i] >= 0 else vazio[k]) for i in range(NB)] for k, v in cols.items()}
import collections as _c
print("anos", sorted(_c.Counter(cols["ano"]).items()))
out = {"anos": ANOS, "escalas": ESC, "setores": SETORES, "tps": [[t, TP_NOME[t]] for t in TPS], "ups": UPS, **cols}
p = f"{H}/renders/pagina/web/predios.json"
json.dump(out, open(p, "w"), ensure_ascii=False, separators=(",", ":"))
print("prédios", bid, "com endereço", sum(1 for e in cols["e"] if e), "marcados", sum(1 for x in cols["f"] if x),
      "com TP", sum(1 for t in cols["t"] if t >= 0), os.path.getsize(p) / 1e6, "MB")
print("tps", TPS)
