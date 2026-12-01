#!/usr/bin/env python3
"""Dados compactos para o mapa 3D na web: plano de Lúcio Costa, população 2010 por setor e gabarito das SQ.
Coordenadas locais (x leste, y norte, z altitude) com a origem do modelo; z do chão pelo terrain.npz."""
import json, os, collections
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
# metrô, travessias do Eixão (contagem do IPEDF), escolas, saúde, lazer de quadra e espaços culturais
def d2(g):
    """remove Z e M (a IDE-DF manda [x, y, 0, None] em algumas camadas)"""
    def f(c):
        return [f(x) for x in c] if c and isinstance(c[0], (list, tuple)) else list(c[:2])
    return {"type": g["type"], "coordinates": f(g["coordinates"])}
def pt_local(g):
    g = d2(g)
    x, y = (g["coordinates"][:2] if g["type"] == "Point" else _shape(g).representative_point().coords[0])
    return [round(x - 190600, 1), round(y - 8251400, 1), round(chao(x - 190600, y - 8251400), 1)]
area_eq = _uu([_shape(f["geometry"]) for f in json.load(open(f"{H}/data/area_tombada.geojson"))["features"]]).buffer(300)
def dentro(g):
    try:
        g = d2(g)
        if g["type"] == "Point" and any(v is None for v in g["coordinates"][:2]): return False
        return area_eq.contains(_shape(g).representative_point())
    except Exception:
        return False
ml = json.load(open(f"{H}/data/metro_linha.geojson"))["features"][0]["geometry"]
lm = _shape(ml); lm = lm if lm.geom_type == "LineString" else max(lm.geoms, key=lambda x: x.length)
lm = lm.intersection(area_c); lm = lm if lm.geom_type == "LineString" else max(lm.geoms, key=lambda x: x.length)
metro = {"linha": [[round(x - 190600, 1), round(y - 8251400, 1), round(chao(x - 190600, y - 8251400), 1)] for x, y in lm.simplify(3).coords],
         "estacoes": [{"n": f["properties"]["mto_nome_estac"].title().replace("Estação", "Estação"), "s": f["properties"]["mto_situacao"].lower(),
                       "o": (f["properties"].get("mto_observacao") or "").capitalize(), "p": pt_local(f["geometry"])}
                      for f in json.load(open(f"{H}/data/metro_estacoes.geojson"))["features"] if f["geometry"] and dentro(f["geometry"])]}
# travessias: sem geometria; cada uma vai para o ponto do Eixão em frente à quadra
eixao = _shape({"type": "LineString", "coordinates": [[x + 190600, y + 8251400] for x, y, *_ in PL["eixo_rodoviario"]]})
def quadra_c(prefixos):
    gs = [_shape(f["geometry"]).centroid for f in lotes if any((f["properties"].get("pu_end_usual") or "").upper().startswith(pf) or (" " + pf) in (f["properties"].get("pu_end_usual") or "").upper() for pf in prefixos)]
    if not gs: return None
    return np.mean([[g.x, g.y] for g in gs], axis=0)
trav = []
for f in json.load(open(f"{H}/data/travessias_eixao.geojson"))["features"]:
    pr = f["properties"]; t = pr["tipo"]; rot = t.split(". ", 1)[1] if ". " in t else t
    m = _re.findall(r"(\d{3})", rot); asa = "S" if "Sul" in rot or "SHS" in rot else "N"
    if m: pref = [f"SQ{asa} {q} " for q in m]
    elif "SHS" in rot: pref = ["SHS ", "SBS "]
    elif "SHN" in rot: pref = ["SHN ", "SBN "]
    else: pref = []
    c = quadra_c(pref)
    if c is None: print("travessia sem lugar", rot); continue
    pp = eixao.interpolate(eixao.project(_Pt(*c)))
    num = lambda k: int(float(pr.get(k) or 0))
    trav.append({"n": rot.replace("Metr/", "Metrô").replace("Metro ", "Metrô "), "tot": num("f_t_usuario"), "sob": num("f_sob_eixao"), "cim": num("f_cim_eixao"),
                 "cic": num("f_ciclistas"), "cad": num("f_cadeirant"), "mul": num("f_mulheres"), "cri": num("f_criancas"), "ido": num("f_idosos"),
                 "p": [round(pp.x - 190600, 1), round(pp.y - 8251400, 1), round(chao(pp.x - 190600, pp.y - 8251400), 1)]})
