# Records de vélo et douceur de novembre 2026

Question : la douceur de l'automne 2026 a-t-elle fait tomber des records
d'usage du vélo à Montréal ? Analyse publiée dans
`contributions/records-velo-novembre-2026.md`. Données au 6 décembre 2026.

## Verdict

| Mesure (19 compteurs, panel constant 2021-2026) | 2026 | Précédent sommet | Record ? |
|---|---|---|---|
| Température moyenne de novembre (Montréal-Trudeau, depuis 1941) | 7,0 °C | 5,8 °C (1948) | Oui |
| Passages, novembre entier | 521 190 | 534 970 (2024) | Non (−3 %) |
| Passages, 1er au 15 novembre | 285 231 | 312 686 (2024) | Non (3e rang) |
| Passages, 16 au 30 novembre | 235 959 | 222 284 (2024) | Oui (+6 %) |
| Passages, 1er au 6 décembre | 69 468 | 49 408 (2024) | Oui (+41 %) |
| Passages, 1er novembre au 6 décembre | 590 658 | 584 378 (2024) | Oui (+1 %) |
| Journées de 20 000 passages et plus après le 15 novembre | 6 | 3 (2024) | Oui |
| Dernière journée à 15 000 passages et plus | 3 décembre | 27 novembre (2024) | Oui |
| Journée la plus achalandée d'un mois de novembre | 32 825 (4 nov.) | 35 993 (4 nov. 2025, grève STM) | Non (2e rang) |
| Compteurs à leur meilleur novembre | 11 sur 19 | | |

Le mois de novembre entier est à égalité pratique avec 2024 : −3 % sur le
panel de 19 compteurs, +2 % sur le panel de 11 compteurs suivis depuis 2019
(282 070 contre 277 108), compteur médian à +5 %. Les records nets sont en fin
de saison (deuxième moitié de novembre, début décembre).

BIXI : les trajets de novembre 2026 ne sont pas encore publiés (fichier ouvert
arrêté au 31 octobre). Janvier-octobre 2026 : 13 290 299 trajets, contre
13 413 139 en 2025 (−0,9 %).

![Passages par année](../../data/processed/records_velo/novembre_decembre_par_annee.png)

## Fichiers produits (`data/processed/records_velo/`)

- `resume.json` — tous les chiffres cités, composition du panel, compteurs exclus.
- `fenetres_par_annee.csv` — passages, rang, température moyenne et neige par période et par année.
- `novembre_par_compteur.csv` — novembre par compteur, 2021-2026, avec indicateur de record.
- `panel_journalier_15oct_31dec.csv` — total journalier du panel et météo, du 15 octobre au 31 décembre.
- `panel_mensuel.csv` — total mensuel du panel (contexte : l'automne 2026 partait de 10 à 21 % sous 2024-2025).
- `novembre_decembre_par_annee.png` — figure.

## Reproduire

```bash
RAW=/chemin/vers/dossier_brut   # hors dépôt
python3 scripts/records_velo/fetch_ecocompteurs.py $RAW          # 2019-2026, ~10 min
curl -sS -o $RAW/meteo.csv "https://api.weather.gc.ca/collections/climate-daily/items?f=csv&limit=10000&CLIMATE_IDENTIFIER=7025251&datetime=2013-01-01%2000:00:00/2026-12-31%2000:00:00&properties=LOCAL_DATE,MEAN_TEMPERATURE,MAX_TEMPERATURE,MIN_TEMPERATURE,TOTAL_PRECIPITATION,TOTAL_SNOW,SNOW_ON_GROUND&sortby=LOCAL_DATE"
curl -sS -o $RAW/meteo_old.csv "https://api.weather.gc.ca/collections/climate-daily/items?f=csv&limit=10000&CLIMATE_IDENTIFIER=7025250&LOCAL_MONTH=11&properties=LOCAL_DATE,MEAN_TEMPERATURE,MAX_TEMPERATURE,TOTAL_SNOW&sortby=LOCAL_DATE"
curl -sS -o $RAW/loc.json "https://donnees.montreal.ca/api/3/action/datastore_search?resource_id=866218c3-dac9-4d8f-bad9-eb04f257206d&limit=500"
python3 scripts/records_velo/analyse_records.py $RAW             # pandas ; matplotlib pour la figure
```

## Méthode et limites

- **Panel constant.** Les compteurs changent d'une année à l'autre (42 à 59
  actifs selon l'année). Seuls sont retenus ceux qui ont au moins 28 jours non
  nuls chaque mois de novembre de 2021 à 2026. Le panel est défini sur
  novembre : les comparaisons d'autres mois (`panel_mensuel.csv`) sont
  indicatives.
- **Compteurs écartés.** Métro Laurier (141 502 passages en novembre 2024,
  trois fois les autres années) et REV St-Denis/Castelnau direction nord
  (ratio nord/sud passé de 0,9 à 0,6 en 2026).
- **Météo.** Deux jours sans température en novembre 2026 (14 et 26). Même
  avec −5 °C ces deux jours, la moyenne resterait au-dessus du record de 1948.
- **Non corrigé.** Pluie, jour de semaine, travaux et détours. Le 4 novembre
  2025 tombe pendant la grève des employés d'entretien de la STM (métro aux
  heures de pointe seulement, du 1er au 11 novembre 2025).
- **Portée.** 19 points de comptage à Montréal, pas l'ensemble du réseau ni
  les autres villes. Aucune série ne remonte avant 2019.
- **Accès.** Le portail de Montréal refuse le client HTTP par défaut de Python ;
  `fetch_ecocompteurs.py` passe par `curl` et l'API CKAN publique.

## Du 16 novembre au 6 décembre

`figure_fin_saison.py` trace les passages journaliers et cumulés du panel sur
cette fenêtre (`fin_saison_16nov_6dec.png`, données dans
`panel_16nov_6dec_par_annee.csv`). Total 2026 : 305 427 passages, contre
271 692 en 2024 (+12 %) et 154 525 en 2025.

![Du 16 novembre au 6 décembre](../../data/processed/records_velo/fin_saison_16nov_6dec.png)

`figure_barres_fin_saison.py` produit la version en barres de la même fenêtre,
avec la température moyenne (`barres_16nov_6dec_par_annee.png`,
`total_16nov_6dec_par_annee.csv`).

![Barres, 16 novembre au 6 décembre](../../data/processed/records_velo/barres_16nov_6dec_par_annee.png)
