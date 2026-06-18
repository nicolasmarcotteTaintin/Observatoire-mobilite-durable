# Analyse exploratoire - qualite de l'air et vulnerabilites a Montreal

Date de production: 2026-06-18.

## Message principal

Les donnees RSQA recentes montrent que les episodes de mauvaise qualite de l'air ne sont pas uniformes. Les stations qui ressortent le plus souvent dans les fichiers 2023-2025 sont situees dans ou pres de secteurs ou la vulnerabilite sociale peut etre importante: Montreal-Nord / Charleroi, Hochelaga-Maisonneuve, Riviere-des-Prairies, le Sud-Ouest et l'est de l'ile. Cela ne prouve pas a lui seul une causalite socio-raciale, mais c'est un signal de justice environnementale suffisant pour prioriser ces secteurs dans une analyse spatiale fine.

## Episodes de mauvaise qualite de l'air

| year | mqa_dates | smog_dates |
| --- | --- | --- |
| 2023 | 34 | 11 |
| 2024 | 22 | 5 |
| 2025 | 27 | 14 |

### Stations avec le plus de jours-stations MQA, 2023-2025

| station_id | station_name | arrondissement_ville | mqa_station_days | years |
| --- | --- | --- | --- | --- |
| 28 | Echangeur Decarie | Mont-Royal | 47 | 2023,2024,2025 |
| 17 | Montreal-Nord / Charleroi | Montréal-Nord | 41 | 2023,2024,2025 |
| 6 | Anjou | Anjou | 41 | 2023,2024,2025 |
| 103 | York-Roberval / Sud-Ouest | Sud-Ouest | 39 | 2023,2024,2025 |
| 3 | Saint-Jean-Baptiste | Rivière-des-Prairies | 39 | 2023,2024,2025 |
| 50 | Hochelaga-Maisonneuve | Hochelaga-Maisonneuve | 39 | 2023,2024,2025 |
| 55 | Riviere-des-Prairies | Rivière-des-Prairies | 38 | 2023,2024,2025 |
| 31 | Ontario Est / Ville-Marie | Ville-Marie | 37 | 2023,2024,2025 |
| 80 | Saint-Joseph / Rosemont | Rosemont-La Petite-Patrie | 33 | 2023,2024,2025 |
| 66 | Aeroport de Montreal / Dorval | Dorval | 30 | 2023,2024,2025 |
| 99 | Sainte-Anne-de-Bellevue | Sainte-Anne-de-Bellevue | 29 | 2023,2024,2025 |

## IQA du 18 juin 2026

Le fichier temps reel telecharge le 18 juin 2026 indique surtout des valeurs bonnes a acceptables; aucune station dans l'extrait le plus recent n'est classee mauvaise selon le seuil RSQA de 51+.

| station_id | station_name | pollutant | valeur | classe_iqa | heure |
| --- | --- | --- | --- | --- | --- |
| 6 | Anjou | O3 | 25 | Bon | 9 |
| 80 | Saint-Joseph / Rosemont | O3 | 24 | Bon | 9 |
| 99 | Sainte-Anne-de-Bellevue | O3 | 24 | Bon | 9 |
| 31 | Ontario Est / Ville-Marie | O3 | 23 | Bon | 9 |
| 55 | Riviere-des-Prairies | O3 | 21 | Bon | 9 |
| 17 | Montreal-Nord / Charleroi | O3 | 21 | Bon | 9 |
| 103 | York-Roberval / Sud-Ouest | PM2.5 | 7 | Bon | 9 |
| 3 | Saint-Jean-Baptiste | PM2.5 | 6 | Bon | 9 |

## Station nomade Montreal-Est, 2023-2024

La station nomade est importante parce qu'elle documente un secteur industriel de l'est de l'ile avec des enjeux de cumul d'expositions. Les statistiques ci-dessous sont horaires, apres exclusion des valeurs non numeriques.

