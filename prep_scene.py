#!/usr/bin/env python3
"""Prepara malhas (npz) do Plano Piloto para o Blender: relevo, edificações por escala, vias, água, vegetação."""
import os, json, numpy as np
from shapely.geometry import shape, Point, MultiPolygon, Polygon
from shapely.strtree import STRtree
from shapely.prepared import prep
from shapely import contains_xy
from scipy.interpolate import griddata
from scipy.ndimage import gaussian_filter
D = os.path.expanduser("~/Brasilia3D/data"); O = os.path.expanduser("~/Brasilia3D/scene"); os.makedirs(O, exist_ok=True)
load = lambda k: json.load(open(f"{D}/{k}.geojson"))["features"]

# ---------- escalas de Lúcio Costa por setor PPCUB ----------
ESC = ["Monumental", "Residencial", "Gregaria", "Bucolica", "Complementar"]
MAP = {
 0: "EMI EMO PTP PMU ETO SPP SAFN SAFS SGMN SCTN SCTS SDC SAM",
 1: "SHCN SHCS SCLRN SCRN SCRS SHIGS SHCGN SEPN SEPS ERN ERS SGAN SGAS SHCSW SHCNW SHCAO SHCES SRES VPLA SPVP CAND",
 2: "SCS SCN SBS SBN SAUS SAUN SHS SHN SDS SDN SRTVS SRTVN SMHS SMHN SHLS SHLN SHLSW PFR SMAS STN STS",
 3: "AVPR SCEN SCES SEN SES SRPN SRPS SHIP SHTN ZOO/ARIE LAGO PQEB PQEN UnB CES SMIN",
}
def esc_of(sigla):
    s = sigla.strip()
    for k, v in MAP.items():
        for t in v.split():
            if s == t or s.startswith(t + " ") or (t in ("LAGO",) and s.startswith(t)):
                return k
    if s.upper().startswith("VILA"): return 1
    return 4
setores = [(shape(f["geometry"]), esc_of(f["properties"]["sigla"]), f["properties"]["sigla"]) for f in load("ppcub_setores")]
tomb = shape(load("area_tombada")[0]["geometry"]).buffer(0)
env = json.load(open(f"{D}/envelope.json"))
X0, Y0 = round((env[0] + env[2]) / 2, -2), round((env[1] + env[3]) / 2, -2)
print("origem local (EPSG 31983):", X0, Y0)

# ---------- relevo a partir das curvas de 5 m ----------
pts, zs = [], []
for f in load("curvas_5m"):
    g = f["geometry"]; p = f["properties"]
    z = next((p[k] for k in p if "cota" in k.lower() or "elev" in k.lower()), None)
    if z is None or g is None: continue
    lines = g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]
    for ln in lines:
        a = np.asarray(ln)[:, :2]
        pts.append(a[::2]); zs.append(np.full(len(a[::2]), float(z)))
pts = np.vstack(pts); zs = np.concatenate(zs)
lagos = [shape(f["geometry"]).buffer(0) for f in load("lagos")]
lago = max(lagos, key=lambda g: g.area)
LAKE_Z = 1000.0
# pontos na margem do lago ancoram a interpolação
lb = np.array(lago.exterior.coords)[::3] if isinstance(lago, Polygon) else np.vstack([np.array(p.exterior.coords)[::3] for p in lago.geoms])
pts = np.vstack([pts, lb]); zs = np.concatenate([zs, np.full(len(lb), LAKE_Z + 0.5)])
RES = 20.0
gx = np.arange(env[0], env[2] + RES, RES); gy = np.arange(env[1], env[3] + RES, RES)
GX, GY = np.meshgrid(gx, gy)
Z = griddata(pts, zs, (GX, GY), method="linear")
Zn = griddata(pts, zs, (GX, GY), method="nearest"); Z = np.where(np.isnan(Z), Zn, Z)
Z = gaussian_filter(Z, 1.0)
inlake = contains_xy(lago, GX, GY)
Z = np.where(inlake, np.minimum(Z, LAKE_Z - 4), Z)
print("relevo", Z.shape, float(Z.min()), float(Z.max()))
def zat(x, y):
    i = np.clip((y - env[1]) / RES, 0, Z.shape[0] - 1.001); j = np.clip((x - env[0]) / RES, 0, Z.shape[1] - 1.001)
    i0, j0 = np.floor(i).astype(int), np.floor(j).astype(int); di, dj = i - i0, j - j0
    return (Z[i0, j0] * (1 - di) * (1 - dj) + Z[i0 + 1, j0] * di * (1 - dj) + Z[i0, j0 + 1] * (1 - di) * dj + Z[i0 + 1, j0 + 1] * di * dj)

