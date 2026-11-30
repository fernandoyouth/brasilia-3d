#!/usr/bin/env python3
"""Baixa as camadas da IDE-DF (SEDUH) para o modelo 3D do Plano Piloto. EPSG 31983."""
import os, json, time, ssl, certifi, urllib.request, urllib.parse
CTX = ssl.create_default_context(cafile=certifi.where())
B = "https://www.geoservicos.ide.df.gov.br/arcgis/rest/services/Publico"
OUT = os.path.expanduser("~/Brasilia3D/data")

def get(url, params, tries=5):
    q = urllib.parse.urlencode(params)
    for t in range(tries):
        try:
            req = urllib.request.Request(url, data=q.encode(), headers={"User-Agent": "Brasilia3D/1.0"})
            with urllib.request.urlopen(req, timeout=180, context=CTX) as r:
                return json.loads(r.read())
        except Exception as e:
            err = e; time.sleep(4 * (t + 1))
    raise RuntimeError(f"{url}: {err}")

def layer_id(service, name):
    d = get(f"{B}/{service}/MapServer", {"f": "json"})
    for l in d["layers"]:
        if l["name"].strip().lower() == name.lower():
            return l["id"]
    raise KeyError(name)

def fetch(key, service, lid, env=None, where="1=1", page=1000, simplify=None):
    path = f"{OUT}/{key}.geojson"
    if os.path.exists(path):
        print(key, "skip"); return
    url = f"{B}/{service}/MapServer/{lid}/query"
    feats, off = [], 0
    while True:
        p = {"where": where, "outFields": "*", "returnGeometry": "true", "outSR": 31983,
             "f": "geojson", "resultOffset": off, "resultRecordCount": page}
        if simplify: p["maxAllowableOffset"] = simplify
        if env:
            p.update({"geometry": ",".join(map(str, env)), "geometryType": "esriGeometryEnvelope",
                      "inSR": 31983, "spatialRel": "esriSpatialRelIntersects"})
        d = get(url, p)
        fs = d.get("features", [])
        feats += fs
        print(f"  {key}: {len(feats)}", flush=True)
        if len(fs) < page and not d.get("exceededTransferLimit") and not d.get("properties", {}).get("exceededTransferLimit"):
            break
        if not fs: break
        off += len(fs)
    json.dump({"type": "FeatureCollection", "features": feats}, open(path, "w"))
    print(key, len(feats), "ok")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fetch("area_tombada", "LIMITES", 0)
    fetch("ppcub_setores", "PPCUB", 1)
    xs, ys = [], []
    for f in json.load(open(f"{OUT}/area_tombada.geojson"))["features"]:
        g = f["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            for ring in poly:
                for x, y in ring: xs.append(x); ys.append(y)
    m = 300
    env = (min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m)
    print("envelope", env)
    json.dump(env, open(f"{OUT}/envelope.json", "w"))
    fetch("edificacoes", "CADASTRO_TERRITORIAL", 5, env, page=2000)
    fetch("lagos", "HIDROGRAFIA", 2, env)
    fetch("rios", "HIDROGRAFIA", 3, env)
    fetch("parques", "EQUIPAMENTOS_URBANOS", 7, env)
    fetch("espacos_culturais", "EQUIPAMENTOS_URBANOS", 1, env)
    fetch("vias_arruamento", "SISTEMA_VIARIO", 8, env, page=2000)
    fetch("vias_rodoviario", "SISTEMA_VIARIO", 9, env, page=2000)
    # fetch("pontes_viadutos", "SISTEMA_VIARIO", 0, env)
    fetch("curvas_5m", "CURVAS_NIVEL", 0, env, page=20, simplify=4)
    fetch("massa_arborea", "VEGETACAO", layer_id("VEGETACAO", "Massa arbórea"), env, page=2000)
    fetch("arvores_isoladas", "VEGETACAO", layer_id("VEGETACAO", "Árvores isoladas"), env, page=2000)
    fetch("evolucao_ocupacao", "CONTROLE_URBANO", 13, env, page=10)
    print("FIM")
