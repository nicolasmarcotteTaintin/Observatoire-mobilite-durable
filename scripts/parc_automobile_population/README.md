# Parc automobile vs population — zones denses du Québec

Analyse servie par `parc-automobile-vs-population.html` (racine du site).
Compare la croissance du parc de véhicules de promenade (SAAQ) à celle de la
population (ISQ/MSSS) sur deux fenêtres : 2002→2022 (« 20 ans ») et
2017→2022 (« 5 ans »), pour Montréal (06), Laval (13), Capitale-Nationale (03)
et l'ensemble du Québec.

## Données

- `data/processed/parc_automobile_population/saaq_vehicules_promenade_regions_long.csv`
  — extraction brute des tableaux « Véhicules en circulation selon le type
  d'utilisation, le type de véhicule et la région de résidence du propriétaire »
  (section Promenade), toutes régions, toutes éditions, avec provenance
  (fichier, page, tableau) par ligne.
- `data/processed/parc_automobile_population/dataset_final.json`
  — série fusionnée consommée par la page HTML : catégorie
  `promenade_auto_ou_camion_leger` (sous-total autos + camions légers, incl.
  type indéterminé), édition la plus récente retenue par année, valeurs
  2002-2003 chaînées (× ratio 2004 entre éditions 2007 et 2009 : +2,1 à +2,5 %
  selon la zone), plus population totale (estimations comparables ISQ/MSSS,
  niveau RSS = région administrative pour ces zones).

## Sources primaires

Dossiers statistiques SAAQ (PDF, récupérés en juillet 2026) :

| Édition | Années utilisées | URL |
|---|---|---|
| Données et statistiques 2005 | (contrôle) | web.archive.org/web/20181213095207id_/https://saaq.gouv.qc.ca/fileadmin/documents/publications/donnees-statistiques-2005.pdf |
| Dossier statistique bilan 2007 | 2002-2003 (chaînées) | web.archive.org/web/20181212223035id_/https://saaq.gouv.qc.ca/fileadmin/documents/publications/espace-recherche/dossier-statistique-bilan-2007.pdf |
| Dossier statistique bilan 2009 | 2004-2009 | web.archive.org/web/20240525011324id_/https://saaq.gouv.qc.ca/blob/saaq/documents/publications/espace-recherche/dossier-statistique-bilan-2009.pdf |
| Dossier statistique bilan 2010 | (contrôle) | web.archive.org/web/20181213221754id_/https://saaq.gouv.qc.ca/fileadmin/documents/publications/espace-recherche/dossier-statistique-bilan-2010.pdf |
| Dossier statistique bilan 2015 | 2010-2013 | web.archive.org/web/20181212223038id_/https://saaq.gouv.qc.ca/fileadmin/documents/publications/espace-recherche/dossier-statistique-bilan-2015.pdf |
| Dossier statistique bilan national 2019 | 2014-2016 | saaq.gouv.qc.ca/blob/saaq/documents/publications/espace-recherche/dossier-statistique-bilan-national-2019.pdf |
| Dossier statistique 2022 | 2017-2022 | web.archive.org/web/20240422120008id_/https://saaq.gouv.qc.ca/blob/saaq/documents/publications/espace-recherche/dossier-statistique-2022-bilan-routier.pdf |

Population : MSSS/ISQ, « Estimations et projections de population comparables »,
donneesquebec.ca/recherche/dataset/911a70f1-1053-4f4a-9c3b-529de857bb16
(fichier `estimationprojectionuniquedonneesouvertes.csv`, TypeDonnees=Estimation,
Sexe=Total, niveaux RSS et Québec).

## Reproduire

```bash
python3 extract_saaq_regions.py <dossier_des_pdf>   # produit le CSV long
```

(nécessite `pdfplumber` ; les PDF ne sont pas commités — les télécharger via
les URL ci-dessus.)

## Limites connues

- 2022 est la dernière année publiée avec le découpage régional (juillet 2026).
- Montérégie et Estrie exclues : transfert de deux MRC en 2021 (rupture ~−10 %).
- Révision SAAQ entre éditions 2007 et 2009 (~+2,3 %) traitée par chaînage ;
  éditions 2009→2022 cohérentes entre elles (écarts < 0,5 % aux chevauchements).
- La fenêtre « 5 ans » (2017-2022) inclut les années de pandémie.
