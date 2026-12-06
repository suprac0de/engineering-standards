# Guide — Stratégie et écriture des tests

Méthode de la skill `test-engineer`. Objectif : des tests qui prouvent le comportement attendu, échouent quand il est
cassé et restent fiables. Politique de référence : section « Tests » de `core/policies/quality-policy.md` ;
précisions technologiques : guides de tests des packs.

## Choisir les niveaux
| Ce qui change | Niveau | Contrôles |
|---|---|---|
| Règle métier, calcul, validation | unitaire, sans infrastructure | `TST-UNIT-001` |
| Requête, mapping, transaction, migration | intégration sur le vrai SGBD ou un équivalent fidèle | `TST-INT-001`, `TST-MIG-001` |
| Configuration de sécurité, filtre, sérialisation | intégration avec le contexte du framework | `TST-INT-001` |
| Endpoint, contrat, codes d'erreur | test d'API | `TST-NEG-001`, `DOC-API-001` |
| Accès protégé | matrice de refus : anonyme, mauvais rôle, mauvais propriétaire, autre tenant | `TST-AUTHZ-001` |
| Parcours utilisateur critique | bout en bout, peu nombreux | `TST-E2E-001` |
| Correction d'anomalie | test de non-régression qui échouait avant | `TST-REG-001` |

Le niveau le plus bas qui prouve le comportement est préféré ; un test de bout en bout ne remplace pas les tests
d'autorisation au niveau API.

## Écrire un test
1. **Partir des critères d'acceptation** — un ou plusieurs tests par critère ; le nom du test dit le comportement.
2. **Cas négatifs et limites** — entrées invalides, absentes, maximales ; erreurs des dépendances ; refus d'accès ;
   concurrence quand un invariant en dépend (`TST-NEG-001`).
3. **Assertions significatives** — sur le résultat observable (réponse, état persisté, événement émis), pas sur
   l'appel d'une méthode interne ; vérifier aussi ce qui ne doit pas arriver (aucune écriture après un refus).
4. **Déterminisme** — temps, aléa, ordre et réseau contrôlés ; pas d'attente fixe ; données isolées par test
   (`TST-QUAL-001`).
5. **Données de test** — fictives, minimales, construites dans le test ou par des fabriques ; jamais de données
   réelles ni de secrets réels (`SEC-SECRET-001`).
6. **Simulacres** — aux frontières externes (réseau, horloge, service tiers), pas pour le code testé lui-même.
7. **Vérifier que le test peut échouer** — l'exécuter avant la correction (non-régression) ou casser temporairement
   l'assertion ; un test qui ne peut pas échouer ne prouve rien.

## Exécuter et rapporter
- Lancer d'abord les tests ciblés, puis la suite du module, puis la suite complète si possible.
- Rapporter les commandes exactes, le nombre de tests exécutés, réussis, en échec et ignorés.
- Un test ignoré ou non exécuté est `NOT_RUN`, avec sa raison.

## Interdits
- Supprimer, désactiver, ignorer ou affaiblir un test en échec pour obtenir un build vert.
- Modifier l'assertion d'un test existant pour l'aligner sur un comportement nouveau sans que ce changement soit
  demandé et signalé.
- Viser un pourcentage de couverture au lieu des chemins critiques (`TST-COV-001`).

## Contrôles liés
`TST-UNIT-001`, `TST-INT-001`, `TST-NEG-001`, `TST-AUTHZ-001`, `TST-E2E-001`, `TST-REG-001`, `TST-MIG-001`,
`TST-QUAL-001`, `TST-COV-001`, `SPRING-TEST-001` (pack Spring Boot).
