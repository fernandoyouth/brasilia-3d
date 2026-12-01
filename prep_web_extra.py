#!/usr/bin/env python3
"""Ortofoto leve e árvores compactas para o mapa web."""
import json, os, base64
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
H = os.path.expanduser("~/Brasilia3D")
W = f"{H}/renders/pagina/web"
X0, Y0 = 190600, 8251400
# ortofoto 2021 (mosaico de 2 m) reduzida para 6144 px no lado maior
m = json.load(open(f"{H}/textures/orto2021_geral_2m.json"))
im = Image.open(f"{H}/textures/orto2021_geral_2m.jpg").convert("RGB")
s = 6144 / max(im.size)
im = im.resize((round(im.size[0] * s), round(im.size[1] * s)), Image.LANCZOS)
im.save(f"{W}/orto2021.jpg", quality=74, optimize=True, progressive=True)
print("meta orto", m)
json.dump({"bbox": m.get("bbox") or m.get("extent") or m, "px": im.size}, open(f"{W}/orto2021.json", "w"))
print("orto", im.size, os.path.getsize(f"{W}/orto2021.jpg") / 1e6, "MB")
# árvores: x, y em metros (Int16), z em decímetros acima de 990 m (Int16), escala em centésimos (Uint8)
d = np.load(f"{H}/scene/arvores.npz")
v, sc = d["v"], d["s"]
xy = np.round(v[:, :2]).astype(np.int16)
z = np.round((v[:, 2] - 990) * 10).astype(np.int16)
s8 = np.clip(np.round(sc * 100), 0, 255).astype(np.uint8)
buf = xy.tobytes() + z.tobytes() + s8.tobytes()
open(f"{W}/arvores.b64.txt", "w").write(base64.b64encode(buf).decode())
json.dump({"n": int(len(v))}, open(f"{W}/arvores.json", "w"))
print("arvores", len(v), os.path.getsize(f"{W}/arvores.b64.txt") / 1e6, "MB")
