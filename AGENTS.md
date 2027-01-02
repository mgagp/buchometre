# buchometre : directives pour les agents

Site public : https://mgagp.github.io/buchometre/ · dépôt : https://github.com/mgagp/buchometre

## Commencer ici : la boussole
Avant toute modification autre qu'une saisie, lire [docs/boussole/](docs/boussole/README.md) :
- [INTENTION.md](docs/boussole/INTENTION.md) : pourquoi le projet existe, ses valeurs, son périmètre, qui décide ;
- [PRINCIPES.md](docs/boussole/PRINCIPES.md) : comment trancher quand aucune règle ne s'applique ;
- [decisions/](docs/boussole/decisions/README.md) : les choix datés, avec leurs raisons et leur statut.

Pour une simple saisie, la section « Ajouter une saisie » ci-dessous suffit.

**Le dépôt est la mémoire** (« the repository is the memory »). Un agent, un collaborateur ou un outil qui arrive
à froid (Claude Code lit `CLAUDE.md`, qui renvoie ici) doit trouver dans le dépôt tout ce qu'il faut pour travailler :
règles dans ce fichier, raisons dans la boussole, questions ouvertes dans les [issues](https://github.com/mgagp/buchometre/issues).
Une méthode ou une décision restée dans une conversation ou hors du dépôt n'est pas enregistrée : l'écrire ici
(règle pratique) ou dans `docs/boussole/decisions/` (choix et raison).

**Ajouter une décision** quand un choix change une règle de chauffe, un comportement du site, une contrainte
ou une façon de travailler : copier le modèle de `docs/boussole/decisions/README.md` dans
`docs/boussole/decisions/AAAA-MM-JJ-sujet.md`, ajouter une ligne à l'index, puis faire un commit dédié
(« Boussole : … »). Une décision prise sans l'accord explicite de Marc a le statut « Hypothèse ». On ne réécrit
pas une ancienne décision : on la marque « Remplacée par … ». Ce fichier reste une table de pointeurs : on n'y
recopie pas le contenu de la boussole.

## But
Faire parler les mesures de chauffage au bois d'une maison de Vaudreuil-Dorion (Québec) : bûches brûlées,
kWh Hydro-Québec, température. On en tire l'électricité évitée par le bois, sa valeur en dollars et un
protocole pour l'hiver 2026-2027 : chauffer aux moments les plus rentables (événements de pointe Flex D d'abord,
puis jours les plus froids), avec un stock de bois limité.

## Le site (5 entrées)
- **Saison** (`index.html`) : tableau de bord de la saison courante (recommandation du jour, stock contre réserve,
  avancement, réel contre plan, événements Flex D, calendrier, courbe de stock, recommandé et fait).
- **Journal** (`journal.html`) : historique « recommandé, puis fait », journées saisies, jours à saisir, réel contre plan, mode d'emploi.
- **Stratégie** (`strategie/`) : règles et tarif (`index`), plan de saison simulé (`plan`, ancres `#mensuel`, `#jours`),
  étude météo (`meteo`), inventaire de la pile (`inventaire`).
