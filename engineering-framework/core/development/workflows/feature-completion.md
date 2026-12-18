# Workflow — Vérification de fin de tâche

Type `completion` de la table de routage ; dernière étape des autres workflows à partir de la taille `standard`.
Tailles, notation des étapes et règles communes : [README.md](README.md).

## Déclenchement
Avant de déclarer une tâche de développement terminée, ou sur demande (« est-ce terminé ? », « prépare le compte
rendu »). Ce n'est pas un audit : il vérifie que les preuves existent, il ne juge pas la conformité.

## Informations nécessaires
- La classification et le workflow suivi (sortie de `engstd route` si disponible).
- Les critères d'acceptation et les décisions prises en cours de route.
- Le diff complet par rapport à la base, y compris les fichiers non suivis.
- Les commandes de vérification du projet.

## Étapes
1. `[tous]` **Rassembler** — `git status`, diff complet par rapport à la base, fichiers ajoutés non suivis.
2. `[tous]` **Relire le diff** — changements involontaires, code de débogage, code commenté, TODO non suivis
   (`CQ-DEAD-001`), secrets ou données réelles (`SEC-SECRET-001`), fichiers générés ajoutés par erreur.
3. `[small+]` **Relier les critères d'acceptation** — chacun à un test ou à une vérification nommée ; les critères non
   couverts sont listés (`TST-ACCEPT-001`).
4. `[tous]` **Exécuter les vérifications** — ciblées, puis build, lint et tests du projet, puis `engstd gate` si
   Python est disponible. Ce qui n'est pas exécuté est `NOT_RUN`.
5. `[small+]` **Contrôler les conditions de sortie** — celles du workflow suivi, une par une.
6. `[small+]` **Contrôler les challenges** — angles retenus par le routage passés ou non (avec la raison) ; toute
   observation `critical` ou `high` de confiance `high` traitée ou acceptée explicitement par l'utilisateur, sinon
   l'état ne peut pas être `READY_FOR_REVIEW`.
7. `[small+]` **Décrire les impacts** — base de données, configuration, déploiement, API, dépendances.
8. `[standard+]` **Lister les audits recommandés** — `engstd route` et `core/audits/change-risk-matrix.md` ; ils sont
   réalisés par quelqu'un d'autre que l'auteur (`DSO-REVIEW-001`).
9. `[tous]` **Rédiger le compte rendu** — `core/templates/delivery-report.md`, avec l'état justifié.
10. `[small+]` **Rendre la trace consultable** — critères et décisions validés, synthèse des audits et findings restés
    ouverts repris dans un texte prêt à coller dans la pull request : `audits/` est ignoré par Git par défaut. N'y
    mettre ni secret ni donnée réelle.

## Skills sollicitées
| Taille | Skills |
|---|---|
| toutes | `feature-completion` |

## Validations
- Chaque vérification rapportée comme exécutée l'a été dans la session, avec sa commande exacte et son résultat.
- L'état choisi découle des conditions de sortie, pas d'une appréciation.

## Livrables
- Compte rendu de livraison ; à partir de `small`, texte pour la pull request (décisions, vérifications, findings
  ouverts).

## Conditions de sortie
- `READY_FOR_REVIEW` : conditions de sortie du workflow remplies et prouvées.
- `INCOMPLETE` : au moins une condition non remplie ; manques listés.
- `BLOCKED` : décision humaine ou prérequis manquant ; question posée.

## Intervention humaine
- Revue indépendante, audits recommandés et décision de fusion : humains ou agents distincts de l'auteur.
