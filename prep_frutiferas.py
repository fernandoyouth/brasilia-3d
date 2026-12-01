#!/usr/bin/env python3
"""data/inat_pomar.json -> docs/mapa/frutiferas.json (coordenadas locais do modelo, z do terreno).
Grupos: 0 nativa do Cerrado, 1 brasileira de outros biomas, 2 exótica. Época de frutificação aproximada (Brasília) para as mais comuns."""
import json, os, collections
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
CERRADO = set("""Caryocar brasiliense|Eugenia dysenterica|Syagrus flexuosa|Hymenaea stigonocarpa|Annona crassiflora|Anacardium humile|Mauritia flexuosa|Duguetia furfuracea|Brosimum gaudichaudii|Hancornia speciosa|Byrsonima verbascifolia|Pouteria torta|Acrocomia aculeata|Sterculia striata|Passiflora cincinnata|Pouteria ramiflora|Alibertia edulis|Diospyros lasiocalyx|Psidium firmum|Byrsonima crassifolia|Campomanesia adamantium|Eugenia klotzschiana|Psidium laruotteanum|Psidium myrsinites|Syagrus oleracea|Eugenia punicifolia|Campomanesia pubescens|Psidium grandifolium|Inga laurina|Parinari obtusifolia|Cordiera sessilis|Peritassa campestris|Passiflora cerradensis|Pradosia brevipes|Psidium salutare pohlianum|Ananas comosus microstachys|Tontelea micrantha|Annona coriacea|Vitex polygama|Anacardium nanum|Psidium guineense|Psidium rufum|Mouriri pusa|Rhamnidium elaeocarpum|Diospyros burchellii|Dipteryx alata|Passiflora setacea|Annona montana|Attalea phalerata|Hymenaea courbaril|Genipa americana|Anacardium""".split("|"))
EXO_G = set("Mangifera Artocarpus Persea Citrus Morus Malpighia Punica Syzygium Momordica Morinda Musa Tamarindus Coffea Cocos Eriobotrya Averrhoa Ficus Vitis Phoenix Opuntia Litchi Citrullus Hovenia Casimiroa Prunus Flacourtia Monstera Carica Idaei Idaeobatus".split())
EXO_S = set("""Spondias dulcis|Spondias purpurea|Diospyros kaki|Physalis peruviana|Solanum lycopersicum|Solanum lycopersicum cerasiforme|Solanum betaceum|Solanum quitoense|Annona squamosa|Annona muricata|Garcinia cochinchinensis|Garcinia xanthochymus|Garcinia madruno|Rubus niveus|Rubus rosifolius|Selenicereus undatus|Ananas comosus|Ananas comosus comosus""".split("|"))
def grupo(sp):
    if sp in CERRADO: return 0
    if sp in EXO_S or sp.split(" ")[0] in EXO_G: return 2
    return 1
EPOCA = {"Caryocar brasiliense": "out–jan", "Eugenia dysenterica": "set–out", "Mangifera indica": "out–jan", "Psidium guajava": "jan–abr",
         "Eugenia uniflora": "set–nov", "Hymenaea stigonocarpa": "jul–set", "Annona crassiflora": "fev–abr", "Anacardium humile": "set–nov",
         "Artocarpus heterophyllus": "dez–abr", "Carica papaya": "o ano todo", "Mauritia flexuosa": "dez–mar", "Plinia cauliflora": "ago–nov",
         "Genipa americana": "nov–fev", "Persea americana": "mar–ago", "Hancornia speciosa": "set–dez", "Byrsonima verbascifolia": "dez–mar",
         "Pouteria torta": "set–nov", "Citrus × limon": "o ano todo", "Acrocomia aculeata": "set–jan", "Morus nigra": "ago–out",
         "Anacardium occidentale": "set–nov", "Malpighia emarginata": "o ano todo", "Syzygium jambos": "dez–mar", "Syzygium malaccense": "dez–mar",
         "Syzygium cumini": "jan–mar", "Eugenia klotzschiana": "set–out", "Campomanesia adamantium": "out–dez", "Eugenia involucrata": "out–dez",
         "Musa": "o ano todo", "Musa × paradisiaca": "o ano todo", "Musa acuminata": "o ano todo", "Tamarindus indica": "jul–out", "Dipteryx alata": "jul–set"}
obs = json.load(open(f"{H}/data/inat_pomar.json"))["obs"]
sps, auts, lics = [], [], ["cc0", "cc-by", "cc-by-nc"]
si, ai = {}, {}
pts, fora = [], 0
for o in obs:
    x, y = tr.transform(o["lon"], o["lat"]); x -= 190600; y -= 8251400
    if not no_relevo(x, y): fora += 1; continue
    k = o["sp"]
    if k not in si:
        si[k] = len(sps); sps.append([k, o["pop"][:1].upper() + o["pop"][1:] if o["pop"] else k, grupo(k), EPOCA.get(k, "")])
    if o["autor"] not in ai: ai[o["autor"]] = len(auts); auts.append(o["autor"])
    pts.append([round(x, 1), round(y, 1), chao(x, y), si[k], o["id"], o["data"][:7], ai[o["autor"]], lics.index(o["lic"]), 1 if o["q"] == "research" else 0])
cont = collections.Counter(p[3] for p in pts)
ordem = sorted(range(len(sps)), key=lambda i: -cont[i])
json.dump({"fonte": "Projeto Pomar Urbano · iNaturalist", "url": "https://www.inaturalist.org/projects/pomar-urbano",
           "esp": sps, "autores": auts, "lic": ["CC0", "CC BY", "CC BY-NC"], "ordem": ordem,
           "cols": ["x", "y", "z", "esp", "id", "data", "autor", "lic", "pesquisa"], "p": pts},
          open(f"{H}/docs/mapa/frutiferas.json", "w"), ensure_ascii=False, separators=(",", ":"))
g = collections.Counter(sps[p[3]][2] for p in pts)
print("pontos", len(pts), "fora", fora, "especies", len(sps), "grupos", dict(g), "sem epoca", sum(1 for p in pts if not sps[p[3]][3]))
