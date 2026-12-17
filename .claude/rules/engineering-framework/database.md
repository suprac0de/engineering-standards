---
paths:
  - "**/db/migration/**"
  - "**/db/changelog/**"
  - "**/*.sql"
---

# Migrations et schéma de base de données

Rule du framework `engineering-standards`, chargée pour les migrations et les scripts SQL.

- Concevoir le changement avec la skill `database-engineer`.
- Ne jamais modifier une migration déjà appliquée ou partagée : en ajouter une nouvelle.
- Toute migration destructive (suppression de table ou de colonne, perte de données) exige l'accord explicite de
  l'utilisateur ; préférer des étapes successives compatibles avec la version précédente de l'application.
- Préparer le retour arrière (`REL-ROLLBACK-001`) et tester la migration (`TST-MIG-001`).
- Requêtes paramétrées seulement (`SEC-INJ-001`) ; accès et index pensés pour le volume réel (`PERF-DB-001`).
- Aucune donnée de production dans un script de migration.
