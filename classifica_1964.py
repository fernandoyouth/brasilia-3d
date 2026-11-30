#!/usr/bin/env python3
"""Estima quais edificações atuais já existiam em 1964: dentro da mancha urbana de 1964 (IDE-DF, Evolução das Ocupações)
E com evidência na foto aérea de 1964 (contraste da projeção contra o entorno). Saída: scene/existia_1964.json (lista de edif_id)."""
import os, json, numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely import contains_xy
Image.MAX_IMAGE_PIXELS = None
H = os.path.expanduser("~/Brasilia3D"); D = f"{H}/data"; S = f"{H}/scene"
J = json.load(open(f"{H}/textures/foto1964_geral_2m.json")); X0, Y0 = 190600.0, 8251400.0
im = np.asarray(Image.open(f"{H}/textures/foto1964_geral_2m.jpg").convert("L")).astype(np.float32)
Hh, W = im.shape; res = J["res"]
def px(x, y): return ((x - X0 - J["x0"]) / res, (J["y1"] - (y - Y0)) / res)
ev = json.load(open(f"{D}/evolucao_ocupacao.geojson"))["features"]
m64 = unary_union([shape(f["geometry"]).buffer(0) for f in ev if str(f["properties"].get("ano")) in ("1958", "1960", "1964")]).buffer(30)
tomb = shape(json.load(open(f"{D}/area_tombada.geojson"))["features"][0]["geometry"]).buffer(50)
from scipy import ndimage
gx = ndimage.sobel(im, 1); gy = ndimage.sobel(im, 0); grad = np.hypot(gx, gy)
eds = json.load(open(f"{D}/edificacoes.geojson"))["features"]
rows = []; eid = -1
for f in eds:
    if not f["geometry"]: continue
    g = shape(f["geometry"]); c = g.representative_point()
    if not tomb.contains(c): continue
    eid += 1                                   # mesma ordem/contagem de prep_scene.py
    if not m64.contains(c): rows.append((eid, 0, 0, 0, g.area)); continue
    b = g.buffer(0); ring = b.buffer(10).difference(b.buffer(2))
    def mask(poly):
        x0, y0, x1, y1 = poly.bounds; a, b1 = px(x0, y1); c1, d = px(x1, y0)
        i0, j0, i1, j1 = int(max(0, b1)), int(max(0, a)), int(min(Hh, d + 1)), int(min(W, c1 + 1))
        if i1 <= i0 or j1 <= j0: return None
        jj, ii = np.meshgrid(np.arange(j0, j1), np.arange(i0, i1))
        xs = X0 + J["x0"] + (jj + 0.5) * res; ys = Y0 + J["y1"] - (ii + 0.5) * res
        mk = contains_xy(poly, xs, ys)
        return (slice(i0, i1), slice(j0, j1), mk)
    a = mask(b); r = mask(ring)
    if a is None or r is None or a[2].sum() < 2 or r[2].sum() < 4: rows.append((eid, 1, 0, 0, g.area)); continue
    vin = im[a[0], a[1]][a[2]]; vout = im[r[0], r[1]][r[2]]
    cont = abs(float(vin.mean()) - float(vout.mean())); edge = float(grad[r[0], r[1]][r[2]].mean())
    rows.append((eid, 1, cont, edge, g.area))
R = np.array(rows, dtype=float)
inm = R[:, 1] == 1
print("na mancha de 1964:", int(inm.sum()), "de", len(R))
for q in (25, 50, 75, 90): print("contraste p%d" % q, round(float(np.percentile(R[inm, 2], q)), 1), "| borda p%d" % q, round(float(np.percentile(R[inm, 3], q)), 1))
np.save(f"{S}/metricas_1964.npy", R)
