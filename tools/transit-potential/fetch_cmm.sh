#!/bin/bash
cd "$(dirname "$0")"
UA="observatoire-mobilite-durable/1.0 (contact: nicolas.marcotte1@gmail.com)"
# 1) municipalités admin_level=8 dans l'aire CMM (rel 15936032)
cat > qcmm.txt <<'Q'
[out:json][timeout:180];
rel["boundary"="administrative"]["admin_level"="8"](area:3615936032);
out geom;
Q
for attempt in 1 2 3 4 5 6 7 8; do
  curl -sS -m 220 -A "$UA" -X POST --data-urlencode "data@qcmm.txt" "https://overpass-api.de/api/interpreter" -o cmm_munis.json 2>/dev/null
  if node -e "const d=require('./cmm_munis.json');process.exit(d.elements&&d.elements.length>50?0:1)" 2>/dev/null; then echo "OK munis: $(node -e "console.log(require('./cmm_munis.json').elements.length)")"; break; else echo "retry munis $attempt"; sleep $((attempt*12)); fi
done
# 2) arrondissements de Longueuil (niveau 10)
cat > qlgl.txt <<'Q'
[out:json][timeout:120];
rel["boundary"="administrative"]["admin_level"="10"]["name"~"^(Le Vieux-Longueuil|Greenfield Park|Saint-Hubert)$"](45.4,-73.6,45.6,-73.3);
out geom;
Q
for attempt in 1 2 3 4 5 6; do
  curl -sS -m 150 -A "$UA" -X POST --data-urlencode "data@qlgl.txt" "https://overpass-api.de/api/interpreter" -o lgl_arr.json 2>/dev/null
  if node -e "const d=require('./lgl_arr.json');process.exit(d.elements&&d.elements.length===3?0:1)" 2>/dev/null; then echo "OK longueuil arr: 3"; break; else echo "retry lgl $attempt"; sleep $((attempt*10)); fi
done
echo DONE
