# Contribuer une analyse

L'Observatoire est participatif : vous pouvez proposer votre propre section d'analyse de
mobilité durable. Cette page décrit la marche à suivre. La version grand public se trouve
sur [`contribuer.html`](contribuer.html).

## Deux façons de proposer

- **Sans coder** — ouvrez une [proposition par formulaire](../../issues/new?template=proposer-section.yml).
  Les champs reprennent le gabarit ci-dessous ; un mainteneur convertit votre proposition en fiche.
- **Avec Git** — ajoutez vous-même la fiche et ouvrez une Pull Request (voir plus bas).

## Le format d'une section

Chaque contribution est un fichier `contributions/<slug>.md` :

1. un **frontmatter JSON** entre deux lignes `---` (les métadonnées) ;
2. le **texte d'analyse** en paragraphes simples (séparés par une ligne vide).

Le texte est affiché tel quel via `textContent` : aucun HTML n'est interprété, donc aucune
injection de code n'est possible. Le contrat complet est décrit dans
[`contributions/schema.json`](contributions/schema.json) ; un modèle prêt à copier est fourni
dans [`contributions/_TEMPLATE.md`](contributions/_TEMPLATE.md).

Champs **obligatoires** : `titre`, `eyebrow`, `page` (`velo` | `pietons` | `automobile` | `general`),
`resume`, `sources` (au moins une, avec URL `http(s)`), `auteur`, `date` (AAAA-MM-JJ).
Champs **optionnels** : `slug`, `indicateurs`, `tableau`, `methodo`, `licence` (défaut `CC BY 4.0`).

## Soumettre par Pull Request

```bash
# 1. Forkez puis clonez le dépôt, créez une branche
git checkout -b contribution/mon-analyse

# 2. Créez votre fiche à partir du modèle
cp contributions/_TEMPLATE.md contributions/mon-analyse.md
#    …éditez le frontmatter et écrivez l'analyse…

# 3. Validez et régénérez les données du site
python3 scripts/build_contributions.py

# 4. Commitez la fiche ET le fichier généré
git add contributions/mon-analyse.md data/contributions.js
git commit -m "Contribution : mon analyse"

# 5. Poussez et ouvrez une Pull Request
```

Le validateur refuse toute fiche non conforme avec un message clair. Le site étant statique
(aucune étape de build au déploiement), le fichier généré `data/contributions.js` **doit être
commité**. L'intégration continue revérifie la validité et la synchronisation à chaque PR.

## Critères d'acceptation

- Sources ouvertes, vérifiables et citées (au moins une, avec URL).
- Méthode décrite et, idéalement, reproductible (script ou requête partagés).
- Constat clair et chiffres exacts ; pas d'extrapolation non étayée.
- Aucune donnée personnelle, aucun contenu diffamatoire.
- Licence compatible — `CC BY 4.0` par défaut.

Une contribution mûre peut être **promue** en section canonique sur la page du mode concerné,
avec un lien-passerelle depuis les pages liées — sans jamais dupliquer la figure ou les données.