def cat_escola(n):
    n = n.upper()
    for k, v in (("JI ", "Jardim de infância"), ("EC ", "Escola classe"), ("EP ", "Escola parque"), ("CEF", "Ensino fundamental (CEF)"), ("CEM", "Ensino médio (CEM)"), ("CED", "Ensino fundamental e médio (CED)")):
        if n.startswith(k) or n.startswith(k.strip() + " "): return v
    return "Outras escolas públicas"
escolas = [{"n": f["properties"]["ep_nome_escola"], "e": f["properties"].get("ep_endereco") or "", "c": cat_escola(f["properties"]["ep_nome_escola"]), "p": pt_local(f["geometry"])}
           for f in json.load(open(f"{H}/data/eq_escolas.geojson"))["features"] if f["geometry"] and dentro(f["geometry"])]
saude = [{"n": f["properties"]["sau_nome"].title(), "e": f["properties"].get("sau_endereco") or "", "c": (f["properties"].get("sau_sub_tipo") or "").capitalize(),
          "l": int(float(f["properties"].get("sau_leitos") or 0)), "p": pt_local(f["geometry"])}
         for f in json.load(open(f"{H}/data/eq_saude.geojson"))["features"] if f["geometry"] and dentro(f["geometry"])]
TIPOC = {"1": "Praça", "2": "Quadra de basquete", "3": "Ponto de encontro comunitário (PEC)", "4": "Parque infantil", "5": "Campo de futebol", "7": "Quadra poliesportiva",
         "9": "Quadra de tênis", "10": "Quadra de vôlei", "11": "Equipamento esportivo", "12": "Equipamento esportivo", "13": "Área verde", "14": "Equipamento público comunitário",
         "16": "Espaço livre de uso público"}
lazer = [{"n": TIPOC.get(str(f["properties"].get("ec_tipo")), "Equipamento comunitário"), "e": (f["properties"].get("ec_nome") or "") if f["properties"].get("ec_nome") not in (None, "None", "<Null>") else "",
          "p": pt_local(f["geometry"])} for f in json.load(open(f"{H}/data/eq_comunitarios.geojson"))["features"] if f["geometry"] and dentro(f["geometry"])]
cultura = [{"n": c[3].title(), "p": [round(c[0], 1), round(c[1], 1), round(c[2], 1)]} for c in json.load(open(f"{H}/scene/espacos_culturais.json"))]
print("metro", len(metro["linha"]), len(metro["estacoes"]), "trav", len(trav), "escolas", len(escolas), "saude", len(saude), "lazer", len(lazer), "cultura", len(cultura))
# segurança, feiras, parques urbanos e mobiliário de esporte (IDE-DF, Equipamentos Urbanos)
ORG = {"PMDF": "Polícia Militar", "PCDF": "Polícia Civil", "CBMDF": "Corpo de Bombeiros", "DETRANDF": "Detran", "SSPDF": "Segurança Pública (SSP)", "DEF_CIVIL": "Defesa Civil"}
seguranca = [{"n": (f["properties"].get("seg_unidade_op") or f["properties"].get("seg_sigla") or "").strip().title().replace("ª  ", "ª "), "o": ORG.get(f["properties"].get("seg_orgao"), f["properties"].get("seg_orgao") or ""),
              "e": f["properties"].get("seg_endereco") or "", "p": pt_local(f["geometry"])}
             for f in json.load(open(f"{H}/data/eq_seguranca.geojson"))["features"] if f["geometry"] and dentro(f["geometry"])]
