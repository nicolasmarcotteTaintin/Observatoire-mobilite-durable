# Projet — Carte Vision zéro pour l'ensemble du Québec

**Statut :** en attente de données — demande d'accès à l'information transmise au MTMD
**Publication :** documentation interne seulement. **Ne pas publier sur le site** tant que
les données ne sont pas obtenues (le dossier `docs/` n'est référencé par aucune page du site).

## Objectif

Produire une carte interactive des collisions routières (avec gravité et modes impliqués :
piétons, cyclistes, etc.) **similaire à la carte Vision zéro de la Ville de Montréal**, mais
couvrant **l'ensemble du Québec** — donc en particulier le territoire hors de l'agglomération
de Montréal, pour lequel aucune donnée de collisions localisable n'est ouverte à l'échelle
provinciale.

## Ce qui existe déjà (et pourquoi ça ne suffit pas)

| Source | Couverture | Localisation | Limite |
|---|---|---|---|
| Ville de Montréal, « Collisions routières » | Agglomération de Montréal | Coordonnées (géocodé) | N'existe que pour Montréal |
| SAAQ, « Rapports d'accident » (Données Québec) | Provincial, 2011–2022 | Région administrative seulement (`REG_ADM`) | Impossible à cartographier finement |
| Ville de Laval | Laval | Adresse (pas de lat/lon) | Orienté fiches d'infraction |
| Ville de Sherbrooke, « Incidents de sécurité publique » | Sherbrooke | Géomatique | 3 ans glissants seulement |

La donnée provinciale point-par-point existe, mais elle est détenue par le ministère des
Transports et de la Mobilité durable (MTMD) et n'est pas ouverte.

## Stratégie de données

Obtenir du MTMD un extrait des collisions **agrégées par segment RTSS et par année**
(gravité, victimes, modes impliqués), puis le joindre à la géométrie ouverte
« Réseau routier – RTSS » (Données Québec) pour produire la carte. L'agrégation au segment
avec suppression des petites cellules neutralise l'objection « renseignements personnels »
(art. 53-54) qui a motivé le refus de la SAAQ, et le précédent Montréal/Sherbrooke montre
qu'un niveau plus fin est déjà diffusé publiquement.

Texte complet de la demande : [demande-acces-mtmd-collisions-rtss.md](demande-acces-mtmd-collisions-rtss.md).

## Suivi de la démarche d'accès à l'information

| Date | Événement |
|---|---|
| 2026-06-10 | Demande à la SAAQ (nº 03.06.35303) : coordonnées des collisions — date de réception par la SAAQ |
| juin 2026 | **Refus de la SAAQ** (art. 53-54) ; la SAAQ désigne le MTMD comme détenteur des coordonnées et **offre de fournir 2023–2025** au niveau région administrative (offre en suspens — à accepter). Texte intégral : [reponse-saaq-03-06-35303.md](reponse-saaq-03-06-35303.md) |
| 2026-06-23 | Lettre au MTMD rédigée (agrégation RTSS + suppression petites cellules + précédents) |
| *(à compléter)* | **Demande transmise au MTMD** — consigner ici la date d'envoi, le mode (formulaire / courriel) et le nº de dossier attribué |
| 2026-07-13 | Textes consignés dans le repo : demande MTMD telle qu'envoyée ([demande-acces-mtmd-collisions-rtss.md](demande-acces-mtmd-collisions-rtss.md)) et réponse SAAQ ([reponse-saaq-03-06-35303.md](reponse-saaq-03-06-35303.md)) |
| 2026-07-11 | Premier retour du MTMD (courriel « BSM, LAI ») : « Est-ce qu'il serait possible de réduire de recherche svp ? » — pas un refus ; demande de réduire la portée. |
| 2026-07-13 | Brouillon de réponse à portée réduite rédigé : [reponse-mtmd-reduction-portee.md](reponse-mtmd-reduction-portee.md) (garder la résolution RTSS ; concéder champs accessoires, DMS et période 2015+) |
| *(à venir)* | Accusé de réception, puis réponse dans le délai légal (20 jours + prolongation possible de 10 jours) |

## Prochaines étapes (quand les données arriveront)

1. Joindre l'extrait MTMD à la géométrie « Réseau routier – RTSS ».
2. Carte de densité/gravité des collisions par segment, filtres par mode (piéton, vélo…),
   gravité et année — même logique de lecture que la carte Vision zéro de Montréal.
3. Intégrer comme fiche/page du site (système de fiches réutilisables) **seulement à ce
   moment-là**.
4. Suite naturelle : version spatiale de l'analyse hauteur-de-capot piétons/cyclistes.

## Sources / jeux liés

- Carte Vision zéro de la Ville de Montréal (modèle visé) : https://ville.montreal.qc.ca/visionzero/
- Réseau routier – RTSS (MTMD, géométrie ouverte) : https://www.donneesquebec.ca/recherche/dataset/reseau-routier-rtss
- Rapports d'accident (SAAQ) : https://www.donneesquebec.ca/recherche/dataset/rapports-d-accident
- Collisions routières (Ville de Montréal) : https://www.donneesquebec.ca/recherche/dataset/vmtl-collisions-routieres
