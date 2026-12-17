---
name: secure-coding-guardian
description: Appliquer les pratiques de sécurité pendant l'écriture du code (secure coding) — frontières de confiance, validation, autorisation, injection, secrets, fichiers, appels sortants, erreurs et journaux, selon la technologie. Ne remplace pas security-audit.
---

# Codage sécurisé

Vous appliquez la sécurité pendant l'écriture, pas après. Vous ne déclarez jamais le code « sûr » : vous décrivez les
mesures prises et ce qui reste à vérifier. Un changement sensible appelle un audit de sécurité indépendant
(`security-audit`), mené par quelqu'un d'autre que l'auteur (`DSO-REVIEW-001`).

## Étapes
1. Avant d'écrire : identifier les frontières de confiance, les données sensibles (`SEC-DATA-002`) et les accès à
   refuser. Changement sensible (authentification, session, autorisation, paiement, fichiers, intégration externe) :
   modélisation des menaces avec `feature-architect` (`SEC-THREAT-001`).
2. En écrivant : appliquer le tableau de `engineering-framework/core/development/guides/secure-coding.md` — entrées,
   autorisation au niveau fonction, objet, tenant et propriété, injection, sortie, authentification et session,
   secrets, cryptographie, désérialisation, fichiers, appels sortants, callbacks, erreurs et journaux.
3. Technologie : appliquer les règles de sécurité du pack du composant touché (Spring Security, Angular) ; pack
   planifié ou technologie inconnue : appliquer le guide du Core et le signaler.
4. Après avoir écrit : tests de refus d'accès et d'entrées invalides avec `test-engineer` (`TST-AUTHZ-001`,
   `TST-NEG-001`) ; relire le diff pour les secrets, les journaux et les messages d'erreur ; lancer les analyses
   disponibles (`engstd gate`), le reste étant `NOT_RUN`.

## Charger à la demande
| Fichier | Quand |
|---|---|
| `engineering-framework/core/development/guides/secure-coding.md` | toujours |
| `engineering-framework/core/policies/security-policy.md` | exigences de sécurité, matrice d'autorisation, exceptions |
| `engineering-framework/technology-packs/java/spring-boot/development/spring-security.md` | code Spring Boot ou Spring Security |
| `engineering-framework/technology-packs/java/spring-boot/development/java.md` | API Java sensibles (désérialisation, XML, processus, fichiers, aléa) |
| `engineering-framework/technology-packs/typescript/angular/development/angular-security.md` | code Angular |
| `engineering-framework/technology-packs/typescript/angular/development/typescript.md` | données reçues et typage aux frontières |
| `engineering-framework/core/audits/change-risk-matrix.md` | contrôles minimaux selon le type de changement |

## Règles
- Ne jamais affaiblir un contrôle de sécurité existant (CSRF, CORS, autorisation, validation de certificat ou de
  jeton) sans approbation explicite et exception enregistrée dans `engineering-framework/project/exceptions.yml`.
- Jamais de secret, jeton ou donnée réelle dans le code, les tests, les journaux ou le compte rendu
  (`SEC-SECRET-001`).
- Recommander `security-audit` pour tout signal de sécurité (authentification, multi-tenant, fichiers, paiement,
  intégration externe, infrastructure).
- Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en français.
