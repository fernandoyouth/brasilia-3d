#!/usr/bin/env python3
"""Mosaicos da ortofoto 2021 (50 cm, SEDUH/IDE-DF) para o modelo. Saída em textures/ + json com limites em coordenadas da cena."""
import os, json, time, ssl, certifi, urllib.request, urllib.parse, io
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
CTX = ssl.create_default_context(cafile=certifi.where())
H = os.path.expanduser("~/Brasilia3D"); TMP = f"{H}/data/orto_tiles"
URL = "https://www.geoservicos.ide.df.gov.br/arcgis/rest/services/Imagens/2021_50CM/ImageServer/exportImage"
X0, Y0 = 190600.0, 8251400.0
env = json.load(open(f"{H}/data/envelope.json"))
def tile(x0, y0, x1, y1, w, h, path):
    if os.path.exists(path): return np.asarray(Image.open(path).convert("RGB"))
    q = urllib.parse.urlencode({"bbox": f"{x0},{y0},{x1},{y1}", "bboxSR": 31983, "imageSR": 31983, "size": f"{w},{h}",
                                "format": "jpg", "compressionQuality": 92, "f": "image"})
    for t in range(5):
        try:
            with urllib.request.urlopen(f"{URL}?{q}", timeout=240, context=CTX) as r: data = r.read()
            im = Image.open(io.BytesIO(data)).convert("RGB"); im.save(path, quality=93); return np.asarray(im)
        except Exception as e: err = e; time.sleep(5 * (t + 1))
    raise RuntimeError(err)
def mosaic(name, x0, y0, x1, y1, res, T=3000):
    W, Hh = int(round((x1 - x0)/res)), int(round((y1 - y0)/res)); out = np.zeros((Hh, W, 3), np.uint8)
    nx, ny = -(-W // T), -(-Hh // T); k = 0
    for j in range(ny):
        for i in range(nx):
            px0, py0 = i*T, j*T; pw, ph = min(T, W - px0), min(T, Hh - py0)
            bx0 = x0 + px0*res; bx1 = bx0 + pw*res; by1 = y1 - py0*res; by0 = by1 - ph*res
            out[py0:py0+ph, px0:px0+pw] = tile(bx0, by0, bx1, by1, pw, ph, f"{TMP}/{name}_{j}_{i}.jpg")
            k += 1; print(name, k, "/", nx*ny, flush=True)
    Image.fromarray(out).save(f"{H}/textures/{name}.jpg", quality=92)
    json.dump({"x0": x0 - X0, "y0": y0 - Y0, "x1": x1 - X0, "y1": y1 - Y0, "w": W, "h": Hh, "res": res}, open(f"{H}/textures/{name}.json", "w"))
    print("OK", name, W, Hh)
import sys
if len(sys.argv) > 1 and sys.argv[1] == "1964":
    URL = URL.replace("2021_50CM", "FOTO_1964")
    mosaic("foto1964_geral_2m", env[0], env[1], env[2], env[3], 2.0)
else:
    mosaic("orto2021_geral_2m", env[0], env[1], env[2], env[3], 2.0)
    mosaic("orto2021_centro_06m", X0 - 3600, Y0 - 3000, X0 + 3900, Y0 + 2400, 0.6)
print("FIM")