| pollutant | count | mean | median | max | p95 | pm25_hours_over_15_pct |
| --- | --- | --- | --- | --- | --- | --- |
| O3 | 10285 | 26.0 | 26.6 | 76.8 | 42.9 |  |
| NO | 9085 | 2.0 | 0.6 | 181.7 | 7.3 |  |
| NO2 | 9086 | 7.1 | 5.5 | 46.2 | 19 |  |
| SO2 | 9439 | 0.9 | 0.3 | 35 | 3.7 |  |
| CO | 9880 | 217.5 | 196 | 1689 | 372 |  |
| PM2.5 | 10574 | 7.9 | 5.7 | 256.3 | 20.2 | 10.998675997730281 |
| BC1_370nm | 10845 | 0.7 | 0.5 | 22.1 | 1.8 |  |
| BC6_880nm | 10845 | 0.4 | 0.3 | 6.0 | 1.2 |  |
| PUF | 10599 | 8294.7 | 7123 | 167321 | 18744.3 |  |

### Metaux les plus presents, station nomade

| fraction | métaux | n | mean_ng_m3 | max_ng_m3 | detections |
| --- | --- | --- | --- | --- | --- |
| PM10 | Calcium | 60 | 1358.5 | 5140.3 | 48 |
| PM10 | Fer | 60 | 267.2 | 987.2 | 51 |
| PM10 | Sodium | 60 | 261.6 | 2475.7 | 33 |
| PM10 | Aluminium | 60 | 233.8 | 987.2 | 50 |
| PM10 | Magnesium | 60 | 163.7 | 571.1 | 47 |
| PM10 | Cuivre | 60 | 71.0 | 307.9 | 52 |
| PM10 | Potassium | 60 | 43.3 | 450.4 | 7 |
| PM10 | Baryum | 60 | 10.9 | 161.5 | 9 |
| PM10 | Plomb | 60 | 8.5 | 77.9 | 48 |
| PM10 | Manganese | 60 | 8.2 | 28.4 | 51 |
| PM10 | Zinc | 66 | 5.4 | 60.5 | 7 |
| PM10 | Chrome | 60 | 1.6 | 5.9 | 45 |
| PM10 | Nickel | 60 | 1.5 | 7.6 | 39 |
| PM10 | Arsenic | 60 | 1 | 23.9 | 18 |
| PM10 | Argent | 60 | 0.7 | 20.9 | 16 |

## Lecture justice environnementale

Priorites hautes:

- Montreal-Nord / Charleroi: ressort fortement dans les episodes MQA et concentre des vulnerabilites sociales connues, dont pauvreté, racisation, jeunes et maladies chroniques.
- Hochelaga-Maisonneuve / Mercier-Est / Maisonneuve: cumul plausible port-industrie-camionnage-axes routiers, avec defavorisation materielle.
- Saint-Michel / Parc-Extension / Cote-des-Neiges: secteurs fortement immigrants/racises et a revenus plus faibles, mais moins directement couverts par les stations MQA de ce fichier; ils devraient etre ajoutes par une couche d'exposition modelisee ou par proximite routiere.
- Riviere-des-Prairies / est de l'ile: plusieurs stations ouvertes captent des episodes, dans un territoire ou se croisent poches de defavorisation, infrastructures routieres et activites industrielles.
- Montreal-Est: la station nomade mesure directement PM2.5, NO2, PUF, carbone noir et metaux; elle devrait etre croisee avec donnees de sante publique, logement et ecoles/garderies.

## Limites

- Les stations RSQA sont des points de mesure; elles ne donnent pas une exposition individuelle ni une moyenne par quartier.
- Les fichiers MQA 2023-2025 listent des dates/postes, pas toutes les concentrations horaires historiques.
- La lecture sociale ci-dessus est une priorisation. Pour quantifier l'inequite, il faut joindre les stations et/ou surfaces d'exposition a des secteurs de recensement 2021: faible revenu, minorites visibles/personnes racisees, age 0-14, age 65+, logement locatif, proximite routiere et ilots de chaleur.

## Prochaine etape recommandee

Construire une grille ou des secteurs de recensement autour des stations, joindre les variables Statistique Canada 2021 et calculer un indice de cumul: exposition air + vulnerabilite sociale + sensibilite sanitaire. Ce serait le niveau necessaire pour parler rigoureusement d'inegalites environnementales intra-urbaines.
