#!/usr/bin/env python3
"""Árvores frutíferas do projeto Pomar Urbano (iNaturalist) no Plano Piloto -> data/inat_pomar.json.
Guarda só observações com licença aberta (cc0, cc-by, cc-by-nc) e localização não ocultada."""
import json, os, time, subprocess
H = os.path.expanduser("~/Brasilia3D")
OK = {"cc0", "cc-by", "cc-by-nc"}
url0 = ("https://api.inaturalist.org/v1/observations?project_id=pomar-urbano&nelat=-15.68&nelng=-47.76&swlat=-15.92&swlng=-48.04"
        "&per_page=200&order_by=id&order=asc&locale=pt-BR")
out, idab, tot = [], 0, 0
while True:
    for k in range(4):
        try:
            d = json.loads(subprocess.run(["curl", "-s", "-m", "60", "-A", "Brasilia3D/1.0 (mapa web)", f"{url0}&id_above={idab}"], capture_output=True, check=True).stdout); break
        except Exception as e:
            print("retry", e); time.sleep(5)
    rs = d["results"]
    if not rs: break
    for o in rs:
        tot += 1; idab = o["id"]
        if (o.get("license_code") or "").lower() not in OK or o.get("obscured") or not o.get("location"): continue
        t = o.get("taxon") or {}
        lat, lon = map(float, o["location"].split(","))
        ph = (o.get("photos") or [{}])[0]
        out.append({"id": o["id"], "lat": lat, "lon": lon, "sp": t.get("name") or "", "rank": t.get("rank") or "",
                    "pop": t.get("preferred_common_name") or "", "nat": t.get("native"),
                    "data": o.get("observed_on") or "", "autor": (o.get("user") or {}).get("login") or "",
                    "lic": o.get("license_code"), "q": o.get("quality_grade"), "acc": o.get("positional_accuracy"),
                    "foto": (ph.get("url") or "").replace("/square.", "/small."), "flic": ph.get("license_code")})
    print(tot, len(out), flush=True); time.sleep(1.1)
json.dump({"fonte": "Projeto Pomar Urbano, iNaturalist (api.inaturalist.org)", "baixado": time.strftime("%Y-%m-%d"), "obs": out},
          open(f"{H}/data/inat_pomar.json", "w"), ensure_ascii=False)
print("total", tot, "abertas", len(out))
