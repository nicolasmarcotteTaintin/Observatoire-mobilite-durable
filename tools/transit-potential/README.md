# Pipeline — potentiel non réalisé de transport en commun (Montréal)

Régénère `data/transit-potential.js` :

1. `./fetch_boroughs.sh` — limites des 19 arrondissements (OSM/Overpass, admin_level 10).
2. `node process_boroughs.js` — assemblage des anneaux, simplification (~45 m), superficies.
3. `./fetch_stops.sh` — arrêts de bus, stations de métro et gares par arrondissement (OSM).
4. `node gen_transit_data.js` — projection en viewBox + indicateurs, écrit `transit-potential.js`
   (copier ensuite dans `data/`).

Population : Recensement 2021. Revenu médian des ménages (2020) et véhicules de promenade
par 1 000 habitants (SAAQ ~2021) : ordres de grandeur publiés, embarqués dans
`gen_transit_data.js` (à valider/raffiner au besoin).
