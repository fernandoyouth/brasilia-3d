#!/usr/bin/env python3
"""Imóveis do Congresso a partir do que Câmara e Senado já publicam (sem dados pessoais).
Fontes: Câmara – registros dos imóveis da União à disposição da Câmara (2015) + guia de imprensa (reserva técnica);
Senado – Ato da Comissão Diretora 13/2013 e plano de desocupação de imóveis funcionais (2025)."""
import os, json
H = os.path.expanduser("~/Brasilia3D")
src = open(f"{H}/geocode_funcionais.py").read().split("out, stats =")[0]
g = {}; exec(src, g)
parse, find, centroid = g["parse"], g["find"], g["centroid"]
F_C15 = "Câmara – registros dos imóveis da União (2015)"; F_CRT = "Câmara – reserva técnica (guia de imprensa / Ato da Mesa 102/2023)"
F_S13 = "Senado – Ato da Comissão Diretora 13/2013"; F_SPD = "Senado – plano de desocupação de imóveis funcionais (2025)"
itens = []
for q, bls in (("SQS 111", "GI"), ("SQS 311", "ABI"), ("SQN 202", "IJKL"), ("SQN 302", "ABCDEFGHI")):
    for b in bls: itens.append(("Câmara", f"{q} BL {b}", "apartamentos funcionais (bloco)", F_C15))
for a in ("SQN 106 BL I", "SQN 112 BL D", "SQN 304 BL B", "SQS 114 BL H", "SQS 203 BL I", "SQS 316 BL B"):
    itens.append(("Câmara", a, "reserva técnica (unidades avulsas)", F_CRT))
itens.append(("Câmara", "SHIS QL 12 CONJ 11 CASA 5", "residência oficial da Presidência da Câmara", F_C15))
for b in "CDG": itens.append(("Senado", f"SQS 309 BL {b}", "apartamentos funcionais de senadores (bloco)", F_S13))
itens.append(("Senado", "SQS 316 BL C", "imóveis residenciais cedidos/reserva", F_S13))
itens.append(("Senado", "SQS 302 BL C", "unidade funcional cedida", F_SPD))
out, falta = [], []
for casa, end, cat, fonte in itens:
    p = parse(end); hits = find(p) if p else []
    if hits:
        h = hits[0]; c = centroid(h["geometry"])
        out.append({"casa": casa, "endereco": end, "categoria": cat, "fonte": fonte, "lote": h["properties"]["pu_end_cart"], "lote_geom": h["geometry"], "x": c[0], "y": c[1]})
    else: falta.append(end)
json.dump(out, open(f"{H}/data/imoveis_funcionais/congresso_geo.json", "w"), ensure_ascii=False)
print("localizados", len(out), "de", len(itens), "| faltando:", falta)
