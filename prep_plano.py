#!/usr/bin/env python3
"""Geometria do plano de Lúcio Costa para desenhar sobre a maquete: cruz dos eixos, triângulo dos Três Poderes, contornos das escalas."""
import os, json, math, numpy as np
from shapely.geometry import shape, LineString, MultiLineString, Polygon, MultiPolygon
from shapely.ops import linemerge, unary_union
H = os.path.expanduser("~/Brasilia3D"); D = f"{H}/data"; S = f"{H}/scene"
X0, Y0 = 190600.0, 8251400.0
t = np.load(f"{S}/terrain.npz"); Z = t["Z"]; tx0, ty0, R = float(t["x0"]), float(t["y0"]), float(t["res"])
def zg(x, y):
    j = min(max((x - tx0)/R, 0), Z.shape[1]-1.001); i = min(max((y - ty0)/R, 0), Z.shape[0]-1.001)
    i0, j0 = int(i), int(j); di, dj = i - i0, j - j0
    return float(Z[i0, j0]*(1-di)*(1-dj) + Z[i0+1, j0]*di*(1-dj) + Z[i0, j0+1]*(1-di)*dj + Z[i0+1, j0+1]*di*dj)
def drape(coords, lift, step=25.0):
    ls = LineString(coords); n = max(2, int(ls.length / step)); out = []
    for k in range(n + 1):
        p = ls.interpolate(k / n, normalized=True); out.append([p.x, p.y, zg(p.x, p.y) + lift])
    return out
TH = math.radians(-17.3); U = (math.cos(TH), math.sin(TH)); CN = (2571.0, -263.0)
def P(du, dv=0.0): return (CN[0] + U[0]*du - U[1]*dv, CN[1] + U[1]*du + U[0]*dv)
out = {}
out["eixo_monumental"] = drape([P(-8200), P(380)], 30)
ev = json.load(open(f"{D}/vias_rodoviario.geojson"))["features"]
lines = [shape(f["geometry"]) for f in ev if (f["properties"].get("nome") or "") == "ERN/ERS/DF-002" and f["geometry"]]
pts = np.array([c for l in lines for c in (l.coords if l.geom_type == "LineString" else [q for g in l.geoms for q in g.coords])])[:, :2]
A = np.column_stack([2*pts[:, 0], 2*pts[:, 1], np.ones(len(pts))]); bb = (pts**2).sum(1)
cx, cy, cc = np.linalg.lstsq(A, bb, rcond=None)[0]
ang = np.degrees(np.arctan2(pts[:, 1] - cy, pts[:, 0] - cx)); bins = np.round(ang / 0.4)
curva = []
for b in np.unique(bins):
    q = pts[bins == b]; ang_b = b * 0.4; curva.append((ang_b, q[:, 0].mean(), q[:, 1].mean()))
curva.sort(); xy = [(x - X0, y - Y0) for _, x, y in curva]
ls = LineString(xy)
out["eixo_rodoviario"] = drape(xy, 30)
out["eixo_rodoviario_km"] = round(ls.length / 1000, 1)
tri = [CN, P(300, 150), P(300, -150), CN]
out["triangulo"] = drape(tri, 18, 10)
ESC = {0: "Monumental", 1: "Residencial", 2: "Gregária", 3: "Bucólica"}
MAP = {0: "EMI EMO PTP PMU ETO SPP SAFN SAFS SGMN SCTN SCTS SDC SAM",
       1: "SHCN SHCS SCLRN SCRN SCRS SHIGS SHCGN SEPN SEPS ERN ERS SGAN SGAS",
       2: "SCS SCN SBS SBN SAUS SAUN SHS SHN SDS SDN SRTVS SRTVN SMHS SMHN SHLS SHLN PFR",
       3: "AVPR SCEN SCES SEN SES SRPN SRPS PQEB PQEN"}
setores = json.load(open(f"{D}/ppcub_setores.geojson"))["features"]
esc = {}
for k, sig in MAP.items():
    toks = sig.split(); polys = []
    for f in setores:
        s = f["properties"]["sigla"].strip()
        if any(s == tk or s.startswith(tk + " ") for tk in toks): polys.append(shape(f["geometry"]).buffer(0))
    u = unary_union(polys).buffer(20).buffer(-20).simplify(15)
    geoms = list(u.geoms) if isinstance(u, MultiPolygon) else [u]
    rings = [drape([(x - X0, y - Y0) for x, y in g.exterior.coords], 12) for g in geoms if g.area > 60000]
    c = max(geoms, key=lambda g: g.area).representative_point()
    esc[ESC[k]] = {"aneis": rings, "rotulo": [c.x - X0, c.y - Y0, zg(c.x - X0, c.y - Y0) + 140]}
out["escalas"] = esc
cm = P(-4300, 260); out["rotulo_monumental_eixo"] = [cm[0], cm[1], zg(*cm) + 90]
er = ls.interpolate(0.18, normalized=True); out["rotulo_rodoviario"] = [er.x - X0, er.y - Y0, zg(er.x - X0, er.y - Y0) + 90]
json.dump(out, open(f"{S}/plano.json", "w"))
print("eixo rodoviário km:", out["eixo_rodoviario_km"], "| escalas:", {k: len(v["aneis"]) for k, v in esc.items()})
