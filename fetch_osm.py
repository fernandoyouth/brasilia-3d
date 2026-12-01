#!/usr/bin/env python3
"""OpenStreetMap (Overpass) para o mapa web: embaixadas e representações diplomáticas, paradas de ônibus
e linhas de ônibus (relações route=bus) na área do modelo. Grava data/osm_*.json (dados © colaboradores do OSM, ODbL)."""
import json, os, ssl, urllib.request, urllib.parse, certifi
from pyproj import Transformer
H = os.path.expanduser("~/Brasilia3D")
CTX = ssl.create_default_context(cafile=certifi.where())
URLS = ["https://lz4.overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter"]
import time
env = json.load(open(f"{H}/data/envelope.json"))
tr = Transformer.from_crs(31983, 4326, always_xy=True)
lo0, la0 = tr.transform(env[0], env[1]); lo1, la1 = tr.transform(env[2], env[3])
BB = f"{la0:.5f},{lo0:.5f},{la1:.5f},{lo1:.5f}"


def ov(q, nome):
    p = f"{H}/data/osm_{nome}.json"
    if os.path.exists(p):
        print(nome, "skip"); return json.load(open(p))
    for t in range(8):
        url = URLS[t % len(URLS)]
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": "Brasilia3D/1.0 (github.com/fernandoyouth/brasilia-3d)"})
            with urllib.request.urlopen(req, timeout=330, context=CTX) as r:
                d = json.loads(r.read()); break
        except Exception as e:
            print("  tentativa", t + 1, url.split("/")[2], e, flush=True); time.sleep(5)
    else:
        raise SystemExit(f"Overpass falhou para {nome}")
    json.dump(d, open(p, "w")); print(nome, len(d["elements"]), flush=True); return d


ov(f'[out:json][timeout:120];(nwr["office"="diplomatic"]({BB});nwr["amenity"="embassy"]({BB}););out center tags;', "diplomatico")
ov(f'[out:json][timeout:120];(node["highway"="bus_stop"]({BB});node["public_transport"="platform"]["bus"="yes"]({BB}););out body;', "paradas")
ov(f'[out:json][timeout:200];rel["route"="bus"]({BB});out body;', "linhas")
