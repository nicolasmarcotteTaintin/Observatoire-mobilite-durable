# Pipeline — potentiel non réalisé de transport en commun (CMM)

Régénère `data/transit-potential.js` (102 unités : 80 municipalités CMM +
19 arrondissements de Montréal + 3 arrondissements de Longueuil).

1. `./fetch_boroughs.sh` — arrondissements de Montréal (OSM/Overpass, niveau 10).
2. `./fetch_cmm.sh` — municipalités CMM (niveau 8) + arrondissements de Longueuil.
3. `node process_cmm.js` — filtre CMM (via MUN.csv du MAMH), assemblage des anneaux,
   simplification (~60 m), superficies; écrit `cmm_units.json` + `units.txt`.
4. `./fetch_stops2.sh` — arrêts de bus, stations de métro, stations du REM
   (`station=light_rail`) et gares par unité (OSM).
5. `node assign_ct.js` — affecte les secteurs de recensement de Montréal et de
   Longueuil aux arrondissements (points représentatifs des AD du GAF 2021,
   vote majoritaire par point-dans-polygone) ; écrit `ct_assign.json`.
6. `node parse_tracts.js` — extrait les ~1 000 secteurs de recensement de la
   RMR de Montréal du fichier des limites cartographiques 2021 (`lct_000b21a_e`,
   SHP/DBF, Lambert StatCan reprojeté en lon/lat, simplifié ~35 m).
7. `node process_metro.js` — condense les lignes du métro (relations OSM
   route=subway, couleurs officielles) et déduplique les stations; écrit
   `metro.json`.
8. `node gen_transit_data5.js` — carte mono-variable « navette en auto »,
   emprise Laval / île de Montréal / Longueuil : secteurs de recensement
   (taux C10) + limites municipales en repérage; écrit `transit-potential.js`
   (copier dans `data/`). (`gen_transit_data4.js` : variante RMR+CMM complète;
   `gen_transit_data3.js` : variante indice à 3 paramètres par unité.)

Entrées téléchargées par les scripts ou à déposer dans le dossier de travail :
- `MUN.csv` — répertoire des municipalités (MAMH, Données Québec) : population,
  codes géographiques, appartenance CMM.
- `census_income_csd.txt` — lignes « Median total income of household in 2020 »
  du profil du recensement 2021 (CSV des subdivisions du Québec).
- `csd_commute.txt` / `ct_commute.txt` — lignes 2603 (total) et 2604 (« Car,
  truck or van ») des profils 2021 des subdivisions et des secteurs de
  recensement (navette en auto).
- `2021_92-151_X.csv` — fichier d'attributs géographiques 2021 (points
  représentatifs des aires de diffusion), pour `assign_ct.js`.

Arrondissements : le revenu médian reste tiré des profils publiés (drapeau
`approx`) — pas de donnée ouverte à cette échelle. La navette en auto, elle,
est réelle partout (agrégation des secteurs de recensement).

## Variante Québec

`gen_transit_data_qc.js` produit `transit-potential-quebec.js` (176 secteurs de
recensement de la RMR de Québec, emprise Québec/Lévis/enclaves; repérage par
arrondissements OSM niveau 9). Mêmes entrées que la carte de Montréal
(limites `lct_000b21a_e`, profil des secteurs, GAF), filtrées sur la RMR 421.
