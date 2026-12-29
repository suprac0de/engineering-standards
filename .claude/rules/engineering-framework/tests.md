---
paths:
  - "**/src/test/**"
  - "**/*.spec.ts"
  - "**/*.test.ts"
  - "**/e2e/**"
---

# Tests

Rule du framework `engineering-standards`, chargée pour les sources de test.

- Définir et écrire les tests avec la skill `test-engineer`. Pour une tâche `small`, elle est facultative
  (`engstd route` le dit) : appliquer alors au moins les points ci-dessous, et le compte rendu le signale.
- Tester un comportement observable, avec des assertions ; tests déterministes et isolés (`TST-QUAL-001`).
- Ne pas désactiver un test (`@Disabled`, `xit`, `skip`) ni relâcher une assertion pour obtenir un build vert : un
  échec se comprend avant de se corriger.
- Couvrir les cas négatifs et limites (`TST-NEG-001`), les refus d'autorisation (`TST-AUTHZ-001`) et, pour chaque
  correction, la non-régression (`TST-REG-001`).
- Données de test fictives et reconnaissables : ni donnée réelle, ni secret.
- Un test écrit mais non exécuté n'est pas un test réussi : rapporter les tests réellement exécutés.
