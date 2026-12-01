#!/usr/bin/env python3
"""Museus e centros culturais: cadastro da Secult/IDE-DF (2012) + OpenStreetMap (data/osm_cultura.json), sem duplicatas
-> docs/mapa/cultura.json. Clubes, escolas, ginásios e auditórios de órgãos ficam de fora (os clubes vão para camada própria)."""
import json, os, re, unicodedata
import numpy as np
from pyproj import Transformer
H = os.path.expanduser("~/Brasilia3D")
T = np.load(f"{H}/scene/terrain.npz")
Z, x0, y0, res = T["Z"], float(T["x0"]), float(T["y0"]), float(T["res"])
def chao(x, y):
    j = (x - x0) / res; i = (y - y0) / res
    i0, j0 = int(np.clip(np.floor(i), 0, Z.shape[0] - 2)), int(np.clip(np.floor(j), 0, Z.shape[1] - 2))
    fi, fj = np.clip(i - i0, 0, 1), np.clip(j - j0, 0, 1)
    return round(float(Z[i0, j0] * (1 - fi) * (1 - fj) + Z[i0 + 1, j0] * fi * (1 - fj) + Z[i0, j0 + 1] * (1 - fi) * fj + Z[i0 + 1, j0 + 1] * fi * fj), 1)
no_relevo = lambda x, y: x0 + 50 < x < -x0 - 50 and y0 + 50 < y < -y0 - 50
tr = Transformer.from_crs(4326, 31983, always_xy=True)
tira = lambda s: unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
PARAR = set("de da do das dos e a o the brasilia df espaco cultural centro museu teatro sala biblioteca cine memorial unb nacional federal distrito brasil publica galeria arte casa".split())
ALIAS = {"expobrasilia": "expo", "postal": "correios", "telegrafico": "correios", "ect": "correios", "planetario": "planetario", "historico": "historico"}
def toks(s):
    ws = [ALIAS.get(w, w) for w in re.findall(r"[a-z0-9]+", tira(s)) if len(w) >= 2]
    t = set(w for w in ws if w not in PARAR and w not in ("de", "da", "do", "das", "dos"))
    return t or set(ws)
MIN = {"da", "de", "do", "das", "dos", "e", "a", "o"}
def bonito(s):
    s = re.sub(r"\s+", " ", s.strip().title())
    return " ".join(w.lower() if w.lower() in MIN and k else w for k, w in enumerate(s.split(" ")))
# categorias: 0 museu e memorial, 1 centro cultural e galeria, 2 teatro e música, 3 biblioteca, 4 cinema
CAT_IDE = {"MUSEU": 0, "ESPACO CULTURAL": 1, "ESPAÇO CULTURAL": 1, "PLANETARIO": 1, "TEATRO": 2, "BIBLIOTECA": 3, "CINEMA": 4}
CINE_OK = {"CINE BRASILIA"}  # os outros cinemas do cadastro de 2012 fecharam ou mudaram; os atuais vêm do OSM
AUD_OK = ("CONJUNTO CULTURAL", "THOMAS JEFFERSON")
itens = []
for f in json.load(open(f"{H}/data/espacos_culturais.geojson"))["features"]:
    p = f["properties"]; eq, nm = p["ecult_equipamento"], p["ecult_nome"].strip()
    c = CAT_IDE.get(eq)
    if eq == "AUDITORIO" and any(k in nm for k in AUD_OK): c = 1
    if c is None or (c == 4 and nm not in CINE_OK): continue
    if "TEATRO NACIONAL" in nm or nm in ("UNIVERSIDADE DE BRASILIA", "ESCOLA PARQUE", "SALAO COMUNITARIO", "ACADEMIA DE TENIS DE BRASILIA"): continue  # entra pelo OSM, com a situação das salas
    x, y = p["ecult_coord_x"] - 190600, p["ecult_coord_y"] - 8251400
    if not no_relevo(x, y): continue
    if "MEMORIAL" in nm or "PANTEAO" in nm or "LUCIO COSTA" in nm: c = 0
    if re.search(r"CONCHA|TEATRO|^SALA (?!LE)", nm): c = 2
    itens.append({"n": bonito(nm), "c": c, "e": p.get("ecult_endereco") or "", "cap": p.get("ecult_capac") or 0, "x": x, "y": y, "f": "ide"})
