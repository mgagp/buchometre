# Plan de feu aligné sur la conduite de l'hiver de référence

- **Date :** 2026-12-06
- **Statut :** Acceptée (Marc approuve la proposition le 6 déc.). Le seuil de −15 °C est un repère raisonnable mais
  arbitraire, pas une observation : paramètre ajustable (« Hypothèse »), à préciser avec les kWh horaires.
- **Source :** échange avec Marc du 6 déc. 2026 ; méthode de chauffe de l'hiver de référence (page Méthode,
  `#chauffe-reference`).

## Contexte
Marc a décrit sa conduite du feu pendant l'hiver de référence (2023-24), dont viennent les 4,9 kWh évités par bûche :
allumage vers 6 h, 45 à 60 min avant la température optimale, première charge de 3 à 5 bûches, recharge quand il reste
des braises ardentes, arrêt vers 18 h–19 h, jusque vers 21 h par grand froid. Le plan de feu du 2026-11-26 s'en écartait :
montée supposée de 90 min, charges égales, dernière charge vers 19 h, chauffe tardive (vers 21 h 30) dès une nuit à −10 °C.
Ce dernier seuil aurait prolongé le feu 34 à 72 jours par hiver de novembre à mars (2023-24 à 2025-26), contre 9 à 43
avec un minimum à −15 °C.

## Options
- A : garder le plan du 2026-11-26.
- B : aligner le plan sur la conduite de l'hiver de référence, avec un seuil de −15 °C sur le minimum prévu (nuit ou matin).
- C : aligner le plan, avec un seuil sur la moyenne du jour à −15 °C.

## Pour et contre
- A : rien à changer, mais un plan qui ne ressemble pas à la conduite qui a produit le coefficient.
- B : le plan décrit ce que Marc fait ; le minimum (nuit ou matin) se lit dans la prévision. Le seuil reste arbitraire.
- C : très rare (0 à 15 jours par hiver) ; la chauffe tardive ne jouerait presque jamais.

## Décision
B. Montée de 60 min ; première charge de 4 bûches (3 à 5), puis 1 à 2 par recharge, ≈ toutes les 2 h ; dernière charge vers
18 h ; chauffe tardive (dernière charge vers 20 h 30, feu jusque vers 21 h) seulement si le minimum prévu, nuit ou matin,
est ≤ −15 °C. Un jour d'événement, le feu est entretenu jusqu'à la fin de la fenêtre (inchangé).

## Conséquences
- `PLAN` et `plan_feu` (`outils/calculs/recommandation.py`) changent ; la phrase `plan_feu.moment` de
  `data/recommandation.json` garde son format (le champ `nuit_froide` signale désormais la chauffe tardive).
- Ne change ni la décision, ni le nombre de bûches, ni l'hypothèse de couverture de la fenêtre (sujet d'une décision à part).
- Remplace les heures du plan de feu de `2026-11-26-journee-complete-feu-continu` ; le reste de cette décision tient.
- À préciser avec les kWh horaires : le seuil de −15 °C et l'intervalle réel des recharges.
