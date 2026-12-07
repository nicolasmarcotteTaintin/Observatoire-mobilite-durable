#!/usr/bin/env python3
"""Télécharge les comptages Éco-Compteur de la Ville de Montréal (pas de 15 min)
via l'API CKAN publique et les agrège par jour et par compteur.

Sortie : <dossier>/ecocompteurs_journalier_<annee>.csv
         colonnes date,id_compteur,nb_passages,nb_intervalles

Usage : python3 fetch_ecocompteurs.py <dossier_sortie> [annee ...]
"""
import csv
import io
import json
import subprocess
import sys
import time
import urllib.parse
from collections import defaultdict

API = "https://donnees.montreal.ca/api/3/action/datastore_search"
# Jeu de données « Compteurs cyclistes permanents » (donnees.montreal.ca/dataset/cyclistes)
RESOURCES = {
    2019: "6c5e4fad-4bb7-4355-af6f-c8442b5c1ad3",
    2020: "08fa3b22-ffd3-4dcd-8c46-143750ceff2a",
    2021: "66175c7c-0164-4477-91c4-aa1593273ee1",
    2022: "678161ad-b9ce-4b9d-8fa6-115cf1257dbb",
    2023: "7215a1e9-a532-44ac-903f-f505ffc2b48b",
    2024: "d27ba191-1c4d-4600-97d0-cce568732a91",
    2025: "4d4f1e35-ee03-477d-b5f9-1aa20fcac220",
    2026: "8ebe0b09-be67-4deb-84b5-45b73c7a0acf",
}
PAGE = 100000


def get(url):
    for attempt in range(5):
        try:
            # curl : le portail refuse le client HTTP par défaut de Python
            raw = subprocess.run(["curl", "-sS", "--fail", "-m", "180", url],
                                 check=True, capture_output=True).stdout
            return json.loads(raw)["result"]
        except Exception as exc:  # réseau instable : on réessaie
            if attempt == 4:
                raise
            print(f"  nouvel essai ({exc})", file=sys.stderr)
            time.sleep(2 ** (attempt + 1))


def fetch_year(year, outdir):
    rid = RESOURCES[year]
    agg = defaultdict(lambda: [0.0, 0])
    offset, total = 0, None
    while total is None or offset < total:
        q = urllib.parse.urlencode({
            "resource_id": rid, "limit": PAGE, "offset": offset,
            "fields": "date,id_compteur,nb_passages", "records_format": "csv",
            "sort": "_id",
        })
        res = get(f"{API}?{q}")
        total = res.get("total", total)
        rows = list(csv.reader(io.StringIO(res["records"])))
        if not rows:
            break
        for d, cid, n in rows:
            a = agg[(d[:10], cid)]
            if n not in ("", None):
                a[0] += float(n)
                a[1] += 1
        offset += len(rows)
        print(f"{year}: {offset}/{total}", file=sys.stderr)
    path = f"{outdir}/ecocompteurs_journalier_{year}.csv"
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "id_compteur", "nb_passages", "nb_intervalles"])
        for (d, cid), (n, k) in sorted(agg.items()):
            w.writerow([d, cid, int(n), k])
    return path


if __name__ == "__main__":
    out = sys.argv[1]
    years = [int(y) for y in sys.argv[2:]] or sorted(RESOURCES)
    for y in years:
        print(fetch_year(y, out))