FORA = re.compile(r"gr[aá]fica|bureau|audit[oó]rio|IEL|anfiteatro|teatrinho|toinha|net live|espa[cç]o vip|eventos|cursos|oficina de arte|tv unb|escada|descanso|juventude|creas|quillindo|claro hall|praça central|meteorologia|unic?eub|senado federal|sarah", re.I)
CAT_OSM = {"museum": 0, "gallery": 1, "arts_centre": 1, "exhibition_centre": 1, "attraction": 1, "planetarium": 1, "theatre": 2, "library": 3, "cinema": 4}
osm = []
for e in json.load(open(f"{H}/data/osm_cultura.json"))["elements"]:
    t = e.get("tags", {}); k = t.get("tourism") or t.get("amenity"); nm = t.get("name")
    if k not in CAT_OSM or not nm or FORA.search(nm): continue
    if k == "attraction" and "Planet" not in nm: continue
    c0 = e.get("center") or {"lat": e.get("lat"), "lon": e.get("lon")}
    x, y = tr.transform(c0["lon"], c0["lat"]); x -= 190600; y -= 8251400
    if not no_relevo(x, y): continue
    c = CAT_OSM[k]
    if re.search(r"museu|memorial|pante[aã]o|beij[oó]dromo|l[uú]cio costa", nm, re.I) and not re.search(r"concha", nm, re.I): c = 0
    if re.search(r"concha|teatro", nm, re.I) and c != 0: c = 2
    end = " ".join(v for v in (t.get("addr:street"), t.get("addr:housenumber")) if v)
    osm.append({"n": nm, "c": c, "e": end, "cap": 0, "x": x, "y": y, "f": "osm", "site": t.get("website") or t.get("contact:website") or ""})
for o in osm:
    melhor, dm = None, 1e9
    for it in itens:
        d = ((it["x"] - o["x"]) ** 2 + (it["y"] - o["y"]) ** 2) ** .5
        a, b = toks(it["n"]), toks(o["n"])
        par = (a and b and len(a & b) / min(len(a), len(b)) >= .5) or (d < 40 and it["c"] == o["c"])
        if par and d < 400 and d < dm: melhor, dm = it, d
    if melhor and melhor["f"] in ("ide",):
        melhor.update({"n": o["n"], "x": o["x"], "y": o["y"], "f": "ambos", "site": o["site"]}); melhor["e"] = melhor["e"] or o["e"]
    elif melhor and dm < 30: continue  # duplicata dentro do próprio OSM
    else: itens.append(o)
# segunda passada: junta duplicatas que sobraram (mesmo nome perto, ou mesma categoria quase no mesmo ponto)
RANK = {"ambos": 0, "osm": 1, "ide": 2}
itens.sort(key=lambda it: RANK[it["f"]])
fica = []
for it in itens:
    dup = None
    for o in fica:
        d = ((it["x"] - o["x"]) ** 2 + (it["y"] - o["y"]) ** 2) ** .5
        a, b = toks(it["n"]), toks(o["n"])
        if (a and b and len(a & b) / min(len(a), len(b)) >= .5 and d < 400) or (d < 60 and it["c"] == o["c"]): dup = o; break
    if dup is None: fica.append(it)
    else:
        if dup["f"] != it["f"] and "ambos" not in (dup["f"], it["f"]): dup["f"] = "ambos"
        dup["e"] = dup["e"] or it["e"]; dup["cap"] = dup["cap"] or it["cap"]
itens = fica
NOTA = {"Teatro Nacional Cláudio Santoro": "Sala Martins Pena reaberta em dez/2024 após 10 anos fechada; salas Villa‑Lobos e Alberto Nepomuceno seguem em obras",
        "Museu Nacional Honestino Guimarães": "Museu Nacional da República, no Conjunto Cultural da República"}
DEST = re.compile(r"museu nacional (honestino|da rep)|biblioteca nacional|teatro nacional|centro cultural banco do brasil|caixa cultural|museu de arte de bras|memorial jk|povos ind|l[uú]cio costa|pante[aã]o|hist[oó]rico de bras|renato russo|funarte|cine bras[ií]lia$|clube do choro|planet|sesi lab|beij|^casa da cultura da am[eé]rica latina|oscar niemeyer", re.I)
CATS = ["Museus e memoriais", "Centros culturais e galerias", "Teatros e salas de música", "Bibliotecas", "Cinemas"]
FONTE = {"ide": "cadastro da Secult‑DF (2012), não confirmado no OSM", "osm": "OpenStreetMap", "ambos": "Secult‑DF (2012) e OpenStreetMap"}
out = [{"n": it["n"], "c": it["c"], "e": it["e"], "cap": it["cap"], "s": FONTE[it["f"]], "o": NOTA.get(it["n"], ""), "d": 1 if DEST.search(it["n"]) else 0,
        "p": [round(it["x"], 1), round(it["y"], 1), chao(it["x"], it["y"])]} for it in itens]
json.dump({"cats": CATS, "itens": out}, open(f"{H}/docs/mapa/cultura.json", "w"), ensure_ascii=False, separators=(",", ":"))
import collections
print(len(out), collections.Counter(CATS[o["c"]] for o in out), collections.Counter(o["s"] for o in out))
for o in sorted(out, key=lambda o: (o["c"], o["n"])): print(o["c"], o["d"], o["s"][:5], "|", o["n"])
