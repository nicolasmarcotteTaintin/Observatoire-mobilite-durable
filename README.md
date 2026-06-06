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

Le script lit les CSV et exports du dossier `/Volumes/Extreme SSD/github_external/bixi`, puis écrit `data/site-data.js`.
Pour pointer vers un autre dossier source:

```bash
BIXI_SOURCE_ROOT=/chemin/vers/bixi python3 scripts/build_site_data.py
```

## Déployer sur Vercel

Le site est statique et ne demande pas de build step. Dans Vercel:

- Framework Preset: `Other`
- Build Command: laisser vide
- Output Directory: `.`

`vercel.json` configure les headers de sécurité et le cache CDN:
les fichiers vivants (`index.html`, `app.js`, `styles.css`, `data/site-data.js`) restent revalidés à chaque visite, tandis que les images et gros exports JS d'animations sont mis en cache plus longtemps.
