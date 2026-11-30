#!/usr/bin/env python3
"""Localiza os imóveis funcionais (Portal da Transparência) nos lotes registrados da IDE-DF.
Saída: data/imoveis_funcionais/funcionais_geo.json  (um registro por imóvel, sem dados pessoais)."""
import os, re, csv, glob, json, ssl, time, certifi, urllib.request, urllib.parse, collections
CTX = ssl.create_default_context(cafile=certifi.where())
D = os.path.expanduser("~/Brasilia3D/data/imoveis_funcionais")
URL = "https://www.geoservicos.ide.df.gov.br/arcgis/rest/services/Publico/CADASTRO_TERRITORIAL/MapServer/10/query"
CACHE = f"{D}/lotes_cache.json"
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

def query(where):
    if where in cache: return cache[where]
    p = urllib.parse.urlencode({"where": where, "outFields": "pu_end_cart,pu_end_usual,qd_setor,qd_quadra,qd_lote,pu_ra",
                                "returnGeometry": "true", "outSR": 31983, "f": "geojson"})
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL, data=p.encode()), timeout=120, context=CTX) as r:
                fs = json.loads(r.read()).get("features", []); break
        except Exception as e:
            err = e; time.sleep(3 * (t + 1))
    else:
        raise RuntimeError(err)
    cache[where] = fs; json.dump(cache, open(CACHE, "w")); return fs

def norm(s): return re.sub(r"\s+", " ", s.upper().replace("\xa0", " ").replace(".", " ").replace(",", " ")).strip()

def parse(addr):
    a = norm(addr)
    m = re.match(r"(SQ[NS])\s*0*(\d{3})\s+(?:BL(?:OCO)?\s+)?([A-Z])\b", a)
    if m: return {"tipo": "SQ", "quadra": f"{m[1]} {m[2]}", "bloco": m[3]}
    m = re.match(r"SHCE ?/?S\s*0*(\d{3,4})\s+(?:BL(?:OCO)?\s+)?([A-Z])\b", a) or re.match(r"SHCES\s*0*(\d{3,4})\s+(?:BL(?:OCO)?\s+)?([A-Z])\b", a)
    if m: return {"tipo": "SHCES", "quadra": m[1], "bloco": m[2]}
    m = re.match(r"AOS\s*0*(\d+)\s+(?:BL(?:OCO)?\s+)?([A-Z])\b", a)
    if m: return {"tipo": "AOS", "quadra": f"AOS {m[1]}", "bloco": m[2]}
    m = re.match(r"SHCGN\s*0*(\d{3})\s+(?:BL(?:OCO)?\s+)?([A-Z])\b", a)
    if m: return {"tipo": "SHCGN", "quadra": m[1], "bloco": m[2]}
    m = re.match(r"SHIGS\s*0*(\d{3})\s+(?:BL(?:OCO)?\s+)?([A-Z])\b", a)
    if m: return {"tipo": "SHIGS", "quadra": m[1], "bloco": m[2]}
    m = re.match(r"SHIS\s+(QL|QI)\s*0*(\d+)\s+CONJ(?:UNTO)?\s*0*(\d+)\s+CASA\s*0*(\d+)", a)
    if m: return {"tipo": "SHIS", "quadra": f"{m[1]} {m[2]}", "conj": m[3], "casa": m[4]}
    m = re.match(r"(QI|QS|QND|QNJ|QE)\s*0*(\d+)\s+(?:LT|LOTE)\s*0*(\d+)", a)
    if m: return {"tipo": "LOTE", "quadra": f"{m[1]} {m[2]}", "lote": m[3]}
    m = re.match(r"(QND|QNJ)\s*0*(\d+)\s+CASA\s*0*(\d+)", a)
    if m: return {"tipo": "CASA", "quadra": f"{m[1]} {m[2]}", "casa": m[3]}
    m = re.match(r"(QI|QE)\s*0*(\d+)\s+(?:BL(?:OCO)?\s+)?([A-Z])\b", a)
    if m: return {"tipo": "QIBL", "quadra": f"{m[1]} {m[2]}", "bloco": m[3]}
    return None

