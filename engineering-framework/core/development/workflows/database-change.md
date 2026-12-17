# Workflow — Changement de schéma ou de données

Type `database` de la table de routage (taille minimale `small`). Tailles, notation des étapes et règles communes :
[README.md](README.md).

## Déclenchement
Ajouter ou modifier une table, une colonne, une contrainte, un index ; migrer des données ; changer une requête
structurante.

## Informations nécessaires
- SGBD et version, outil de migration du projet (Flyway, Liquibase…), conventions de nommage.
- Migrations déjà appliquées (jamais modifiées), volume des tables touchées, fenêtres de déploiement.
- Module ou service propriétaire des données (`ARC-DATA-001`), sensibilité des données (`SEC-DATA-002`).
- Sauvegarde et restauration disponibles pour les migrations à risque (`REL-BACKUP-001`).

## Étapes
1. `[small+]` **Comprendre l'existant** — schéma, migrations, entités, requêtes et index en place.
2. `[small+]` **Concevoir le changement** — types, nullabilité, valeurs par défaut, contraintes, index, intégrité
   (`database-engineer`).
3. `[standard+]` **Planifier le déploiement** — compatibilité avec la version précédente de l'application (étendre
   puis contracter), verrous et durée sur le volume réel, retour arrière (`REL-ROLLBACK-001`).
4. `[complex]` **Concevoir l'ensemble** — propriété des données entre modules ou services, ADR (`feature-architect`).
5. `[small+]` **Écrire la migration** — nouveau fichier, jamais une migration appliquée modifiée ; données sensibles
   protégées.
6. `[small+]` **Tester** — migration sur base vierge et sur une base représentative, tests de persistance
   (`test-engineer`, `TST-MIG-001`, `TST-INT-001`).
7. `[small+]` **Vérifier** — build et tests du projet.
8. `[small+]` **Challenger** — appliquer avec `engineering-challenge` les angles retenus par le routage, sur le
   diff ; pour `complex`, aussi sur la conception avant d'implémenter. Traiter, ou faire accepter explicitement par
   l'utilisateur, toute observation `critical` ou `high` de confiance `high` ; aucun angle retenu : étape sans
   objet.
9. `[standard+]` **Documenter** — ordre de déploiement, durée estimée, retour arrière (`documentation-engineer`,
   `DOC-OPS-001`).
10. `[small+]` **Clore** — compte rendu avec l'impact sur la base ; à partir de `standard`, avec `feature-completion`.

## Skills sollicitées
| Taille | Skills |
|---|---|
| `small` | `database-engineer`, `test-engineer` |
| `standard` | `database-engineer`, `test-engineer`, `documentation-engineer`, `feature-completion` |
| `complex` | `feature-architect`, `database-engineer`, `test-engineer`, `documentation-engineer`, `feature-completion` |

Plus la skill technologique (guide de persistance du pack). Audits recommandés : `code-review` ;
`architecture-review` pour `complex` et pour toute migration (matrice de risque des changements).

Angles de challenge (`engineering-challenge`) : `standard` : `performance` ; `complex` : `architecture`, `performance`.
S'y ajoutent ceux des signaux.

## Validations
- Migration exécutée avec succès sur une base de test ; tests de persistance verts.
- Compatibilité avec la version précédente de l'application, ou fenêtre d'arrêt décidée.
- Retour arrière décrit ; pour une migration destructive, restauration testée.

## Livrables
- Fichier de migration, code et tests, documentation de déploiement, compte rendu.

## Conditions de sortie
`READY_FOR_REVIEW` si la migration est testée, son retour arrière décrit et son impact documenté. Migration
destructive sans accord : `BLOCKED`.

## Intervention humaine
- Toute migration destructive (suppression de colonne ou de table, réduction de type, suppression de données) :
  accord explicite avant écriture, plan de restauration validé.
- Exécution sur un environnement partagé : jamais par l'agent sans accord.
