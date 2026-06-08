# L'Observatoire de la mobilité durable

Site statique construit à partir des fichiers du dossier local `bixi`.
Il expose les stations du flux BIXI courant et les stations Longueuil présentes dans l'export animé du 11 juin 2025.

## Prévisualiser

```bash
python3 -m http.server 8000
```

Puis ouvrir `http://localhost:8000`.

## Régénérer les données compactes

```bash
python3 scripts/build_site_data.py
```

Le script lit les CSV et exports du dossier source `bixi`, puis écrit `data/site-data.js`.
Pour pointer vers un autre dossier source:

```bash
BIXI_SOURCE_ROOT=/chemin/vers/bixi python3 scripts/build_site_data.py
```

## Ajuster rapidement les textes et libellés

Les changements de présentation qui ne modifient pas les chiffres peuvent être faits dans `data/site-ui.js`, sans régénérer `data/site-data.js`.
Ce fichier permet notamment de surcharger:

- des textes par `id` HTML;
- des libellés ou descriptions d'animations par identifiant;
- des libellés de réseaux de stations;
- des variables CSS globales.

Régénérer les données seulement quand les sources, volumes, séries, stations ou statistiques changent.

## Déployer sur Vercel

Le site est statique et ne demande pas de build step. Dans Vercel:

- Framework Preset: `Other`
- Build Command: laisser vide
- Output Directory: `.`

`vercel.json` configure les headers de sécurité et le cache CDN:
les fichiers vivants (`index.html`, `app.js`, `styles.css`, `data/site-data.js`) restent revalidés à chaque visite, tandis que les images et gros exports JS d'animations sont mis en cache plus longtemps.