def geom_ok(g):
    try:
        g = d2(g)
        gg = _shape(g); return gg if gg.is_valid or gg.buffer(0).is_valid else None
    except Exception:
        return None
def poly_local(g):
    g = d2(g)
    gg = _shape(g); gg = gg if gg.geom_type == "Polygon" else max(gg.geoms, key=lambda x: x.area)
    gg = gg.simplify(3)
    r = [[round(x - 190600, 1), round(y - 8251400, 1), round(chao(x - 190600, y - 8251400), 1)] for x, y in gg.segmentize(25).exterior.coords]
    c = gg.representative_point()
    return r, [round(c.x - 190600, 1), round(c.y - 8251400, 1), round(chao(c.x - 190600, c.y - 8251400), 1)]
feiras = []
for f in json.load(open(f"{H}/data/eq_feiras.geojson"))["features"]:
    if not f["geometry"] or geom_ok(f["geometry"]) is None or not area_c.intersects(_shape(d2(f["geometry"]))): continue
    pr = f["properties"]; r, c = poly_local(f["geometry"])
    feiras.append({"n": (pr.get("fei_nome") or "Feira").title().replace("_", " "), "d": (pr.get("fei_dia") or "").lower(), "h": (pr.get("fei_horario") or "").lower(), "r": r, "p": c})
parques = []
for f in json.load(open(f"{H}/data/eq_parques.geojson"))["features"]:
    if not f["geometry"] or geom_ok(f["geometry"]) is None or not area_c.intersects(_shape(d2(f["geometry"]))): continue
    pr = f["properties"]; r, c = poly_local(f["geometry"])
    parques.append({"n": (pr.get("pqu_nome") or "Parque urbano").title(), "a": round(_shape(d2(f["geometry"])).area / 1e4, 1),
                    "esq": "ESQUEM" in (pr.get("geometria") or "").upper(), "norma": (pr.get("pqu_norma_cria") or "").strip(), "r": r, "p": c})
TIPO_ESP = lambda t: (t or "").strip().replace("_", " ").capitalize()
esporte = [{"n": TIPO_ESP(f["properties"].get("elm_tp_mobiliario")), "e": (f["properties"].get("elm_endereco") or "").strip(),
            "luz": f["properties"].get("elm_ilum_pub") == "SIM", "p": pt_local(f["geometry"])}
           for f in json.load(open(f"{H}/data/eq_esporte.geojson"))["features"] if f["geometry"] and dentro(f["geometry"])]
print("seguranca", len(seguranca), "feiras", len(feiras), "parques", len(parques), "esporte", len(esporte))
# OpenStreetMap: embaixadas, paradas e linhas de ônibus (© colaboradores do OSM, ODbL)
from pyproj import Transformer as _Tr
_t = _Tr.from_crs(4326, 31983, always_xy=True)
def osm_xy(lon, lat):
    x, y = _t.transform(lon, lat); return x - 190600, y - 8251400
TX0, TY0 = float(np.load(f"{H}/scene/terrain.npz")["x0"]), float(np.load(f"{H}/scene/terrain.npz")["y0"])
no_relevo = lambda x, y: TX0 + 50 < x < -TX0 - 50 and TY0 + 50 < y < -TY0 - 50
lt_tree = [(_shape(f["geometry"]), f["properties"].get("pu_end_usual") or "") for f in lotes if f["geometry"]]
from shapely.strtree import STRtree as _STR
_lt = _STR([g for g, _ in lt_tree])
embaixadas = []
for e in json.load(open(f"{H}/data/osm_diplomatico.json"))["elements"]:
    t = e.get("tags", {}); c = e.get("center") or {"lat": e.get("lat"), "lon": e.get("lon")}
    if c.get("lat") is None: continue
    x, y = osm_xy(c["lon"], c["lat"])
    if not no_relevo(x, y): continue
    end = " ".join(v for v in (t.get("addr:street"), t.get("addr:housenumber")) if v)
    lote = None
    for i in _lt.query(_Pt(x + 190600, y + 8251400), predicate="intersects"):
        g = lt_tree[i][0]; g = g if g.geom_type == "Polygon" else max(g.geoms, key=lambda q: q.area)
        if g.area < 60000:
            lote = [[round(a - 190600, 1), round(b - 8251400, 1), round(chao(a - 190600, b - 8251400), 1)] for a, b in g.segmentize(15).exterior.coords]
            break
    nome = t.get("name:pt") or t.get("name") or ""
    setor = "Setor de Embaixadas Sul" if "SES" in end.upper() else "Setor de Embaixadas Norte" if "SEN" in end.upper() else "Lago Sul" if "SHIS" in end.upper() else "Lago Norte" if "SHIN" in end.upper() else ""
    embaixadas.append({"n": nome, "c": t.get("country", ""), "e": end, "s": setor, "tipo": t.get("diplomatic", ""), "p": [round(x, 1), round(y, 1), round(chao(x, y), 1)], "l": lote})
