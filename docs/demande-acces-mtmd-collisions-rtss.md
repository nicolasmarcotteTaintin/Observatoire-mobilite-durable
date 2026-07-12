# Demande d'accès — données de collisions routières agrégées (RTSS), hors Montréal

**Statut :** demande transmise au MTMD — le texte ci-dessous est la **version envoyée**
(consignée le 13 juillet 2026 ; date d'envoi exacte et nº de dossier à consigner dans
[projet-carte-vision-zero-quebec.md](projet-carte-vision-zero-quebec.md), section « Suivi »)
**Projet :** [Carte Vision zéro pour l'ensemble du Québec](projet-carte-vision-zero-quebec.md)
**Destinataire :** Responsable de l'accès aux documents, ministère des Transports et de la Mobilité durable (MTMD)
**Origine :** fait suite au refus de la SAAQ (demande nº 03.06.35303, réponse du 10 juin 2026), qui désigne le MTMD comme détenteur des coordonnées géographiques des accidents.

## Contexte de la stratégie

Hors de l'agglomération de Montréal, il n'existe **aucun jeu provincial de collisions
géocodé ouvert**. Le provincial ouvert (SAAQ « Rapports d'accident », 2011‑2022) est
agrégé à la **région administrative** seulement (`REG_ADM`), sans coordonnées. Seules
quelques villes diffusent leur propre donnée localisable (Laval à l'adresse, Sherbrooke
géomatique sur 3 ans). La donnée point‑par‑point provinciale est détenue par le MTMD et
n'est pas ouverte.

Le cadrage de la demande vise à neutraliser un refus au titre des articles 53‑54
(protection de l'identité des victimes) :

- demander une **agrégation au segment RTSS** (référentiel natif du MTMD), pas des
  incidents individuels ;
- offrir d'emblée la **suppression des petites cellules** ;
- invoquer le **précédent** : Montréal (données SAAQ, géocodées) et Sherbrooke diffusent
  déjà publiquement un niveau plus fin que ce qui est demandé ici ;
- la géométrie du **« Réseau routier – RTSS »** étant elle‑même ouverte sur Données
  Québec, l'extrait demandé devient directement cartographiable par simple jointure.

---

## Texte de la demande (version envoyée)

La présente demande est faite en vertu de la Loi sur l'accès aux documents des organismes publics et sur la protection des renseignements personnels.

**Contexte**

La présente fait suite à ma demande no 03.06.35303 adressée à la Société de l'assurance automobile du Québec, laquelle m'a informé, le 10 juin 2026, que les coordonnées géographiques des accidents ne sont pas détenues par son organisme, mais bien par le ministère des Transports et de la Mobilité durable. Je m'adresse donc à vous. Ces données sont destinées à un travail d'analyse non commercial de sécurité routière et de mobilité durable, diffusé publiquement.

**Documents et données demandés**

Je demande un extrait, en format électronique exploitable (CSV ou géomatique), des collisions routières survenues sur le réseau routier québécois à l'exterieur de Montréal (déjà disponible en données ouvertes), agrégées par segment du réseau et par année.

Pour chaque segment et chaque année, je souhaite obtenir :

- la référence de localisation au réseau, référence RTSS (route, tronçon, section, sous-route et, si possible, le chaînage), permettant la jonction avec la géométrie ouverte du « Réseau routier RTSS » publiée sur Données Québec ;
- la région administrative, la MRC et la municipalité ;
- le nombre de collisions et le nombre de victimes ;
- la ventilation par gravité (mortelle, grave, légère, dommages matériels seulement) ;
- la présence, par mode d'usager, des collisions impliquant un piéton, un cycliste, un motocycliste/cyclomotoriste, un véhicule lourd, une automobile ou un camion léger (indicateurs ou comptes) ;
- si disponibles : la vitesse affichée et la catégorie de route.

Période : de 2012 à l'année la plus récente disponible.

**Protection des renseignements personnels**

Je ne demande AUCUN renseignement nominatif ni aucune donnée individuelle permettant d'identifier une personne, un véhicule, ni le moment précis d'un accident. Une agrégation au segment et à l'année me convient entièrement. Afin de répondre à toute préoccupation au titre des articles 53, 54 et 59 de la Loi, je consens à ce que les segments-années comportant un faible nombre de collisions soient supprimés ou regroupés (suppression des petites cellules, selon le seuil que votre organisme juge approprié). Cette agrégation rend la donnée non identifiante par construction.

**Précédent**

Des données de collisions géolocalisées issues de la même source (rapports policiers normalisés par la SAAQ) sont déjà diffusées publiquement, notamment par la Ville de Montréal (jeu « Collisions routières », avec coordonnées) et par la Ville de Sherbrooke (« Incidents de sécurité publique », géomatique). La présente demande ne vise pas un niveau de détail plus fin que ces diffusions existantes : elle vise une agrégation par segment, accompagnée d'une suppression des petites cellules et d'une temporalité réduite à l'année — soit un niveau moins désagrégé que les fiches individuelles géolocalisées déjà diffusées.

**Demande subsidiaire**

Si l'agrégation au segment RTSS n'est pas réalisable, j'accepte, à défaut :

a) les coordonnées des collisions rattachées (accrochées) au réseau routier ou arrondies ; ou
b) une agrégation à l'intersection ou au tronçon, selon ce que vos systèmes permettent de produire.

Je demeure disponible pour préciser ou ajuster la portée de cette demande afin d'en faciliter le traitement dans le délai prévu par la Loi.

Je vous prie d'agréer, Madame, Monsieur, l'expression de mes salutations distinguées.

---

## Sources / jeux liés

- Réseau routier – RTSS (MTMD, géométrie ouverte) : https://www.donneesquebec.ca/recherche/dataset/reseau-routier-rtss
- Rapports d'accident (SAAQ, provincial, région administrative seulement) : https://www.donneesquebec.ca/recherche/dataset/rapports-d-accident
- Collisions routières (Ville de Montréal / SAAQ, géocodé — précédent) : https://www.donneesquebec.ca/recherche/dataset/vmtl-collisions-routieres
- Incidents de sécurité publique (Ville de Sherbrooke, géomatique — précédent) : https://www.donneesquebec.ca/recherche/dataset/?groups=transport
- Localisation des accidents de la route (Ville de Laval, niveau adresse) : https://www.donneesquebec.ca/recherche/dataset/accidents-de-la-route
