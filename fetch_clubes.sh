#!/bin/zsh
# clubes no OpenStreetMap (área do modelo) -> data/osm_clubes.json, com retentativas
cd ~/Brasilia3D
Q='[out:json][timeout:120];(nwr["club"](-15.90,-48.02,-15.68,-47.76);nwr["leisure"]["name"~"Clube|Iate|AABB|ASBAC|Assefaz|ASCADE|APCEF|AABR|Golfe|Hípica|Minas Brasília|Monte Líbano|Cota Mil|Motonáutica|Nipo|CASSAB|Caça e Pesca|Associação"](-15.90,-48.02,-15.68,-47.76););out geom tags;'
espera=10
for k in 1 2 3 4 5 6 7 8; do
  for u in https://overpass.private.coffee/api/interpreter https://lz4.overpass-api.de/api/interpreter https://overpass-api.de/api/interpreter https://maps.mail.ru/osm/tools/overpass/api/interpreter; do
    curl -s -m 150 -A "Brasilia3D/1.0 (mapa web)" --data-urlencode "data=$Q" $u -o /tmp/clubes.json
    if python3 -c "import json;json.load(open('/tmp/clubes.json'))" 2>/dev/null; then mv /tmp/clubes.json data/osm_clubes.json; echo "ok $u"; exit 0; fi
    echo "falhou $u"; sleep $espera
  done
  espera=$((espera*2))
done
exit 1
