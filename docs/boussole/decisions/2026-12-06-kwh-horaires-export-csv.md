# kWh horaires par l'export CSV d'Hydro-Québec, agrégés en 5 blocs

- **Date :** 2026-12-06
- **Statut :** Acceptée (Marc : aller de l'avant avec l'issue #13 ; l'export horaire devient la source des kWh ; un export
  seul = 0 bûche ; chevauchements vérifiés et rapportés). Hypothèse, à confirmer : brut hors du dépôt et agrégat en
  5 blocs publié, cible de 3 jours par tranche, seuil de 6 fenêtres d'événement. Le facteur de pointe de 1,25 et
  l'hypothèse de couverture à 100 % sont remplacés par `2026-12-17-reference-saison-besoin-fenetre`.
- **Source :** [issue #13](https://github.com/mgagp/buchometre/issues/13) ; échange avec Marc du 6 déc. 2026.

## Contexte
Depuis la règle du 2026-11-26 (au moins 11 bûches un jour d'événement), le modèle suppose que le feu efface tout le
chauffage électrique pendant une fenêtre Flex D. La valeur de pointe affichée (environ 120 $ par saison) repose sur
cette hypothèse et sur un facteur de pointe de 1,25, jamais mesurés. Les kWh journaliers ne peuvent pas les vérifier.
L'Espace client offre un export CSV horaire (ISO-8859-1, `;`, virgule décimale), avec deux ans d'historique.

## Options
- A. Statu quo : kWh journaliers saisis à la main.
- B. Événements seulement : lire à la main les kWh des fenêtres d'événement.
- C. Échantillonnage par tranches de température, saisi à la main.
- D. Saisie manuelle exhaustive des 24 h.
- E. Export CSV horaire complet, importé par un outil, agrégé en 5 blocs par jour.

## Pour et contre
- A : aucun effort, mais la stratégie « événements d'abord » reste une hypothèse.
- B : peu d'effort, mais pas de contrefactuel horaire (jours sans feu).
- C : profils par tranche, mais N petit par tranche et biais de choix des jours.
- D : tout, pour 12 à 16 h de saisie par saison : disproportionné.
- E : tout, pour quelques minutes par export ; un peu de code ; enjeu de vie privée réglé en gardant le brut hors du dépôt.

## Décision
Option E. L'export CSV horaire est la source normale des kWh ; `outils/importer_horaire.py` l'agrège en 5 blocs
(0–6, 6–10, 10–16, 16–20, 20–24 h, alignés sur les fenêtres Flex D) dans `data/kwh_blocs_AAAA-AAAA.csv`.
- Un export fourni seul veut dire 0 bûche pour ces jours ; les bûches viennent seulement des messages de Marc.
- Un jour déjà saisi n'est jamais écrasé : kWh comparés (tolérance 0,05 kWh), écarts rapportés pour validation.
- Les jours incomplets (moins de 24 h, ou 23 / 25 h aux changements d'heure) sont écartés et signalés.
- Le fichier brut (numéro de contrat, horaires du ménage) reste hors du dépôt public.
- Les tranches de température servent d'indicateur de couverture (cible 3 jours par tranche et par état, plafond 5),
  pas de protocole de saisie. Les jours d'événement sont tous gardés.

## Conséquences
- Site : profil en 5 blocs et couverture par tranche (Journal, `#horaire`), fenêtres 6–10 / 16–20 h dans le tableau des
  journées, kWh réels pendant chaque fenêtre d'événement (accueil), calibration des hypothèses (Méthode, `#calibration`).
- Les décisions (bûches, réserve, seuils) restent calculées par le modèle journalier. La couverture mesurée ne remplace
  l'hypothèse de 100 % qu'à partir de 6 fenêtres d'événement avec feu.
- Hors de cette décision : le recalage du modèle journalier sur 2026-27 (à décider à la mi-janvier) et l'import des
  saisons passées (quand Marc fournira les fichiers).
- Premier constat (17 jours sans feu, 19 nov. au 5 déc.) : la fenêtre du matin consomme environ deux fois la moyenne
  horaire du jour, celle du soir à peu près la moyenne. À suivre par grand froid.
