# Enquête PM2.5 et trafic à Montréal

Date: 2026-06-18

## Résumé

Les PM2.5 mesurés par le RSQA en 2023-2025 montrent des épisodes importants, mais leur relation station-par-station avec les comptages routiers de proximité doit être lue avec prudence. Le total brut de trafic peut gonfler fortement quand une station a beaucoup d'intersections comptées autour d'elle. Pour éviter cette distorsion, le classement prioritaire utilise maintenant une intensité normalisée: véhicules observés par point de comptage/jour.

Le signal le plus utile pour une lecture “particules fines + trafic” est donc:

- PM2.5: charge sanitaire et épisodes.
- NO2 / NO / carbone noir / PUF: signature de combustion et proximité au trafic.
- Comptages: pression routière observée autour des stations, normalisée quand on compare les secteurs.

## Corrélations exploratoires par station

- Corrélation PM2.5 heures > 15 µg/m3 vs trafic brut cumulé à 1 km: **0.56**
- Corrélation PM2.5 heures > 15 µg/m3 vs trafic normalisé par point-jour: **0.33**
- Corrélation PM2.5 heures > 15 µg/m3 vs véhicules lourds normalisés: **0.00**
- Corrélation NO2 moyen vs trafic normalisé: **0.28**

Ces valeurs sont indicatives: les comptages ne couvrent pas toutes les rues, ni toutes les heures de l'année; ils sont des observations de périodes de pointe ou de journées types.

## Pourquoi Montréal-Nord paraissait 10 fois plus élevé

Le chiffre brut de Montréal-Nord / Charleroi additionne **1,052,594 véhicules observés** autour de la station, mais ce total vient de **22 intersections** et **39 point-jours** de comptage. La station est très proche du faisceau Pie-IX / Henri-Bourassa / accès au pont Pie-IX, où plusieurs intersections comptées sont très chargées.

Ce n'est donc pas un débit annuel comparable directement à Décarie ou aux autres secteurs. Une fois normalisé, Montréal-Nord est à **26,990 véhicules par point-jour**, contre **11,130** pour Décarie. L'écart reste important, mais il ressemble davantage à un signal de corridor très chargé qu'à un vrai facteur 10 généralisable.

## Stations où les PM2.5 ressortent le plus

| station_id | station_label | arrondissement_ville | pm25_mean | pm25_p95 | pm25_hours_gt_15_pct | daily_pm25_gt_15_days | no2_mean |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 28 | Décarie | Mont-Royal | 8.3 | 20.8 | 11.4 | 69 | 11.2 |
| 17 | Montréal-Nord / Charleroi | Montréal-Nord | 7.9 | 21.1 | 11.1 | 65 | 7.4 |
| 6 | Anjou | Anjou | 8.2 | 20.5 | 10.6 | 67 | 8.5 |
| 103 | York-Roberval / Sud-Ouest | Sud-Ouest | 7.8 | 19.2 | 9.2 | 58 | 8.0 |
| 31 | Ontario Est / Ville-Marie | Ville-Marie | 7.5 | 18.9 | 8.9 | 57 | 9.1 |

## Top 5 des intensités routières normalisées

| station_id | station_label | arrondissement_ville | traffic_vehicle_per_intersection_day_1km | traffic_heavy_per_intersection_day_1km | traffic_vehicle_1km | near_intersections_1km | traffic_counted_intersection_days_1km |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 50 | Hochelaga-Maisonneuve | Hochelaga-Maisonneuve | 43,500 | 4,644 | 43,500 | 1 | 1 |
| 17 | Montréal-Nord / Charleroi | Montréal-Nord | 26,990 | 885.3 | 1,052,594 | 22 | 39 |
| 6 | Anjou | Anjou | 13,531 | 182.6 | 94,716 | 5 | 7 |
| 28 | Décarie | Mont-Royal | 11,130 | 375.5 | 111,303 | 10 | 10 |
| 80 | Saint-Joseph / Rosemont | Rosemont-La Petite-Patrie | 8,966 | 259.5 | 116,562 | 13 | 13 |

## Top 5 prioritaire “PM2.5 + trafic + vulnérabilité”

| station_id | station_label | arrondissement_ville | pm25_hours_gt_15_pct | traffic_vehicle_per_intersection_day_1km | traffic_heavy_per_intersection_day_1km | vulnerability_score | traffic_pm25_priority_score |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 17 | Montréal-Nord / Charleroi | Montréal-Nord | 11.1 | 26,990 | 885.3 | 90 | 0.9 |
| 28 | Décarie | Mont-Royal | 11.4 | 11,130 | 375.5 | 64 | 0.8 |
| 6 | Anjou | Anjou | 10.6 | 13,531 | 182.6 | 68 | 0.8 |
| 50 | Hochelaga-Maisonneuve | Hochelaga-Maisonneuve | 8.6 | 43,500 | 4,644 | 84 | 0.7 |
| 103 | York-Roberval / Sud-Ouest | Sud-Ouest | 9.2 | 7,304 | 247.7 | 77 | 0.6 |

## Interprétation par secteur

1. **Montréal-Nord / Charleroi**: PM2.5 élevés, vulnérabilité sociale forte et faisceau routier Pie-IX / Henri-Bourassa. Le chiffre brut est gonflé par la densité de comptages, mais le signal normalisé reste élevé.
2. **Décarie / Mont-Royal / CDN-NDG**: PM2.5 les plus élevés et proximité d'un corridor autoroutier majeur. Le comptage municipal sous-estime probablement le trafic autoroutier réel.
3. **Anjou**: PM2.5 élevés et pression routière normalisée notable autour des Galeries d'Anjou / Jean-Talon.
4. **Hochelaga-Maisonneuve / Mercier-Est**: intensité routière et véhicules lourds très marqués dans les comptages disponibles; industrie, port et camionnage doivent être lus ensemble.
5. **Sud-Ouest / York-Roberval**: PM2.5 et vulnérabilité sociale ressortent; bon candidat pour une analyse par buffer autour des axes routiers et ferroviaires.

## Ce que les données permettent de dire

- Les PM2.5 sont un bon indicateur sanitaire, mais pas un traceur pur du trafic.
- Les totaux de trafic bruts sont des comptages cumulés; pour comparer les secteurs, l'indicateur normalisé est plus honnête.
- Pour attribuer au trafic, il faut regarder NO2, NO, carbone noir et PUF en plus des PM2.5.
- Les quartiers vulnérables doivent être priorisés quand ils combinent: PM2.5 élevés, axes routiers/camionnage, densité résidentielle, pauvreté/racisation, écoles/garderies/personnes âgées.

## Limites

- Les comptages de trafic sont faits à des intersections avec feux, sur certaines périodes; ils ne sont pas un débit annuel moyen complet.
- Les stations RSQA sont peu nombreuses; elles ne captent pas toute la variabilité intra-quartier.
- Les PM2.5 peuvent être dominés par des épisodes régionaux, notamment feux de forêt et météo de stagnation.

## Sources

- Ville de Montréal, RSQA - Multi-polluants en continu.
- Ville de Montréal, Comptages des véhicules, cyclistes et piétons.
- OMS, lignes directrices qualité de l'air 2021: PM2.5 et effets sanitaires.
