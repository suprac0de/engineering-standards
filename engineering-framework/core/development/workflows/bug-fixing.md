# Workflow — Correction d'anomalie

Type `bug-fix` de la table de routage. Tailles, notation des étapes et règles communes : [README.md](README.md).

## Déclenchement
Un comportement observé diffère du comportement attendu : anomalie signalée, test en échec, incident. Pas pour : une
vulnérabilité ([security-fix.md](security-fix.md)), une lenteur ([performance-optimization.md](performance-optimization.md)),
un finding d'un rapport d'audit du framework (skill `remediate-findings`).

## Informations nécessaires
- Comportement attendu et comportement observé, étapes de reproduction, version ou commit concerné.
- Journaux ou messages d'erreur utiles, sans secret ni donnée personnelle réelle.
- Le code en cause, ses tests et les commandes de test du projet.

## Étapes
1. `[small+]` **Reproduire** — localement ou par un test, avec des données fictives. Sans reproduction, le dire :
   toute cause proposée reste une hypothèse, et la corriger « à l'aveugle » se décide avec l'utilisateur.
2. `[small+]` **Écrire le test de non-régression** — il échoue avant la correction (`TST-REG-001`, `test-engineer`).
   S'il est impossible (dépendance à un environnement, condition de course), le justifier et décrire la vérification
   de remplacement.
3. `[small+]` **Trouver la cause racine** — pas seulement le symptôme. Chercher le même motif ailleurs : le signaler,
   ne pas le corriger hors périmètre sans accord.
4. `[complex]` **Choisir la correction** — si la cause est structurelle ou touche plusieurs composants, comparer les
   options et leurs risques (`feature-architect`). Données déjà corrompues : proposer une réparation, ne pas
   l'exécuter sans accord.
5. `[small+]` **Corriger** — plus petit changement qui traite la cause, avec la skill technologique du composant.
6. `[small+]` **Vérifier** — le test de non-régression passe, les autres tests aussi ; relire le diff complet.
7. `[small+]` **Challenger** — appliquer avec `engineering-challenge` les angles retenus par le routage, sur le
   diff ; pour `complex`, aussi sur la conception avant d'implémenter. Traiter, ou faire accepter explicitement par
   l'utilisateur, toute observation `critical` ou `high` de confiance `high` ; aucun angle retenu : étape sans
   objet.
8. `[small+]` **Clore** — compte rendu (cause, correction, test) ; à partir de `standard`, avec `feature-completion`.

## Skills sollicitées
| Taille | Skills |
|---|---|
| `small` | `test-engineer` |
| `standard` | `test-engineer`, `feature-completion` |
| `complex` | `feature-architect`, `test-engineer`, `feature-completion` |

Plus la skill technologique du composant touché et les skills des signaux. Audit recommandé à partir de `standard` :
`code-review`.

Angles de challenge (`engineering-challenge`) : `complex` : `tests`. S'y ajoutent ceux des signaux.

## Validations
- Le test de non-régression échouait avant la correction et passe après (ou la vérification de remplacement est
  décrite et exécutée).
- Tests existants verts ; aucun test modifié pour s'adapter au défaut.
- Cause racine expliquée ; occurrences similaires signalées.

## Livrables
- Correction, test de non-régression, compte rendu.

## Conditions de sortie
`READY_FOR_REVIEW` si l'anomalie est reproduite, corrigée et couverte par un test qui passe. Non reproduite :
`INCOMPLETE` ou `BLOCKED`, avec les hypothèses et ce qui manque pour conclure.

## Intervention humaine
- Réparation de données existantes, correction qui change un contrat ou un comportement attendu par d'autres.
- Cause de nature sécuritaire : passer au workflow [security-fix.md](security-fix.md) et le signaler.
