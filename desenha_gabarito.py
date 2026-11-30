#!/usr/bin/env python3
"""Planta das superquadras: todos os blocos em cinza; em vermelho os que têm 2+ pavimentos acima da régua
da faixa, em azul os que têm 2+ abaixo (contagem do cadastro de edificações da IDE-DF).
Uso: desenha_gabarito.py gabarito_sq.json plano.json saida.svg"""
import json, sys, math, collections
import numpy as np
G = json.load(open(sys.argv[1])); PL = json.load(open(sys.argv[2])); OUT = sys.argv[3]
MODA = {100: 8, 200: 9, 300: 8, 400: 4}
ANG = math.radians(17.3 + 90)          # alas na horizontal, Eixo Monumental na vertical
R = np.array([[math.cos(ANG), -math.sin(ANG)], [math.sin(ANG), math.cos(ANG)]])
rot = lambda a: np.asarray(a)[..., :2] @ R.T
B = G["blocos"]
pts = np.vstack([rot(np.array(b["ring"])) for b in B])
x0, y0 = pts.min(0) - 250; x1, y1 = pts.max(0) + 250
W = 1600; TOPO = 110; S = W / (x1 - x0); Hh = int((y1 - y0) * S) + 150 + TOPO
px = lambda p: ((p[..., 0] - x0) * S, Hh - 150 - (p[..., 1] - y0) * S)
INK = "#3a2f26"; CINZA = "#b9b2a6"; VERM = "#c8303f"; AZUL = "#2563a8"
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {Hh}" font-family="Helvetica, Arial, sans-serif">',
     f'<rect width="{W}" height="{Hh}" fill="#faf6ec"/>']


def path(p, **a):
    X, Y = px(p)
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in zip(X, Y))
    return f'<path d="{d}" ' + " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in a.items()) + "/>"


o.append(f'<clipPath id="mapa"><rect x="0" y="{TOPO}" width="{W}" height="{Hh - TOPO - 100}"/></clipPath><g clip-path="url(#mapa)">')
for k in ("eixo_rodoviario", "eixo_monumental"):
    o.append(path(rot(np.array(PL[k])), fill="none", stroke="#d9cfbd", stroke_width=10, stroke_linecap="round"))
o.append("</g>")
fora = collections.defaultdict(list)
for b in B:
    d = b["pav"] - MODA[b["faixa"]]
    r = rot(np.array(b["ring"]))
    if abs(d) >= 2:
        fora[b["end"].rsplit(" BL", 1)[0]].append((d, r))
        continue
    o.append(path(r, fill=CINZA, stroke="none") .replace("/>", ' />'))
for q, lst in fora.items():
    for d, r in lst:
        c = r.mean(0); r2 = c + (r - c) * 1.6
        o.append(path(r2, fill=VERM if d > 0 else AZUL, stroke=INK, stroke_width=0.6))
# rótulos das quadras com mais blocos fora da régua
ocup = []
for q, lst in sorted(fora.items(), key=lambda kv: -len(kv[1])):
    if len(lst) < 2:
        continue
    c = np.vstack([r for _, r in lst]).mean(0)
    X, Y = px(c[None])
    X, Y = float(X[0]), float(Y[0])
    for dy in (-26, 30, -48, 52):
        bx = (X - 48, Y + dy - 15, X + 48, Y + dy + 5)
        if all(bx[2] < a[0] or bx[0] > a[2] or bx[3] < a[1] or bx[1] > a[3] for a in ocup):
            ocup.append(bx)
            n_a = sum(1 for d, _ in lst if d > 0); n_b = len(lst) - n_a
            cor = VERM if n_a >= n_b else AZUL
            o.append(f'<line x1="{X:.1f}" y1="{Y:.1f}" x2="{X:.1f}" y2="{Y + dy - (-4 if dy < 0 else 12):.1f}" stroke="{INK}" stroke-width="0.8"/>')
            o.append(f'<text x="{X:.1f}" y="{Y + dy:.1f}" font-size="15" text-anchor="middle" fill="{cor}" font-weight="700">{q} · {len(lst)}</text>')
            break
# título, legenda, escala e norte
n_a = sum(1 for lst in fora.values() for d, _ in lst if d > 0); n_b = sum(1 for lst in fora.values() for d, _ in lst if d < 0)
o.append(f'<text x="40" y="52" font-size="26" font-weight="700" fill="{INK}">Gabarito das superquadras: quem sai da régua</text>')
o.append(f'<text x="40" y="82" font-size="16" fill="{INK}">{len(B)} blocos residenciais das superquadras 100, 200, 300 e 400 · {n_a} com 2+ pavimentos acima da régua da faixa · {n_b} com 2+ abaixo</text>')
ly = Hh - 70
for i, (cor, txt) in enumerate(((CINZA, "na régua (até 1 pavimento de diferença)"), (VERM, "2 ou mais pavimentos acima"), (AZUL, "2 ou mais abaixo"))):
    xx = 40 + i * 400
    o.append(f'<rect x="{xx}" y="{ly - 14}" width="22" height="16" fill="{cor}" stroke="{INK}" stroke-width="{0 if i == 0 else 0.6}"/>')
    o.append(f'<text x="{xx + 32}" y="{ly}" font-size="15" fill="{INK}">{txt}</text>')
o.append(f'<text x="40" y="{Hh - 36}" font-size="13" fill="#6b5f52">Régua da faixa = número de pavimentos mais comum no cadastro (100 e 300: 8; 200: 9; 400: 4), que conta pilotis e cobertura; a regra é 6 pavimentos sobre pilotis (3 nas 400). Blocos fora da régua aparecem ampliados.</text>')
km = 1000 * S
o.append(f'<line x1="{W - 60 - km:.1f}" y1="{ly - 6}" x2="{W - 60}" y2="{ly - 6}" stroke="{INK}" stroke-width="3"/>')
o.append(f'<text x="{W - 60 - km / 2:.1f}" y="{ly - 14}" font-size="14" text-anchor="middle" fill="{INK}">1 km</text>')
nv = rot(np.array([[0.0, 1.0]]))[0]
cx, cy = W - 70, 70
o.append(f'<line x1="{cx - nv[0] * 26:.1f}" y1="{cy + nv[1] * 26:.1f}" x2="{cx + nv[0] * 26:.1f}" y2="{cy - nv[1] * 26:.1f}" stroke="{INK}" stroke-width="2.5" marker-end="url(#seta)"/>')
o.insert(2, f'<defs><marker id="seta" markerWidth="10" markerHeight="10" refX="5" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker></defs>')
o.append(f'<text x="{cx + nv[0] * 44:.1f}" y="{cy - nv[1] * 44 + 5:.1f}" font-size="15" font-weight="700" text-anchor="middle" fill="{INK}">N</text>')
o.append("</svg>")
open(OUT, "w").write("\n".join(o))
print("ok", n_a, n_b, len(fora), W, Hh)
