# Pipeline — potentiel non réalisé de transport en commun (CMM)

Régénère `data/transit-potential.js` (102 unités : 80 municipalités CMM +
19 arrondissements de Montréal + 3 arrondissements de Longueuil).

1. `./fetch_boroughs.sh` — arrondissements de Montréal (OSM/Overpass, niveau 10).
2. `./fetch_cmm.sh` — municipalités CMM (niveau 8) + arrondissements de Longueuil.
3. `node process_cmm.js` — filtre CMM (via MUN.csv du MAMH), assemblage des anneaux,
   simplification (~60 m), superficies; écrit `cmm_units.json` + `units.txt`.
4. `./fetch_stops2.sh` — arrêts de bus, stations de métro, stations du REM
   (`station=light_rail`) et gares par unité (OSM).
5. `node gen_transit_data2.js` — fusion des indicateurs + projection viewBox,
   écrit `transit-potential.js` (copier dans `data/`).

Entrées téléchargées par les scripts ou à déposer dans le dossier de travail :
- `MUN.csv` — répertoire des municipalités (MAMH, Données Québec) : population,
  codes géographiques, appartenance CMM.
- `saaq_by_cg.txt` — comptage des véhicules AU (autos + camions légers) par code
  géographique, extrait en flux du CSV SAAQ « Véhicules en circulation 2022 ».
- `census_income_csd.txt` — lignes « Median total income of household in 2020 »
  du profil du recensement 2021 (fichier CSV des subdivisions du Québec).

Arrondissements de Montréal : revenu médian et motorisation issus des profils
publiés (approximations, drapeau `approx`) — pas de données ouvertes à cette échelle.
