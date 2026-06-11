# Hauteur de capot estimee et dangerosite

Analyse exploratoire des accidents graves et mortels impliquant pietons et
cyclistes dans `data/raw/accidents_2012-2022.csv`.

## Fichiers produits

- `data/processed/accidents_2012-2022_hauteur_capot_estimee.csv`: accidents
  enrichis avec modele apparie, hauteur totale du vehicule et hauteur de capot
  estimee.
- `data/processed/resume_hauteur_capot_estimee.csv`: synthese par classe de
  hauteur estimee.
- `data/processed/stats_hauteur_capot_estimee.txt`: statistiques rapides.
- `01_accidents_par_hauteur_capot_estimee.svg`: volume d'accidents graves et
  mortels par classe de hauteur.
- `02_part_mortelle_par_hauteur_capot_estimee.svg`: proportion mortelle par
  classe de hauteur.
- `03_part_mortelle_par_type_vehicule.svg`: proportion mortelle par type de
  vehicule apparie.

## Resultats rapides

- Accidents dans le fichier: 4 458.
- Accidents apparies a une dimension vehicule: 2 657 (59,6 %).
- Correlation evenementielle entre hauteur de capot estimee et accident mortel:
  0,076.
- Odds ratio mortel pour `>= 100 cm` vs `< 85 cm`: 1,52.

Par classe de hauteur de capot estimee:

| Classe | Accidents apparies | Graves | Mortels | Part mortelle |
| --- | ---: | ---: | ---: | ---: |
| < 75 cm | 467 | 400 | 67 | 14,35 % |
| 75-84 cm | 1 122 | 939 | 183 | 16,31 % |
| 85-94 cm | 181 | 143 | 38 | 20,99 % |
| 95-104 cm | 525 | 423 | 102 | 19,43 % |
| >= 105 cm | 362 | 276 | 86 | 23,76 % |

## Limites importantes

Le fichier d'accidents ne contient pas l'annee de l'accident. Les fichiers de
vehicules en circulation ne peuvent donc pas etre utilises correctement pour
calculer des taux annuels par parc roulant sans une colonne d'annee d'accident.

La source de dimensions `cardata.wiki` fournit la hauteur totale du vehicule,
pas la hauteur exacte du bord d'attaque du capot. Le champ
`hauteur_capot_estimee_cm` est donc un proxy derive de la hauteur totale et du
type de vehicule SAAQ.

L'appariement est approximatif lorsque les marques/modeles SAAQ sont abreges
(`TOYOT`, `CHEVR`, `COROL`, etc.). Le champ `match_score` aide a filtrer les
appariements moins robustes.

## Sources externes

- cardata.wiki: base ouverte de specifications vehicules, incluant les champs
  longueur, largeur, hauteur et empattement.
- IIHS / Hu et al.: les vehicules avec avant plus haut et plus vertical sont
  associes a un risque pieton plus eleve.
- Tyndall, 2024: une hausse de 10 cm de la hauteur frontale est associee a une
  hausse estimee du risque de fatalite pietonne.
