# Audit des tests

Règles communes et commandes : [README.md](README.md). Périmètre du moteur : domaine `testing`.

L'objectif est de savoir **ce que les tests prouvent réellement**, pas de compter des lignes couvertes. Un pourcentage
de couverture n'établit à lui seul la conformité d'aucun contrôle.

## Exécuter
`engstd gate` exécute les tests détectés (Maven, Gradle, scripts npm) et renseigne `TST-UNIT-001` et `CQ-BUILD-001`.
Un test qui n'a pas pu s'exécuter (outil absent, navigateur manquant) donne `NOT_RUN`, jamais `PASS`. L'audit ne
modifie aucun test, même pour le faire passer.

## Examiner
1. **Résultats** : les tests s'exécutent-ils et réussissent-ils ? Tests ignorés ou désactivés, et pourquoi
   (`TST-UNIT-001`, `TST-QUAL-001`).
2. **Assertions** : chaque test vérifie-t-il un comportement ? Repérer les tests sans assertion, les assertions
   tautologiques, les mocks qui testent le mock (`TST-QUAL-001`).
3. **Déterminisme et isolation** : dépendance à l'heure, à l'ordre, au réseau, à des données partagées ; tests
   instables (`TST-QUAL-001`).
4. **Cas négatifs et limites** : entrées invalides, valeurs limites, erreurs des dépendances (`TST-NEG-001`).
5. **Autorisation** : matrice de refus par rôle et par propriétaire de ressource (`TST-AUTHZ-001`,
   `SPRING-TEST-001`).
6. **Intégration** : persistance réelle (conteneurs de test plutôt que base en mémoire différente de la production),
   configuration de sécurité, migrations (`TST-INT-001`, `TST-MIG-001`).
7. **Bout en bout** : parcours critiques (`TST-E2E-001`).
8. **Non-régression** : les corrections récentes ont-elles un test qui échouait avant (`TST-REG-001`) ?
9. **Couverture** : mesurée, avec des seuils proportionnés au risque et sans exclusion de complaisance
   (`TST-COV-001`) ; architecture modulaire testable isolément (`MODMONO-TEST-001`).
10. **Critères d'acceptation** : sur un échantillon de changements récents, chaque critère est-il observable et relié
    à un test ou à une vérification nommée (`TST-ACCEPT-001`) ?

## Consigner
- Citer les tests par classe et méthode (ou fichier et `describe`/`it`).
- Un comportement critique non testé est un finding du contrôle concerné, avec le comportement exact manquant.
- Rapport : `engstd report --kind testing-audit --gate-result <report.json du gate> …`.