print("embaixadas no modelo", len(embaixadas), "com lote", sum(1 for e in embaixadas if e["l"]))
onibus = {"paradas": [], "linhas": []}
if os.path.exists(f"{H}/data/osm_linhas.json"):
    L = json.load(open(f"{H}/data/osm_linhas.json"))["elements"]
    rels = [r for r in L if r["type"] == "relation"]
    ways = {w["id"]: w for w in L if w["type"] == "way"}
    no_ref = collections.defaultdict(set); way_ref = collections.defaultdict(set)
    for r in rels:
        ref = r.get("tags", {}).get("ref") or r.get("tags", {}).get("name") or str(r["id"])
        for m in r.get("members", []):
            if m["type"] == "node": no_ref[m["ref"]].add(ref)
            elif m["type"] == "way": way_ref[m["ref"]].add(ref)
    for wid, refs in way_ref.items():
        w = ways.get(wid)
        if not w or "geometry" not in w: continue
        pts = [osm_xy(g["lon"], g["lat"]) for g in w["geometry"]]
        if not any(area_c.contains(_Pt(x + 190600, y + 8251400)) for x, y in pts): continue
        onibus["linhas"].append({"k": len(refs), "p": [[round(x, 1), round(y, 1), round(chao(x, y), 1)] for x, y in pts]})
    print("relações de ônibus", len(rels), "trechos", len(onibus["linhas"]), "nós de parada nas relações", len(no_ref))
else:
    no_ref = {}
import collections as _col
for e in json.load(open(f"{H}/data/osm_paradas.json"))["elements"]:
    if e.get("lat") is None: continue
    x, y = osm_xy(e["lon"], e["lat"])
    if not area_c.contains(_Pt(x + 190600, y + 8251400)): continue
    t = e.get("tags", {})
    refs = sorted(no_ref.get(e["id"], set())) if no_ref else []
    onibus["paradas"].append({"n": t.get("name") or "Parada de ônibus", "abrigo": t.get("shelter") == "yes", "r": refs[:40], "k": len(refs), "p": [round(x, 1), round(y, 1), round(chao(x, y), 1)]})
print("paradas", len(onibus["paradas"]), "com linhas", sum(1 for p in onibus["paradas"] if p["k"]))
out = {"lago": lago, "ciclovias": cic, "metro": metro, "embaixadas": embaixadas, "onibus": onibus, "seguranca": seguranca, "feiras": feiras, "parques": parques, "esporte": esporte, "travessias": trav, "escolas": escolas, "saude": saude, "lazer": lazer, "cultura": cultura, "ministerios": {"blocos": blocos_min, "anexos": anexos_min}, "gramado": gram, "congresso": cong, "forcas": forcas, "unb": {"blocos": unb_b, "quadras": unb_q, "q207": q207}, "plano": plano, "populacao": pop, "gabarito": gab}
p = f"{H}/renders/pagina/web/dados.json"
json.dump(out, open(p, "w"), ensure_ascii=False, separators=(",", ":"))
print("ok", len(pop), len(gab), os.path.getsize(p) / 1e3, "kB")
