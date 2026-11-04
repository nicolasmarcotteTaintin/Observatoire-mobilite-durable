#!/usr/bin/env python3
"""Télécharge les entités de stationnement OpenStreetMap pour une emprise donnée.

Sortie : un JSON Overpass brut par catégorie dans le dossier passé en argument.
"""
import json, sys, time, urllib.parse, urllib.request, os

ENDPOINT = "https://overpass-api.de/api/interpreter"
UA = "ObservatoireMobiliteDurable/1.0 (etude densite stationnement)"

# Emprise : agglomération de Montréal + Laval + agglomération de Longueuil,
# avec marge pour couvrir ces trois territoires en entier.
BBOX = (45.38, -74.05, 45.75, -73.25)

QUERIES = {
    # Aires de stationnement (surface, étagée, souterraine) — polygones
    "lots": """
[out:json][timeout:600];
(
  way["amenity"="parking"]({bbox});
  relation["amenity"="parking"]({bbox});
);
out geom;
""",
    # Cases individuelles marquées — servent à calibrer les m²/place
    "spaces": """
[out:json][timeout:600];
(
  way["amenity"="parking_space"]({bbox});
);
out geom;
""",
    # Stationnement sur rue déclaré sur les tronçons (schéma parking:*)
    # Limites administratives : municipalités (8) et arrondissements (10)
    "admin": """
[out:json][timeout:600];
(
  relation["boundary"="administrative"]["admin_level"~"^(6|8|10)$"]({bbox});
);
out geom;
""",
    # Plans d'eau : pour retrancher l'eau de la superficie des territoires
    "water": """
[out:json][timeout:600];
(
  way["natural"="water"]({bbox});
  relation["natural"="water"]({bbox});
  way["waterway"="riverbank"]({bbox});
);
out geom;
""",
    "street": """
[out:json][timeout:600];
(
  way["highway"]["parking:both"]({bbox});
  way["highway"]["parking:left"]({bbox});
  way["highway"]["parking:right"]({bbox});
  way["highway"]["parking:lane:both"]({bbox});
  way["highway"]["parking:lane:left"]({bbox});
  way["highway"]["parking:lane:right"]({bbox});
);
out geom;
""",
}


def run(query, out_path):
    body = urllib.parse.urlencode({"data": query}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, headers={"User-Agent": UA})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                data = r.read()
            with open(out_path, "wb") as f:
                f.write(data)
            n = len(json.loads(data)["elements"])
            print(f"  -> {out_path} : {n} éléments, {len(data)/1e6:.1f} Mo")
            return
        except Exception as e:  # noqa: BLE001
            print(f"  tentative {attempt+1} échouée : {e}", file=sys.stderr)
            time.sleep(20 * (attempt + 1))
    raise SystemExit("Overpass indisponible")


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(outdir, exist_ok=True)
    bbox = ",".join(str(x) for x in BBOX)
    for name, q in QUERIES.items():
        print(f"[{name}]")
        run(q.format(bbox=bbox), os.path.join(outdir, f"osm_{name}.json"))
