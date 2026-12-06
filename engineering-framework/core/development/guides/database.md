# Guide — Base de données et migrations

Méthode de la skill `database-engineer`. Objectif : un modèle de données correct, protégé par des contraintes, et des
migrations sûres à déployer. Les précisions propres à un outil (JPA, Hibernate, Flyway, Liquibase) sont dans le guide
de persistance du pack technologique.

## Démarche
1. **Relever l'existant** — SGBD et version, outil de migration, conventions de nommage, migrations appliquées,
   entités, index, volume des tables touchées, module propriétaire des données (`ARC-DATA-001`).
2. **Modéliser** — types exacts (montants en décimal exact, `CQ-MONEY-001` ; dates avec fuseau défini), nullabilité
   reflétant le métier, valeurs par défaut sûres.
3. **Protéger les invariants en base** — clés primaires et étrangères, unicité, contraintes de vérification ; un
   invariant concurrent (« un seul X actif ») se garantit par une contrainte ou un verrou, pas par une vérification
   applicative seule (`REL-IDEMP-001`).
4. **Indexer selon les requêtes** — index pour les filtres, jointures et tris réellement utilisés ; coût en écriture
   et en espace ; vérifier le plan d'exécution des requêtes critiques (`PERF-DB-001`).
5. **Transactions** — frontières dans la couche application, aussi courtes que possible, sans appel réseau à
   l'intérieur ; niveau d'isolement décidé si la concurrence l'exige.
6. **Requêtes** — toujours paramétrées (`SEC-INJ-001`) ; résultats bornés (pagination) ; pas de N+1 (`PERF-DB-001`).
7. **Données sensibles** — classification (`SEC-DATA-002`), minimisation, chiffrement si la politique du projet
   l'exige ; jamais de données réelles dans les migrations, jeux d'essai ou tests.
8. **Écrire la migration** — un nouveau fichier par changement ; jamais modifier une migration déjà appliquée ;
   migration de données séparée de la migration de schéma quand c'est possible.
9. **Planifier le déploiement** — compatibilité avec la version précédente de l'application (étendre, migrer,
   contracter en plusieurs versions) ; verrous et durée sur le volume réel ; retour arrière (`REL-ROLLBACK-001`).
10. **Tester** — migration sur base vierge et sur base existante représentative ; tests de persistance sur le vrai SGBD
    ou un équivalent fidèle (conteneur) plutôt qu'une base en mémoire différente (`TST-MIG-001`, `TST-INT-001`).

## Changements destructifs
Suppression de colonne ou de table, réduction de type, suppression ou réécriture de données : accord explicite avant
écriture, sauvegarde et restauration testées (`REL-BACKUP-001`), étape de contraction déployée après que plus aucune
version de l'application n'utilise l'ancien schéma.

## Sortie
```text
Changement : <tables, colonnes, contraintes, index>
Invariants protégés en base : …
Requêtes concernées et index : …
Migration : <fichier> — destructive : oui/non — compatible version précédente : oui/non
Déploiement : <étapes, durée estimée, verrous> — Retour arrière : …
Tests : <migration, persistance>
```

## Contrôles liés
`ARC-DATA-001`, `CQ-MONEY-001`, `REL-IDEMP-001`, `PERF-DB-001`, `SEC-INJ-001`, `SEC-DATA-002`, `TST-MIG-001`,
`TST-INT-001`, `REL-ROLLBACK-001`, `REL-BACKUP-001`, `DOC-OPS-001`, `MODMONO-DATA-001` et `MSVC-DATA-001` (profils).
