#!/bin/bash
# Compte les arrêts de bus, stations de métro et gares par arrondissement (OSM).
# area id Overpass = 3600000000 + id de relation.
cd "$(dirname "$0")"
UA="observatoire-mobilite-durable/1.0 (contact: nicolas.marcotte1@gmail.com)"
mkdir -p stops
node -e "
const out=[];const fs=require('fs');
for(const f of fs.readdirSync('boroughs').filter(x=>/^b\d+\.json$/.test(x))){
  const d=JSON.parse(fs.readFileSync('boroughs/'+f));
  const rel=d.elements[0];
  if(rel) out.push(rel.id+' '+rel.tags.name);
}
fs.writeFileSync('relids.txt', out.join('\n'));
console.log(out.length+' relations');
"
while read -r relid name; do
  out="stops/s$relid.json"
  [ -s "$out" ] && node -e "require('./$out')" 2>/dev/null && continue
  area=$((3600000000 + relid))
  for attempt in 1 2 3 4 5 6; do
    cat > qs.txt <<EOF
[out:json][timeout:60];
area($area)->.a;
( node["highway"="bus_stop"](area.a); )->.bus;
( node["railway"="station"]["station"="subway"](area.a);
  node["station"="subway"](area.a); )->.metro;
( node["railway"="station"]["train"="yes"](area.a);
  node["railway"="station"]["network"~"exo|EXO|Exo"](area.a); )->.train;
.bus out count;
.metro out count;
.train out count;
EOF
    curl -sS -m 90 -A "$UA" -X POST --data-urlencode "data@qs.txt" "https://overpass-api.de/api/interpreter" -o "$out" 2>/dev/null
    if node -e "const d=require('./$out');process.exit(d.elements&&d.elements.length===3?0:1)" 2>/dev/null; then
      echo "OK  $relid $name"
      break
    else
      echo "retry $attempt: $relid $name"
      sleep $((attempt*10))
    fi
  done
  sleep 3
done < relids.txt
echo DONE
