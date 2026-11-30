#!/usr/bin/env python3
"""Camadas para as histórias com dados: população por setor censitário (Censo 2010, IDE-DF)
e lotes registrados com a altura máxima permitida (pn_alt_max)."""
import json, os
from fetch_data import fetch, OUT

env = json.load(open(f"{OUT}/envelope.json"))
if isinstance(env, dict):
    env = [env[k] for k in ("xmin", "ymin", "xmax", "ymax")]
fetch("censo_setores", "DADOS_CENSITARIOS", 0, env, page=500)
fetch("lotes_registrados", "CADASTRO_TERRITORIAL", 10, env, page=2000)
for k in ("censo_setores", "lotes_registrados"):
    fs = json.load(open(f"{OUT}/{k}.geojson"))["features"]
    print(k, len(fs), sorted(fs[0]["properties"].keys())[:80] if fs else None)