def centroid(g):
    pts = []
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for p in polys: pts += p[0]
    return [sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)]

def find(p):
    t = p["tipo"]
    if t == "SQ":
        fs = query(f"qd_quadra = '{p['quadra']}' or pu_end_usual like '%{p['quadra']} BL%'")
        fs = [f for f in fs if p['quadra'] in norm(f["properties"]["pu_end_usual"] or "")]
        return [f for f in fs if re.search(rf"\bBL {p['bloco']}\b", norm(f["properties"]["pu_end_usual"] or ""))]
    if t in ("SHCES", "SHCGN", "SHIGS"):
        fs = query(f"pu_end_usual like '%{t if t != 'SHCES' else 'SHCES'}%{p['quadra']}%' or pu_end_cart like '%{t}%{p['quadra']}%'")
        return [f for f in fs if re.search(rf"\b0*{p['quadra']}\b.*\bBL {p['bloco']}\b", norm((f["properties"]["pu_end_usual"] or "") + " " + (f["properties"]["pu_end_cart"] or "")))]
    if t == "AOS":
        fs = query(f"pu_end_usual like '%{p['quadra']}%' or pu_end_cart like '%{p['quadra']}%'")
        return [f for f in fs if re.search(rf"\bBL {p['bloco']}\b", norm(f["properties"]["pu_end_usual"] or ""))]
    if t == "SHIS":
        fs = query(f"pu_end_cart like '%SHIS {p['quadra']}%'")
        return [f for f in fs if re.search(rf"\bCJ 0*{p['conj']}\b.*\b(LT|CS|CASA) 0*{p['casa']}\b", norm(f["properties"]["pu_end_cart"] or ""))]
    if t == "LOTE":
        fs = query(f"qd_quadra = '{p['quadra']}'")
        return [f for f in fs if norm(f["properties"]["qd_lote"] or "") in (f"LT {p['lote']}", f"LT 0{p['lote']}")]
    if t == "CASA":
        fs = query(f"qd_quadra = '{p['quadra']}'")
        return [f for f in fs if re.search(rf"\b(LT|CS|CASA) 0*{p['casa']}\b", norm(f["properties"]["qd_lote"] or ""))]
    if t == "QIBL":
        fs = query(f"qd_quadra = '{p['quadra']}'")
        return [f for f in fs if re.search(rf"\bBL {p['bloco']}\b", norm(f["properties"]["pu_end_usual"] or ""))]
    return []

out, stats = [], collections.Counter()
for f in sorted(glob.glob(f"{D}/*/*ListaImoveis.csv")):
    org = os.path.basename(f).split("_")[1]
    for r in csv.DictReader(open(f, encoding="latin1"), delimiter=";"):
        addr = r["ENDEREÇO"].strip(); p = parse(addr); rec = {"orgao": org, "endereco": addr, "situacao": r["SITUAÇÃO"], "parse": p}
        hits = find(p) if p else []
        ras = {h["properties"]["pu_ra"] for h in hits}
        if hits:
            h = hits[0]; rec.update({"x": centroid(h["geometry"])[0], "y": centroid(h["geometry"])[1], "lote": h["properties"]["pu_end_cart"],
                                     "lote_geom": h["geometry"], "ambiguo": len(ras) > 1 or len(hits) > 2})
            stats["ok_ambiguo" if rec["ambiguo"] else "ok"] += 1
        else:
            stats["sem_parse" if not p else "nao_achado"] += 1
        out.append(rec)
json.dump(out, open(f"{D}/funcionais_geo.json", "w"), ensure_ascii=False)
print(dict(stats), "total", len(out))
miss = collections.Counter(re.sub(r"\d", "#", norm(r["endereco"]))[:22] for r in out if "x" not in r)
print(miss.most_common(25))