# cobertura do terreno por vértice: 0 cerrado, 1 urbano(área tombada), 2 parque, 3 mata, 4 lago
cover = np.zeros(Z.shape, np.int8)
cover[contains_xy(tomb, GX, GY)] = 1
for f in load("parques"): cover[contains_xy(shape(f["geometry"]).buffer(0), GX, GY)] = 2
mata = [shape(f["geometry"]).buffer(0) for f in load("massa_arborea") if f["geometry"]]
def paint(geom, val):
    b = geom.bounds
    j0, j1 = int(max(0, (b[0] - env[0]) // RES)), int(min(len(gx), (b[2] - env[0]) // RES + 2))
    i0, i1 = int(max(0, (b[1] - env[1]) // RES)), int(min(len(gy), (b[3] - env[1]) // RES + 2))
    if j1 <= j0 or i1 <= i0: return
    sub = contains_xy(geom, GX[i0:i1, j0:j1], GY[i0:i1, j0:j1])
    cover[i0:i1, j0:j1][sub] = val
for m in mata: paint(m, 3)
cover[inlake] = 4
np.savez_compressed(f"{O}/terrain.npz", Z=Z.astype(np.float32), cover=cover, x0=env[0] - X0, y0=env[1] - Y0, res=RES)

# ---------- edificações ----------
tree = STRtree([s[0] for s in setores])
B = {k: {"v": [], "fs": [], "fi": [], "h": [], "id": [], "nv": 0} for k in range(5)}
meta = []
def ring(c):
    a = np.asarray(c)[:, :2]
    if len(a) > 1 and np.allclose(a[0], a[-1]): a = a[:-1]
    return a
ntomb = 0; ptomb = prep(tomb.buffer(50))
for f in load("edificacoes"):
    g = f["geometry"]; p = f["properties"]
    if not g: continue
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    shp = shape(g); c = shp.representative_point()
    if not ptomb.contains(c): continue
    ntomb += 1
    h = p.get("ed_alt_aprox") or (p.get("ed_num_pav") or 1) * 3.2
    h = max(2.5, float(h))
    idx = tree.query(c, predicate="intersects")
    e = setores[idx[0]][1] if len(idx) else 4
    sig = setores[idx[0]][2] if len(idx) else ""
    base = float(zat(np.array([c.x]), np.array([c.y]))[0])
    bid = len(meta); meta.append([p.get("ed_nome") or "", round(h, 1), ESC[e], sig, round(shp.area)])
    M = B[e]
    for poly in polys:
        ext = ring(poly[0])
        if len(ext) < 3: continue
        # orientação anti-horária para normais para fora
        if np.sum(ext[:, 0] * np.roll(ext[:, 1], -1) - np.roll(ext[:, 0], -1) * ext[:, 1]) < 0: ext = ext[::-1]
        n = len(ext); o = M["nv"]
        xy = ext - [X0, Y0]
        M["v"].append(np.column_stack([xy, np.full(n, base - 1.0)]))
        M["v"].append(np.column_stack([xy, np.full(n, base + h)]))
        M["nv"] += 2 * n
        M["fs"].append(n); M["fi"].extend(range(o + n, o + 2 * n)); M["h"].append(h); M["id"].append(bid)
        for k in range(n):
            a, b2 = k, (k + 1) % n
            M["fs"].append(4); M["fi"].extend([o + a, o + b2, o + n + b2, o + n + a]); M["h"].append(h); M["id"].append(bid)
for e, M in B.items():
    if not M["v"]: continue
    np.savez_compressed(f"{O}/edif_{e}.npz", v=np.vstack(M["v"]).astype(np.float32), fs=np.array(M["fs"], np.int32),
                        fi=np.array(M["fi"], np.int32), h=np.array(M["h"], np.float32), id=np.array(M["id"], np.int32))
    print(ESC[e], len(set(M["id"])), "edificações")
json.dump({"escalas": ESC, "edif": meta, "origem": [X0, Y0], "lake_z": LAKE_Z}, open(f"{O}/meta.json", "w"), ensure_ascii=False)
print("edificações na área tombada:", ntomb)

# ---------- vias (fitas sobre o relevo) ----------
def ribbons(feats, width, lift=0.35, clip=None):
    V, F = [], []; nv = 0
    for f in feats:
        g = f["geometry"]
        if not g: continue
        lines = g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]
        for ln in lines:
            a = np.asarray(ln)[:, :2]
            if len(a) < 2: continue
            if clip is not None and not clip.contains(Point(a[len(a) // 2])): continue
            d = np.gradient(a, axis=0); d /= (np.linalg.norm(d, axis=1)[:, None] + 1e-9)
            nrm = np.column_stack([-d[:, 1], d[:, 0]]) * width / 2
            L, R = a + nrm, a - nrm
            z = zat(a[:, 0], a[:, 1]) + lift
            n = len(a)
            V.append(np.column_stack([L - [X0, Y0], z])); V.append(np.column_stack([R - [X0, Y0], z]))
            for k in range(n - 1):
                F.append([nv + k, nv + k + 1, nv + n + k + 1, nv + n + k])
            nv += 2 * n
    return np.vstack(V).astype(np.float32), np.array(F, np.int32)
clipv = prep(tomb.buffer(1500))
v, fq = ribbons(load("vias_arruamento"), 7.0, clip=clipv); np.savez_compressed(f"{O}/vias_locais.npz", v=v, f=fq)
v, fq = ribbons(load("vias_rodoviario"), 16.0, lift=0.45, clip=clipv); np.savez_compressed(f"{O}/vias_rodovias.npz", v=v, f=fq)
v, fq = ribbons(load("rios"), 4.0, lift=0.2); np.savez_compressed(f"{O}/rios.npz", v=v, f=fq)

# ---------- água ----------
lv, lf = [], []; nv = 0
for g in (lago.geoms if isinstance(lago, MultiPolygon) else [lago]):
    ext = ring(g.exterior.coords); n = len(ext)
    lv.append(np.column_stack([ext - [X0, Y0], np.full(n, LAKE_Z)])); lf.append(list(range(nv, nv + n))); nv += n
np.savez_compressed(f"{O}/lago.npz", v=np.vstack(lv).astype(np.float32), fs=np.array([len(x) for x in lf], np.int32), fi=np.concatenate(lf).astype(np.int32))

# ---------- árvores (pontos para instanciar) ----------
T = []
for f in load("arvores_isoladas"):
    if f["geometry"]: T.append(f["geometry"]["coordinates"][:2])
rng = np.random.default_rng(7)
tomb1k = tomb.buffer(1000); ptomb1k = prep(tomb1k)
for m in mata:
    if not ptomb1k.intersects(m): continue
    nt = int(m.area / 90)
    if nt == 0: continue
    b = m.bounds; cand = rng.uniform([b[0], b[1]], [b[2], b[3]], size=(nt * 3, 2))
    cand = cand[contains_xy(m, cand[:, 0], cand[:, 1])][:nt]; T.extend(cand.tolist())
T = np.array(T); T = T[contains_xy(tomb1k, T[:, 0], T[:, 1])]
np.savez_compressed(f"{O}/arvores.npz", v=np.column_stack([T - [X0, Y0], zat(T[:, 0], T[:, 1])]).astype(np.float32),
                    s=rng.uniform(0.7, 1.4, len(T)).astype(np.float32))
print("árvores", len(T))

# ---------- espaços culturais ----------
EC = []
for f in load("espacos_culturais"):
    g = f["geometry"]
    if not g: continue
    x, y = g["coordinates"][:2]
    if not tomb.contains(Point(x, y)): continue
    nm = next((f["properties"][k] for k in f["properties"] if "nome" in k.lower() and f["properties"][k]), "")
    EC.append([x - X0, y - Y0, float(zat(np.array([x]), np.array([y]))[0]), nm])
json.dump(EC, open(f"{O}/espacos_culturais.json", "w"), ensure_ascii=False)
print("espaços culturais", len(EC)); print("PREP OK")
