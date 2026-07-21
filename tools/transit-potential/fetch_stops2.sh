#!/bin/bash
# Arrêts par unité (relid nom) depuis units.txt -> stops2/s<relid>.json
# 4 comptes : bus, métro, REM/train léger, gares (train lourd/exo).
cd "$(dirname "$0")"
UA="observatoire-mobilite-durable/1.0 (contact: nicolas.marcotte1@gmail.com)"
mkdir -p stops2
while read -r relid name; do
  out="stops2/s$relid.json"
  [ -s "$out" ] && node -e "const d=require('./$out');process.exit(d.elements&&d.elements.length===4?0:1)" 2>/dev/null && continue
  area=$((3600000000 + relid))
  for attempt in 1 2 3 4 5 6 7; do
    cat > q2.txt <<EOF2
[out:json][timeout:60];
area($area)->.a;
( node["highway"="bus_stop"](area.a); )->.bus;
( node["railway"="station"]["station"="subway"](area.a); )->.metro;
( node["railway"="station"]["station"="light_rail"](area.a); )->.rem;
(( node["railway"="station"](area.a); - node["station"="subway"](area.a); ); - node["station"="light_rail"](area.a); )->.train;
.bus out count;
.metro out count;
.rem out count;
.train out count;
EOF2
    curl -sS -m 90 -A "$UA" -X POST --data-urlencode "data@q2.txt" "https://overpass-api.de/api/interpreter" -o "$out" 2>/dev/null
    if node -e "const d=require('./$out');process.exit(d.elements&&d.elements.length===4?0:1)" 2>/dev/null; then
      echo "OK  $relid $name"; break
    else
      echo "retry $attempt: $relid $name"; sleep $((attempt*8))
    fi
  done
  sleep 2
done < units.txt
echo DONE
