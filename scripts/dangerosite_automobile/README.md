# Dangerosite automobile

Scripts importes depuis `/Volumes/Extreme SSD/github_external/SAAQ_accidents` pour documenter l'analyse de hauteur des vehicules et de gravite des collisions.

## Scripts

- `hood_height_public_safety.py`: appariement des collisions avec une hauteur de capot estimee.
- `hood_height_fatal_to_severe_ratio.py`: ratio morts / blesses graves par classe de hauteur de capot.
- `hood_height_fleet_comparison.py`: comparaison avec le parc roulant apparié.
- `hood_height_excess_deaths.py`: estimation d'exces de deces par rapport a une reference basse.
- `vehicle_height_fleet_comparison.py`: comparaison par hauteur totale du vehicule.
- `vehicle_height_fatal_to_severe_ratio.py`: ratio morts / blesses graves par hauteur totale.
- `vehicle_height_fatal_to_severe_ratio_3bins.py`: version en trois classes.
- `vehicle_height_fatal_to_severe_ratio_10bins.py`: version en dix classes.
- `render_figures_with_n.py`: generateur local des quatre figures publiees sur la page automobile, avec le `n` de chaque categorie.

## Sorties utilisees par le site

- Donnees traitees: `data/processed/dangerosite_automobile/`
- Figures: `assets/dangerosite_automobile/`

Les scripts conservent les chemins de travail de l'analyse source. Les adapter avant regeneration si les donnees brutes sont deplacees dans ce depot.