- **Archives** (`archives/`) : saisons passées ; l'hiver 2023-24 (chiffrier) dans `archives/2023-2024/`.
- **Méthode** (`methode.html`) : modèle, incertitudes, historique des décisions, fonctionnement du site.
- Les anciennes adresses (`protocole*.html`, `jours.html`, `mois-*.html`, `decisions.html`…) redirigent vers les nouvelles
  (`ROUTES` dans `outils/rendu/gabarit.py`). Publiés aussi : `data/recommandation.json` (la recommandation du jour,
  lue par la routine du matin ; champs du jour : `recommandation`, `buches`, `moment`, `raison`, `t_min`, `t_max`, `heure_min`,
  `heure_min_source`, `plan_feu` ; `jours[]` pour hier, aujourd'hui, demain et après-demain) et `data/saison_courante.json`
  (tout l'état du tableau de bord).

## Structure : trois couches séparées
- `sources/` : copies en lecture seule (chiffrier exporté, météo observée EC 2023-2026 `meteo_ec_2023-2026.csv`,
  météo et prévision Open-Meteo, prévision d'Environnement Canada pour Vaudreuil-Dorion, événements de pointe HQ,
  grille tarifaire). Ne pas modifier à la main ; `--maj` les rafraîchit. `sources/maj_statut.json` n'est pas versionné.
- `data/` : **saisie manuelle** `data/saisie_2026-2027.csv`, inventaire `data/inventaire_pile_2026-11.csv`,
  **`data/saisons.json`** (saisons, dates, saison courante), **`data/recommandations_2026-2027.csv`** (historique :
  une ligne par matin, écrite et commitée par le workflow, ne pas modifier à la main), **`data/meteo_observee_2026-2027.csv`**
  (météo observée de la saison : `date,station,min,max,moyenne,source,heure_min`, 30 derniers jours retéléchargés chaque matin
  et commités par le workflow ; ne pas modifier à la main), **`data/kwh_blocs_2026-2027.csv`** (kWh horaires d'Hydro-Québec agrégés
  en 5 blocs par jour, écrit par `outils/importer_horaire.py` ; ne pas modifier à la main) et les CSV/JSON dérivés.
- `outils/calculs/` (données → chiffres, **aucun HTML**) : `preparer_donnees.py` (2023-24, modèle, téléchargements),
  `protocole.py` (météo, creux, simulation), `inventaire.py`, `saison.py` (état de la saison à une date),
  `recommandation.py` (**source canonique** : règle de budget, creux froids, verdict du jour ; la simulation l'utilise aussi ;
  `PLAN` et `plan_feu()` : allumage, recharges et dernière charge, sans effet sur la décision),
  `prevision.py` (Environnement Canada, Open-Meteo en secours ; heure du min : horaire EC sur 24 h, sinon Open-Meteo « (modèle) »), `meteo.py` (**météo observée canonique** : EC
  Ste-Anne-de-Bellevue 1, repli Montréal-Trudeau, puis Open-Meteo étiqueté « estimation par modèle » ; moyenne = (max + min) / 2),
  `valider_saisie.py`, `saisons.py`, `horaire.py` (export horaire HQ → 5 blocs ; indicateurs : couverture par tranche, profils, calibration),
  `efficacite.py` (référence sans feu de la saison pour les kWh attendus ; kWh évités par bûche mesurés).
- `outils/rendu/` (chiffres → HTML, **aucune couleur**) : `gabarit.py` (en-tête, menu, liens, redirections),
  `composants.py` (bloc, jauge, barre de temps, calendrier…), `graphes.py` (SVG, couleurs par variables du thème),
  `pages/` (un module par section : `saison`, `journal`, `strategie`, `methode`, `archives_2023`).
- `theme/` (**apparence seulement**) : `site.css` (variables, typographie), polices OFL, motifs, favicon ; copié dans `rapports/assets/`.
  L'identité vit dans ce dossier (et, au besoin, le logo dans `outils/rendu/gabarit.py`). Classes stables : `theme/README.md`.
- Points d'entrée : `outils/preparer_donnees.py`, `outils/generer_site.py`, `outils/verifier_site.py`,
  `outils/enregistrer_recommandation.py` (ligne du jour dans l'historique ; appelé par le workflow du matin).
- `rapports/` : site généré, **non versionné** (sauf `rapports/img/`). GitHub Actions le reconstruit et le publie à chaque
  push sur `main`, chaque matin à 10 h 45 UTC (5 h 45 à Toronto en hiver, 6 h 45 en été) et à la main
  (`.github/workflows/pages.yml`). En CI, `--maj` rafraîchit météo, prévisions et événements pour la construction
  (sans les commiter, sauf la météo observée) ; si un téléchargement échoue, les fichiers versionnés sont utilisés et l'accueil le dit.
  Le cron et le lancement manuel commitent en plus la recommandation du jour et la météo observée (`github-actions[bot]`,
  `GITHUB_TOKEN`, un seul commit, aucun si rien n'a changé) : faire `git pull` avant de pousser une saisie.
- Essai à une autre date : `BUCHOMETRE_DATE=2026-12-15 python outils/generer_site.py` (dans une copie, avec de fausses données).

## Importer un export horaire Hydro-Québec (source normale des kWh)
L'export CSV horaire de l'Espace client (« Portrait de ma consommation », affichage par heure, Télécharger) est la source
normale des kWh. Format d'origine : ISO-8859-1, séparateur `;`, décimales avec virgule ; colonnes
`Contrat;Date et heure;kWh bas;kWh Haut;Code de consommation;Température moyenne (°C);Code de température`
(« kWh Haut » : consommation au prix de pointe, donc > 0 seulement un jour d'événement).

    python3 outils/importer_horaire.py CHEMIN/export.csv [autre.csv …] [--essai]

- **Le fichier brut reste hors du dépôt** (numéro de contrat, horaires du ménage) : l'outil refuse un fichier placé dans le
  dépôt. Seul l'agrégat `data/kwh_blocs_AAAA-AAAA.csv` est versionné : `date,kwh,kwh_0_6,kwh_6_10,kwh_10_16,kwh_16_20,kwh_20_24,
  kwh_haut,kwh_min_h,t_6_10,t_16_20,heures,qualite` (blocs 0–6, 6–10, 10–16, 16–20, 20–24 h ; kWh = bas + haut ;
  `kwh_min_h` = plus petite heure, charge de base ; `t_*` = température d'HQ dans la fenêtre ; `qualite` = codes de relève).
- **Convention : un export fourni seul = 0 bûche** pour ces jours. Les bûches viennent seulement des messages de Marc
  (« hier 8 bûches »). Les jours absents de la saisie sont ajoutés : `buches=0`, `kwh` = total de l'export,
  `evenement_hq` = oui si « kWh Haut » > 0, sinon non, `jour_temoin=non`, `allumage` vide, remarque « export horaire HQ ». L'import ne remplace jamais une heure d'allumage déjà saisie.
- **Chevauchements** : un jour déjà saisi n'est jamais modifié. Ses kWh sont comparés à l'export (tolérance 0,05 kWh,
  l'arrondi) ainsi que l'événement ; un écart est rapporté pour validation par Marc, puis corrigé à la main s'il le confirme.
  Seul un kWh vide est complété. Deux exports qui se recouvrent et diffèrent : le jour est écarté et signalé.
- **Jours incomplets** (moins d'heures que prévu : 24, ou 23 / 25 aux changements d'heure ; valeurs manquantes) et
  jour en cours : écartés et signalés. Données aux 15 min : regroupées par heure.
- **Codes de relève** (colonnes « Code de consommation » et « Code de température »). Selon la
  [FAQ d'Hydro-Québec](https://www.hydroquebec.com/residentiel/faq.html) : R réelle, M moyenne, E estimée,
  ND non disponible, P partiel, « Non CNG » compteur non communicant ou moyenne. Si le compteur n'a pas pu être relevé
  pendant un ou plusieurs jours, HQ répartit également la consommation sur les jours manquants (données quotidiennes) ;
  l'effet sur les heures de l'export n'est pas documenté. **Garde-fou** ([issue #14](https://github.com/mgagp/buchometre/issues/14),
  approuvé par Marc le 2026-12-17) : l'import écrit les codes de consommation du jour dans `qualite` et **conserve** un jour
  non R dans la saisie et dans les blocs, avec son code ; le rapport d'import (aussi en `--essai`) liste ces jours sous
  « Qualité ». Les analyses horaires (profils en 5 blocs, couverture par tranche, fenêtres d'événement, calibration de la
  page Méthode) **écartent** tout jour dont `qualite` ≠ R ; le Journal (`#horaire`) et la Méthode (`#calibration`) indiquent
  le nombre et les dates de ces jours s'il y en a. « Code de température » n'est pas lu. Si le rapport signale un jour non R,
  le mentionner à Marc.
- Jours hors de la saison courante (saisons passées) : blocs seulement, dans `data/kwh_blocs_AAAA-AAAA.csv` de leur hiver.
- `--essai` imprime le rapport sans rien écrire. Le rapport liste : jours ajoutés, jours concordants, écarts à valider, jours écartés.
- Ensuite : régénérer, vérifier, un commit (« Import horaire du … au … »), push. Les bûches d'un jour de feu suivent par message
  (mettre à jour la ligne, ne pas la dupliquer).

## Ajouter une saisie
Une ligne par jour dans `data/saisie_2026-2027.csv`, même sans feu, UTF-8, virgules :

    date,buches,allumage,kwh,evenement_hq,jour_temoin,stock_compte,remarque
    2026-12-08,5,05:30,61,oui,non,,pour l'événement du matin
    2026-12-01,0,,72,non,non,330,tas recompté

- `date` AAAA-MM-JJ ; `buches` nombre ; `allumage` heure d'allumage du feu, HH:MM sur 24 h, facultative (vide si inconnue ou sans feu) ; `kwh` consommation du jour (normalement remplie par l'import horaire), **peut rester vide**
  et être complété plus tard (mettre à jour la ligne, ne pas la dupliquer) ; `evenement_hq` oui/non ;
  `jour_temoin` oui si jour froid volontairement sans feu ; `stock_compte` facultatif (recomptage réel) ; `remarque` libre.
- Heure d'allumage ([décision du 2027-01-02](docs/boussole/decisions/2027-01-02-heure-allumage.md)) : quand la routine du matin
  demande de saisir un jour de feu, elle demande aussi l'heure d'allumage avec les bûches, en gardant son format bref.
  Marc donne l'heure approximative avec les bûches (« hier 8 bûches, allumé vers 10 h » → `10:00`), surtout les jours
  d'événement de pointe Flex D. S'il ne la donne pas, laisser `allumage` vide : ne pas la déduire des kWh.
- Analyse horaire : un feu allumé après 7 h est classé à part pour la couverture de 6–10 h (il ne mesure pas un feu de 6 h) ;
  le jour reste valide pour les fenêtres qui commencent après l'allumage. Un feu allumé après 16 h est de même écarté de 16–20 h.
  Une heure inconnue est comptée comme avant. La recommandation quotidienne n'utilise pas encore cette colonne.
- Une valeur inconnue reste vide : ne jamais inventer un chiffre. Les jours sans ligne sont signalés à partir du 1er déc.
- `preparer_donnees.py` valide la saisie d'abord : une **erreur** (date illisible ou en double, date future, nombre
  invalide, heure d'allumage illisible, oui/non invalide) arrête tout et bloque la publication ; une valeur inhabituelle (dont une heure d'allumage avec 0 bûche) est seulement signalée.

## Régénérer, vérifier, publier
    python outils/preparer_donnees.py --maj   # --maj : météo, prévision, événements HQ (facultatif)
    python outils/generer_site.py             # génère rapports/
    python outils/verifier_site.py            # liens internes, ancres, aucune couleur codée en dur
    git pull --rebase                         # récupérer le commit automatique du matin
    git add data/saisie_2026-2027.csv && git commit -m "Saisie du 2026-12-08 au 2026-12-10"
    git push                                  # Actions reconstruit et publie (≈ 1 min)

## Changer de saison (ex. 2027-2028)
Ajouter une entrée `type: suivi` dans `data/saisons.json` (dates, `debut_suivi`, `flex_d`, fichiers), créer
`data/saisie_2027-2028.csv` (en-tête seulement, mêmes colonnes que dans « Ajouter une saisie »), mettre `courante` à `2027-2028`. La saison précédente apparaît dans
Archives avec son tableau de bord figé. À revoir à ce moment : inventaire de départ et paramètres du protocole
(`outils/calculs/protocole.py`, encore propre à 2026-27).

## Règles
1. **Un commit par saisie**, même si elle couvre plusieurs jours. Pas de pull request, push direct sur `main`.
   Issues seulement pour les jalons ou une vraie question. Avant de pousser, `git pull --ff-only` (ou `--rebase`)
   pour récupérer le commit automatique du matin.
2. Ne jamais modifier les chiffriers Google de Marc : ils sont en lecture seule.
3. Aucun chiffre saisi à la main dans une page : tout vient de `data/`.
4. Les lignes « E » (extrapolées) du chiffrier 2023-24 sont signalées et exclues des calculs.
5. Les écarts sont signalés (page Qualité), jamais corrigés en silence. Toujours distinguer mesuré / calculé / hypothèse.
6. Dépôt public : aucune adresse, numéro de client, de contrat ou de compteur, courriel, lien privé ou chemin local
   (ni dans les fichiers, ni dans les commits, ni dans les issues). Les exports horaires bruts restent hors du dépôt.
7. Le style (identité visuelle) reste dans `theme/` : aucune couleur dans le Python, aucune donnée dans le thème.
8. Avant de pousser : `outils/verifier_site.py` doit passer (il tourne aussi en CI).

## Modèle en bref
- Régression sur 102 jours mesurés (2023-24), météo observée d'EC : kWh ≈ 46 + 2,29 × degrés-jours (base 18 °C)
  − 4,87 × bûches, soit ≈ 4,9 kWh évités par bûche (3,9 à 6,2). Avant/après : `docs/recalibration-meteo-ec-2026-11.md`.
  En 2023-24 le feu suivait le froid : pente et ordonnée mal identifiées (issue #15). Le 4,87 sert encore aux décisions et
  aux $ ; recalage à la mi-janvier.
- Référence sans feu de la saison (issue #15, `calculs/efficacite.py`) : kWh = a + b × DJ sur les jours sans feu, sans
  événement, kWh connu et relève « R » (au moins `ref_min_jours` jours couvrant `ref_min_plage_dj` DJ, sinon repli sur le
  modèle 2023-24). « kWh attendus » d'un jour = référence(DJ) − 4,87 × bûches ; un DJ hors de la plage couverte est marqué
  (extrapolation). Efficacité mesurée = Σ (référence − kWh mesuré) / Σ bûches sur les jours de feu, affichée à côté du 4,87
  (Journal et Méthode, `#efficacite`). Des jours témoins froids (sous −10 °C) la rendraient fiable : proposition, à décider par Marc.
- Tarif **Flex D** (1er avril 2026), hiver du 1er déc. au 31 mars : 4,886 ¢/kWh jusqu'à 40 kWh × jours, puis
  9,103 ¢ ; **46,463 ¢/kWh pendant un événement de pointe** (6 h-10 h ou 16 h-20 h, avis la veille avant 15 h).
  Hors hiver : tarif D (7,065 / 11,142 ¢).
- Stock de départ 2026-27 : inventaire mesuré de la pile, ≈ 876 bûches (≈ 4,1 cordes de face, bûches de 16 po,
  une seule rangée : confirmé par Marc).
- Règles de chauffe (révisées le 2026-11-26 et le 2026-12-17) : événement toujours, en journée de chauffe complète
  (≥ 11 bûches, plus si la fenêtre en demande, au plus 15) ; réserve de `regle_buches_evt` bûches par événement attendu
  (11 depuis le 2026-12-17) ; jours ≤ −5 °C jusqu'à 12 bûches ; surplus libéré dès le 1er janvier ; 50 bûches sous le plan
  → événements seulement. Une seule implémentation : `outils/calculs/recommandation.py`. Le plan = la règle appliquée à la
  météo réelle depuis l'inventaire ; la projection = la règle sur la prévision, puis la même règle appliquée au stock
  projeté sur la météo et les événements de chacun des 3 hivers simulés (moyenne des trois, avec leur fourchette).
- Besoin de chauffage d'une fenêtre d'événement (issue #15) : a + b × DJ, mesuré sur les jours sans feu de la saison,
  distinct le matin et le soir (`besoin_fenetre_matin`, `besoin_fenetre_soir`, provenance dans `besoin_fenetre_source`) ;
  plage inconnue = matin. Un matin froid n'est pas entièrement couvert au plafond de 15 bûches : la couverture simulée des
  fenêtres est un calcul, affiché comme tel (pas de « 100 % »).
- Moment du feu (issue #10, révisé le 2026-11-26 et le 2026-12-06) : un seul feu gardé vivant toute la journée, conduit
  comme pendant l'hiver de référence. Allumer ≈ 1 h avant le moment visé (montée de 60 min), mais pas avant 6 h
  (`PLAN["allumage_tot"]`) : tout jour de feu s'allume à 6 h (pleine chaleur vers 7 h), même avec le seul événement de 16 h ;
  première charge de 4 bûches (3 à 5), puis 1 à 2 bûches par recharge ≈ toutes les 2 h (braises ardentes) ; dernière charge
  vers 18 h, puis laisser baisser ; chauffe tardive (dernière charge vers 20 h 30, feu jusque vers 21 h) seulement si le
  minimum prévu, nuit ou matin, est ≤ −15 °C (`PLAN["froid_tardif"]`). Ce seuil est un repère raisonnable mais arbitraire,
  pas une observation : paramètre ajustable, à préciser avec les kWh horaires. Un jour d'événement, le feu est entretenu
  jusqu'à la fin de la fenêtre. Le champ `nuit_froide` de `data/recommandation.json` signale la chauffe tardive.
  Part de la chaleur d'une bûche livrée dans la fenêtre : 55 % le matin, 70 % l'après-midi.
- Méthode de chauffe de l'hiver de référence (2023-24, précisée par Marc le 2026-12-06 ; page Méthode, `#chauffe-reference`) :
  allumage vers 6 h ; 45 à 60 min avant la température optimale ; première charge de 3 à 5 bûches selon la grosseur ; laisser
  se consumer jusqu'aux braises ardentes (assez pour relancer), puis recharger pour garder la température optimale ; chauffe
  toute la journée, arrêt vers 18 h–19 h (on dort mieux au frais) ; jusque vers 21 h si la journée est à −15 °C ou plus froid.
  Le coefficient de 4,9 kWh/bûche inclut cette conduite. `plan_feu` la suit depuis le 2026-12-06 (décision
  `2026-12-06-plan-de-feu-hiver-reference`) ; seuls le seuil de −15 °C (arbitraire) et l'intervalle des recharges restent à préciser.
  La décision et le nombre de bûches restent calculés sur la moyenne (max + min) / 2.
- kWh horaires (issue #13, décision du 2026-12-06) : 5 blocs par jour ; la page Méthode (`#calibration`) compare les hypothèses
  (besoin de fenêtre, couverture calculée) aux mesures. Les paramètres du besoin sont figés dans les hypothèses ; la couverture
  mesurée ne remplace le calcul qu'à partir de 6 fenêtres d'événement avec feu. Recalage du modèle journalier :
  à décider à la mi-janvier (décision 5 de l'issue #13, correctif 5 de l'issue #15).
- Limites connues : la prime d'événement réelle n'est pas encore comptée dans les $ du tableau de bord ; les kWh et $ évités
  réels reposent sur le 4,87 supposé tant que l'efficacité mesurée n'a pas assez de jours de feu ; la référence de saison et le
  besoin de fenêtre ne couvrent que des jours doux (DJ ≤ 21 au 2026-12-17) et sont extrapolés par grand froid.
