#!/bin/bash
cd "$(dirname "$0")"
NAMES=("Ville-Marie" "Le Plateau-Mont-Royal" "Lachine" "Rivière-des-Prairies–Pointe-aux-Trembles" "Anjou" "Mercier–Hochelaga-Maisonneuve" "Montréal-Nord" "Ahuntsic-Cartierville" "Villeray–Saint-Michel–Parc-Extension" "Saint-Léonard" "Rosemont–La Petite-Patrie" "Outremont" "LaSalle" "Verdun" "Le Sud-Ouest" "Saint-Laurent" "Côte-des-Neiges–Notre-Dame-de-Grâce" "Pierrefonds-Roxboro" "L'Île-Bizard–Sainte-Geneviève")
UA="observatoire-mobilite-durable/1.0 (contact: nicolas.marcotte1@gmail.com)"
for i in "${!NAMES[@]}"; do
  n="${NAMES[$i]}"
  out="boroughs/b$i.json"
  [ -s "$out" ] && node -e "require('./$out')" 2>/dev/null && continue
  for attempt in 1 2 3 4 5 6; do
    printf '[out:json][timeout:60];\nrel["boundary"="administrative"]["admin_level"="10"]["name"="%s"](45.40,-73.99,45.72,-73.47);\nout geom;\n' "$n" > q.txt
    curl -sS -m 90 -A "$UA" -X POST --data-urlencode "data@q.txt" "https://overpass-api.de/api/interpreter" -o "$out" 2>/dev/null
    if node -e "const d=require('./$out');process.exit(d.elements&&d.elements.length?0:1)" 2>/dev/null; then
      echo "OK  $i $n"
      break
    else
      echo "retry $attempt: $i $n"
      sleep $((attempt*10))
    fi
  done
  sleep 3
done
echo DONE
