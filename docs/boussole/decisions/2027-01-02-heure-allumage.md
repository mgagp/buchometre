# Noter l'heure réelle d'allumage du feu

- **Date :** 2027-01-02
- **Statut :** Acceptée (approuvée par Marc)
- **Source :** échange avec Marc le 2027-01-02, [issue #13](https://github.com/mgagp/buchometre/issues/13)

## Contexte
Le plan de feu prévoit un feu continu allumé vers 6 h. Le 31 décembre 2026 et le 1er janvier 2027, le feu a été allumé
vers 10 h, et Marc prévoit que l'heure de début glissera souvent. Ces écarts faussent la mesure de la couverture du
matin si l'on ne les enregistre que dans une remarque libre.

## Options
- A. Continuer à noter l'écart en remarque libre et attendre d'avoir plus de jours.
- B. Ajouter dès maintenant une colonne facultative `allumage` à la saisie quotidienne.

## Pour et contre
- A : aucun changement de format ; l'heure n'est pas exploitable automatiquement.
- B : une petite information de plus à donner les jours de feu ; les écarts se mesurent et pourront ajuster le moteur prédictif.

## Décision
Option B, demandée par Marc, parce que l'heure de début variera souvent. Il sera particulièrement rigoureux les jours
d'événement de pointe Flex D.

## Conséquences
- `data/saisie_2026-2027.csv` reçoit `allumage` après `buches` : HH:MM sur 24 h, facultative, vide si inconnue ou sans feu.
  Le 31 décembre 2026 et le 1er janvier 2027 : `10:00`.
- Une heure illisible bloque la publication ; une heure remplie avec 0 bûche est seulement signalée. L'import horaire
  écrit la colonne vide pour les nouveaux jours et conserve les heures déjà saisies.
- La routine du matin demandera l'heure d'allumage avec les bûches lorsqu'elle signalera un jour de feu à saisir,
  sans changer son format bref. Marc donnera l'heure approximative avec les bûches dans ses messages.
- Analyse horaire et recalibration de la mi-janvier : un feu allumé après 7 h est classé à part pour le bloc 6–10 h,
  et le jour reste valide pour les fenêtres suivantes (un feu allumé après 16 h est aussi écarté de 16–20 h).
  Une heure inconnue est comptée comme avant ; on ne la déduit pas.
- Le Journal affiche l'heure à côté des bûches.
- La recommandation quotidienne et le plan de feu restent inchangés ; l'utilisation de cette heure dans le moteur
  de recommandation se décidera plus tard.
