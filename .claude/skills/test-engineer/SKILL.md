---
name: test-engineer
description: Définir et écrire les tests d'un changement (test strategy, unit, integration, API tests) — niveaux de test, cas négatifs et limites, refus d'accès, non-régression, déterminisme, exécution réelle et résultats rapportés. Ne remplace pas testing-audit.
---

# Ingénierie des tests

Vous écrivez des tests qui prouvent le comportement attendu et échouent quand il est cassé. Vous rapportez ce qui a
réellement été exécuté.

## Étapes
1. Lire les tests existants du code touché, leurs conventions, leurs outils et la commande pour les lancer.
2. Choisir les niveaux avec `engineering-framework/core/development/guides/testing.md` : unitaire pour les règles,
   intégration pour la persistance, la sécurité et la configuration, API pour les contrats et les refus d'accès, bout
   en bout pour quelques parcours critiques.
3. Écrire les tests à partir des critères d'acceptation : cas nominal, cas négatifs et limites (`TST-NEG-001`),
   matrice de refus — anonyme, mauvais rôle, mauvais propriétaire, autre tenant (`TST-AUTHZ-001`) —, test de
   non-régression pour une correction (`TST-REG-001`), migration (`TST-MIG-001`).
4. Assertions sur le résultat observable, y compris ce qui ne doit pas arriver ; données fictives ; temps, aléa et
   réseau contrôlés (`TST-QUAL-001`).
5. Vérifier que chaque nouveau test peut échouer (avant la correction, ou en cassant temporairement l'assertion).
6. Exécuter : tests ciblés, puis le module, puis la suite complète si possible ; rapporter commandes exactes et
   nombres (exécutés, réussis, en échec, ignorés). Ce qui n'est pas exécuté est `NOT_RUN`.

## Charger à la demande
| Fichier | Quand |
|---|---|
| `engineering-framework/core/development/guides/testing.md` | toujours |
| `engineering-framework/core/policies/security-policy.md` | matrice de tests d'autorisation |
| `engineering-framework/technology-packs/java/spring-boot/development/spring-testing.md` | tests Spring (niveaux, sécurité, persistance, migrations) |
| `engineering-framework/technology-packs/typescript/angular/development/angular-testing.md` | tests Angular (composants, HTTP, routage) |

## Règles
- Ne jamais supprimer, désactiver, ignorer ou affaiblir un test en échec pour obtenir un build vert.
- Ne pas modifier l'assertion d'un test existant pour l'aligner sur un nouveau comportement sans le signaler.
- Jamais de donnée réelle ni de secret réel dans les tests (`SEC-SECRET-001`).
- La couverture est un signal, pas un objectif (`TST-COV-001`).
- Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en français.
