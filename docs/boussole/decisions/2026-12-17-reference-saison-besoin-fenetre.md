# Référence sans feu de la saison, besoin de fenêtre mesuré, projection par la règle, efficacité mesurée

- **Date :** 2026-12-17
- **Statut :** Acceptée pour le principe des correctifs 1 à 4 (accord de Marc du 2026-12-17 pour lancer les travaux,
  [issue #15](https://github.com/mgagp/buchometre/issues/15)) ; les valeurs chiffrées ci-dessous (seuils de la référence,
  forme du besoin, réserve de 11) sont des choix d'application, en « Hypothèse » jusqu'à la revue de Marc.
- **Source :** revue critique du 2026-12-17 (issue #15) ; Marc confirme que l'isolation de la maison n'a pas changé depuis 2023-24.

## Contexte
La revue critique a trouvé deux hypothèses contredites par des données déjà dans le dépôt, et un angle mort :
- les « kWh attendus » du Journal venaient du modèle 2023-24 (46,2 + 2,29 × DJ − 4,87 × bûches), mal identifié parce
  que le feu suivait le froid ; sur les 28 jours sans feu de 2026-27, il surestime la consommation d'environ 9 kWh/jour ;
- le besoin de chauffage d'une fenêtre d'événement (4 × 1,25 × 2,29 × DJ / 24, ≈ 14 kWh à 30 DJ) était environ trois
  fois trop bas le matin : le bloc 6–10 h mesuré vaut 6,5 + 1,14 × DJ (≈ 41 kWh à 30 DJ) ; l'affirmation « fenêtre
  couverte à 100 % avec 11 bûches » ne tenait pas un matin froid ;
- au-delà de la prévision, la projection reprenait la dépense moyenne simulée, sans réagir au stock réel ;
- la saison supposait l'efficacité d'une bûche (4,87 kWh) au lieu de la mesurer.

## Options
- A. Statu quo jusqu'au recalage de la mi-janvier.
- B. Correctifs 1 à 4 de l'issue #15 maintenant, sans toucher au 4,87 ni au modèle 2023-24 (correctif 5 à la mi-janvier).

## Pour et contre
- A : rien à faire ; mais le Journal montre des écarts biaisés, la couverture des événements est surestimée et la réserve
  sous-dimensionnée pendant les semaines où tombent la plupart des événements.
- B : chiffres cohérents avec les mesures de la saison ; besoin et référence encore extrapolés par grand froid (jours sans
  feu seulement de 8,7 à 20,8 DJ).

## Décision
Option B :
1. **Référence sans feu de la saison** (`calculs/efficacite.py`) : kWh = a + b × DJ sur les jours sans feu, sans
   événement, kWh connu et relève « R » ; au moins 10 jours couvrant 8 DJ (`ref_min_jours`, `ref_min_plage_dj`), sinon repli
   explicite sur le modèle 2023-24. kWh attendus = référence(DJ) − 4,87 × bûches. Au 2026-12-17 : **17,4 + 3,66 × DJ**
   (28 jours, DJ 8,7 à 20,8, écart-type résiduel 6,7 kWh). Hors de la plage : marqué comme extrapolé.
2. **Besoin de fenêtre** (chauffage seul, sans la charge de base de 0,49 kWh/h) : forme a + b × DJ, distincte matin et soir,
   paramètres figés dans les hypothèses avec leur provenance : matin **4,5 + 1,14 × DJ**, soir **−0,4 + 0,63 × DJ**
   (avant : 0,48 × DJ, matin comme soir). Plage inconnue : matin. Forme choisie plutôt que « facteur × pente » pour ne
   plus dépendre de la pente 2023-24, qui sera recalée.
3. **Réserve par événement** : même dérivation qu'au 2026-11-26 (bûches d'une journée complète par événement réel de
   2024-26) : 8,9 → 10,6, d'où **9 → 11 bûches**.
4. **Projection** : au-delà de la prévision, la règle (`RG.decider`) est réappliquée au stock projeté sur la météo et les
   événements de chacun des 3 hivers simulés ; la projection est leur moyenne, avec la fourchette.
5. **Efficacité mesurée** : Σ (référence − kWh mesuré) / Σ bûches sur les jours de feu (relève R), avec un écart-type et le
   nombre de jours, à côté du 4,87 (Journal, Méthode). Jours de feu hors de la plage de la référence signalés. Jours
   témoins froids (sous −10 °C) : proposés dans le texte, à décider par Marc ; la recommandation du jour ne change pas.

## Conséquences
Avant / après (données du 2026-12-17, sans prévision rafraîchie) :

| Indicateur | Avant | Après |
|---|---|---|
| Bûches, jour d'événement du matin, DJ 25 (−7 °C) | 11 (fenêtre seule : 5) | 13 (fenêtre seule : 13) |
| Bûches, jour d'événement du matin, DJ 30 (−12 °C) | 12 (fenêtre seule : 6) | 15 (fenêtre seule : 15) |
| Réserve par événement ; au 1er déc. / 1er janv. | 9 ; 207 / 175 | 11 ; 253 / 214 |
| Météo 2023-24 : fenêtres couvertes, valeur règle / quotidien | 4/4, 372 $ / 472 $ | 4/4, 421 $ / 491 $ |
| Météo 2024-25 : fenêtres couvertes, valeur règle / quotidien | 26/26, 612 $ / 602 $ (+10 $) | 11/26, 754 $ / 640 $ (+113 $) |
| Météo 2025-26 : fenêtres couvertes, valeur règle / quotidien | 19/19, 572 $ / 558 $ (+13 $) | 6/19, 669 $ / 581 $ (+88 $) |
| Fin de saison projetée | ≈ 132 bûches | ≈ 81 bûches (0 à 242 selon l'hiver) |
| kWh attendus, jours sans feu 2026-27 (écart moyen) | ≈ −8,6 kWh | ≈ 0 (par construction) |

- La stratégie « événements d'abord » vaut plus que ce que le site affichait (prime simulée ≈ ×1,8) ; avec la météo de
  2023-24, la règle laisse ≈ 184 bûches au 31 mars, d'où une valeur sous l'étalement (ce bois sert l'hiver suivant).
- Un matin froid n'est pas entièrement couvert au plafond de 15 bûches : la couverture simulée est affichée comme un calcul.
- Remplace la réserve de 9 de `2026-11-26-journee-complete-feu-continu`, et le facteur de pointe de 1,25 et l'hypothèse
  de couverture à 100 % de `2026-12-06-kwh-horaires-export-csv`.
- Inchangés : 4,87 kWh/bûche, modèle 2023-24, parts de 55 % / 70 %, plancher de 11 et plafond de 15.
- À revoir : le besoin et la référence par grand froid (au-delà de 21 DJ), l'intercept du matin (eau chaude et déjeuner
  compris ; la pente seule donnerait ≈ 34 kWh à 30 DJ au lieu de ≈ 39), les jours d'événement dans l'efficacité mesurée
  (autres effacements possibles), puis le recalage de la mi-janvier (correctif 5).
