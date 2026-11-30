"""Desenha o perfil longitudinal do Eixo Monumental como SVG (relevo real + prédios projetados, exagero vertical)."""
import json, sys

D = json.load(open(sys.argv[1]))
D["extra"] = [r[1:] for r in D["extra"]]
OUT = sys.argv[2]
W, H = 1600, 700
ML, MR, MT, MB = 70, 60, 150, 70
U0, U1 = -8300, 3900
EXAG = 8.0
ZMIN, ZMAX = 985.0, 1400.0
sx = (W - ML - MR) / (U1 - U0)
sy = sx * EXAG
BASE = H - MB


def X(u): return ML + (u - U0) * sx
def Y(z): return BASE - (z - ZMIN) * sy


TONS = {"Monumental": "#dfe3ea", "Residencial": "#d9e4cf", "Gregaria": "#efd6c3", "Gregária": "#efd6c3",
        "Bucolica": "#cfe0d5", "Bucólica": "#cfe0d5", "Complementar": "#e8e1d2", "Outros": "#e8e1d2"}
INK = "#3a2f26"
o = []
o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Figtree, Helvetica, Arial, sans-serif">')
o.append(f'<rect width="{W}" height="{H}" fill="#f4eee0"/>')
o.append(f'<text x="{ML}" y="44" font-size="28" font-weight="800" fill="{INK}">Corte longitudinal do Eixo Monumental</text>')
o.append(f'<text x="{ML}" y="72" font-size="15" fill="#6b5f52">Do Memorial JK à beira do Lago Paranoá, 12 km. Relevo real (curvas de 5 m da IDE‑DF) e prédios a até 170 m do eixo, com exagero vertical de 8×.</text>')
# grade de cotas
for z in (1000, 1050, 1100, 1150, 1200):
    o.append(f'<line x1="{ML}" x2="{W-MR}" y1="{Y(z):.1f}" y2="{Y(z):.1f}" stroke="#d9cfbb" stroke-width="1" stroke-dasharray="3 5"/>')
    o.append(f'<text x="{ML-8}" y="{Y(z)+4:.1f}" font-size="12" fill="#8a7d6c" text-anchor="end">{z} m</text>')
# lago
lz = D["lago_z"]
pts = D["perfil"]
lago = [p for p in pts if p[1] < lz + 0.5]
if lago:
    a, b = lago[0][0], lago[-1][0]
    o.append(f'<rect x="{X(a):.1f}" y="{Y(lz):.1f}" width="{X(b)-X(a):.1f}" height="{BASE-Y(lz):.1f}" fill="#a9cbd5"/>')
    o.append(f'<text x="{X(b)-6:.1f}" y="{Y(lz)-10:.1f}" font-size="13" fill="#3d6470" text-anchor="end">Lago Paranoá →</text>')
# prédios: do mais distante ao mais próximo do eixo
pr = sorted(D["predios"] + D["extra"], key=lambda r: -r[5])
for u0, u1, h, zb, esc, dist, nome in pr:
    x0, x1 = X(u0), X(u1)
    if x1 - x0 < 0.8:
        x1 = x0 + 0.8
    y1 = Y(zb + h)
    y0 = Y(zb)
    op = 0.55 if dist > 90 else 1.0
    if nome == "Torre de TV":
        cx = (x0 + x1) / 2
        o.append(f'<path d="M{cx-5:.1f},{y0:.1f} L{cx-1.2:.1f},{y1+40:.1f} L{cx:.1f},{y1:.1f} L{cx+1.2:.1f},{y1+40:.1f} L{cx+5:.1f},{y0:.1f} Z" fill="#c9cbcd" stroke="{INK}" stroke-width="1"/>')
        continue
    o.append(f'<rect x="{x0:.1f}" y="{y1:.1f}" width="{x1-x0:.1f}" height="{y0-y1:.1f}" fill="{TONS.get(esc, "#e8e1d2")}" '
             f'stroke="{INK}" stroke-width="0.8" opacity="{op}"/>')
# terreno (por cima da base dos prédios)
d = "M" + " L".join(f"{X(u):.1f},{Y(z):.1f}" for u, z in pts) + f" L{X(pts[-1][0]):.1f},{BASE} L{X(pts[0][0]):.1f},{BASE} Z"
o.append(f'<path d="{d}" fill="#d8c39a" stroke="{INK}" stroke-width="1.6"/>')
o.append(f'<rect x="{ML}" y="{BASE}" width="{W-ML-MR}" height="6" fill="{INK}"/>')
# rótulos dos marcos: fileiras escolhidas para não colidir
fim_fileira = [-1e9] * 4
for nome, u in sorted(D["marcos"], key=lambda m: m[1]):
    zt = max(z for uu, z in pts if abs(uu - u) < 40)
    alto = max([zb + h for u0, u1, h, zb, esc, dist, n in D["predios"] + D["extra"] if u0 - 20 <= u <= u1 + 20 and dist < 120] + [zt])
    larg = len(nome) * 8.2
    xc = X(u)
    fila = next((k for k in range(4) if xc - larg / 2 > fim_fileira[k] + 12), 3)
    fim_fileira[fila] = xc + larg / 2
    ly = 150 + fila * 22
    o.append(f'<line x1="{xc:.1f}" x2="{xc:.1f}" y1="{ly+5}" y2="{Y(alto)-4:.1f}" stroke="#8a7d6c" stroke-width="0.8"/>')
    o.append(f'<text x="{xc:.1f}" y="{ly}" font-size="13" font-weight="600" fill="{INK}" text-anchor="middle">{nome}</text>')
# escala gráfica
x = W - MR - 220
o.append(f'<line x1="{x}" x2="{x+1000*sx:.1f}" y1="{BASE+36}" y2="{BASE+36}" stroke="{INK}" stroke-width="3"/>')
o.append(f'<text x="{x+500*sx:.1f}" y="{BASE+56}" font-size="12" fill="{INK}" text-anchor="middle">1 km</text>')
o.append(f'<text x="{ML}" y="{BASE+40}" font-size="12" fill="#6b5f52">Oeste</text>')
o.append(f'<text x="{x-20}" y="{BASE+40}" font-size="12" fill="#6b5f52" text-anchor="end">Leste</text>')
# legenda das escalas
lx = ML + 520
for i, (k, c) in enumerate((("Monumental", "#dfe3ea"), ("Residencial", "#d9e4cf"), ("Gregária", "#efd6c3"), ("Bucólica", "#cfe0d5"))):
    o.append(f'<rect x="{lx+i*120}" y="{BASE+28}" width="14" height="14" fill="{c}" stroke="{INK}" stroke-width="0.8"/>')
    o.append(f'<text x="{lx+i*120+20}" y="{BASE+40}" font-size="12" fill="{INK}">{k}</text>')
o.append('</svg>')
open(OUT, "w").write("\n".join(o))
print("ok", OUT)
