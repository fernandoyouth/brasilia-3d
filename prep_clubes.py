#!/usr/bin/env python3
"""Clubes de Brasília: OpenStreetMap (data/osm_clubes.json, com o contorno do lote) + cadastro da Secult-DF/IDE-DF (2012)
-> docs/mapa/clubes.json. Categorias: militares e segurança, associações de servidores, sociais/náuticos/esportivos, vizinhança."""
import json, os, re, unicodedata, collections
import numpy as np
from pyproj import Transformer
from shapely.geometry import Polygon, Point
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
def xy(lon, lat):
    x, y = tr.transform(lon, lat); return x - 190600, y - 8251400
tira = lambda s: unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
CATS = ["Militares e forças de segurança", "Associações de servidores e empregados", "Clubes sociais, náuticos e esportivos", "Clubes de vizinhança (Lúcio Costa)"]
def cat(n):
    n = tira(n)
    if "vizinhanca" in n: return 3
    if re.search(r"exercito|naval|aeronautica|cassab|almirante|pmdf|policia militar|bombeiro|cbmdf|delegados|agepol|subtenentes|tenentes|oficiais|pandia", n): return 0
    if re.search(r"asbac|aabb|banco do brasil|aabr|apcef|caixa|ascade|camara dos deputados|assefe|senado|assefaz|eletronorte|aseel|serpro|ceb\b|cedec|servidor|previdenciarios|magistrados|ministerio|asmre|supremo|oab|imprensa|ascon|asmec|ambr|medica|congresso|telestar|unb|celacap|novacap", n): return 1
    return 2
FORA = re.compile(r"coat fitness|medita|escoteir|hacker|amygo|oficina de arte|cursos|fotografia|karashima|orgutal|escola de futebol|teatro no ato|moto clube|caiaques|orla club|clube r1|bluefit|rotary|arena futebol", re.I)
itens = []
for e in json.load(open(f"{H}/data/osm_clubes.json"))["elements"]:
    t = e.get("tags", {}); nm = t.get("name")
    if not nm or FORA.search(nm): continue
    if e["type"] == "way" and e.get("geometry") and len(e["geometry"]) >= 4:
        pts = [xy(g["lon"], g["lat"]) for g in e["geometry"]]
        pg = Polygon(pts)
        if not pg.is_valid: pg = pg.buffer(0)
        c = pg.representative_point(); x, y = c.x, c.y
    else:
        x, y = xy(e["lon"], e["lat"]); pg = None
    if not no_relevo(x, y): continue
    itens.append({"n": nm, "e": " ".join(v for v in (t.get("addr:street"), t.get("addr:housenumber")) if v), "x": x, "y": y, "pg": pg, "f": "osm",
                  "esp": t.get("sport", "").replace(";", ", ")})
# mesmo clube em dois contornos (sede dentro do terreno maior, ou nome repetido perto) -> fica o maior
STOP = set("clube clubes de da do das dos e brasilia associacao sede social nautica df club".split())
toks = lambda s: set(w.replace("nippo", "nipo") for w in re.findall(r"[a-z0-9]+", tira(s)) if w not in STOP and len(w) > 2)
itens.sort(key=lambda i: -(i["pg"].area if i["pg"] is not None else 0))
fica = []
for it in itens:
    if any(toks(it["n"]) & toks(o["n"]) and Point(it["x"], it["y"]).distance(o["pg"] if o["pg"] is not None else Point(o["x"], o["y"])) < 300 for o in fica): continue
    fica.append(it)
itens = fica
# dentro de um contorno já existente (ex.: o nó do parque aquático do Clube do Exército) -> descarta
fica = []
for it in sorted(itens, key=lambda i: i["pg"] is None):
    if it["pg"] is None and any(o["pg"] is not None and o["pg"].buffer(20).contains(Point(it["x"], it["y"])) for o in fica): continue
    fica.append(it)
itens = fica
STOP = set("clube clubes de da do das dos e brasilia associacao sede social nautica df".split())
toks = lambda s: set(w.replace("nippo", "nipo") for w in re.findall(r"[a-z0-9]+", tira(s)) if w not in STOP and len(w) > 2)
def bonito(s):
    s = re.sub(r"\s+", " ", s.strip().title())
    return " ".join(w.lower() if w.lower() in {"da", "de", "do", "das", "dos", "e"} and k else w for k, w in enumerate(s.split(" ")))
for f in json.load(open(f"{H}/data/espacos_culturais.geojson"))["features"]:
    p = f["properties"]
    if p["ecult_equipamento"] not in ("CLUBE", "CAMPING"): continue
    x, y = p["ecult_coord_x"] - 190600, p["ecult_coord_y"] - 8251400
    if not no_relevo(x, y): continue
    nm = p["ecult_nome"].strip(); pt = Point(x, y)
    alvo = None
    for o in itens:
        d = pt.distance(o["pg"]) if o["pg"] is not None else pt.distance(Point(o["x"], o["y"]))
        a, b = toks(nm), toks(o["n"])
        if (a & b and d < 500) or (o["pg"] is not None and d < 5 and not (a and b)): alvo = o; break
    if alvo:
        alvo["e"] = alvo["e"] or p["ecult_endereco"]; alvo["f"] = "ambos"
    else:
        itens.append({"n": bonito(nm).replace("Unidade de Vizinhanca", "Unidade de Vizinhança"), "e": p["ecult_endereco"], "x": x, "y": y, "pg": None, "f": "ide", "esp": ""})
FONTE = {"ide": "cadastro da Secult‑DF (2012), sem contorno no OSM", "osm": "OpenStreetMap", "ambos": "OpenStreetMap e Secult‑DF (2012)"}
out = []
for it in itens:
    r, a = None, 0
    if it["pg"] is not None:
        g = it["pg"] if it["pg"].geom_type == "Polygon" else max(it["pg"].geoms, key=lambda q: q.area)
        g = g.simplify(2); a = round(g.area / 1e4, 1)
        r = [[round(x, 1), round(y, 1), chao(x, y)] for x, y in g.segmentize(25).exterior.coords]
    out.append({"n": it["n"], "c": cat(it["n"]), "e": it["e"], "a": a, "esp": it["esp"], "s": FONTE[it["f"]], "r": r,
                "p": [round(it["x"], 1), round(it["y"], 1), chao(it["x"], it["y"])]})
json.dump({"cats": CATS, "itens": out}, open(f"{H}/docs/mapa/clubes.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out), collections.Counter(CATS[o["c"]] for o in out), collections.Counter(o["s"] for o in out), "ha", round(sum(o["a"] for o in out)))
for o in sorted(out, key=lambda o: (o["c"], o["n"])): print(o["c"], o["s"][:5], o["a"], "|", o["n"])
