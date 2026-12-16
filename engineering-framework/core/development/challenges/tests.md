# Angle — Tests

Questionne la capacité des tests à détecter une régression du changement. Règles communes et format des
observations : [README.md](README.md). Méthode de test : `core/development/guides/testing.md`. Pour une stratégie de
test à revoir dans son ensemble, recommander `testing-audit` en fin de tâche.

## Questions
1. **Comportements non testés** — chaque critère d'acceptation et chaque branche modifiée ont-ils un test qui
   échouerait sans le changement ?
2. **Scénarios négatifs** — entrées invalides, erreurs des dépendances, refus d'accès (anonyme, mauvais rôle, mauvais
   propriétaire, autre tenant).
3. **Cas limites** — bornes, valeurs vides et maximales, doublons, dates et fuseaux, accès concurrents.
4. **Tests manquants** — intégration de la persistance, de la sécurité et de la configuration, migrations, parcours
   critiques de bout en bout, test de non-régression d'une correction.
5. **Qualité des assertions** — tests sans assertion, assertions trop larges, vérification des seuls appels de mocks,
   instantanés acceptés sans relecture, tests qui dépendent du temps, du hasard ou de l'ordre d'exécution.
6. **Tests redondants** — même cas testé à plusieurs niveaux sans valeur ajoutée, tests lents qui répètent des tests
   unitaires.

## Preuves à examiner
- Le diff du code et celui des tests, côte à côte ; les critères d'acceptation.
- Les résultats des tests exécutés dans la session (seuls ceux-là comptent comme exécutés) ; le rapport de
  couverture s'il existe.
- Les tests supprimés, désactivés ou modifiés par le changement.

## Contrôles liés
| Question | Contrôles |
|---|---|
| 1 | `TST-ACCEPT-001`, `TST-UNIT-001`, `TST-COV-001` |
| 2 | `TST-NEG-001`, `TST-AUTHZ-001` |
| 3 | `TST-NEG-001` |
| 4 | `TST-INT-001`, `TST-MIG-001`, `TST-E2E-001`, `TST-REG-001` |
| 5, 6 | `TST-QUAL-001` |

## Sévérité indicative
- `critical` : test supprimé, désactivé ou affaibli pour obtenir un build vert ; correctif de sécurité sans test qui
  le prouve.
- `high` : ressource protégée sans test de refus ; critère d'acceptation sans aucun test ; correction sans test de
  non-régression ; migration non testée.
- `medium` : cas limites ou erreurs non couverts ; assertions trop faibles pour détecter une régression.
- `low` : test redondant, nommage peu clair.

## Ne pas signaler
- Un taux de couverture en soi : nommer le comportement non testé, pas le pourcentage.
- Une préférence de style ou d'outil de test différente de celle du projet.
- L'absence de test sur du code trivial sans logique (accesseur, configuration déclarative déjà vérifiée au
  démarrage).
