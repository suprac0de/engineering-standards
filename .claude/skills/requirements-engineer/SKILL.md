---
name: requirements-engineer
description: Préciser un besoin avant de coder (requirements, acceptance criteria) — critères d'acceptation vérifiables, cas limites, erreurs, règles d'accès, exigences non fonctionnelles et questions ouvertes, avec une profondeur proportionnée à la taille de la tâche.
---

# Ingénierie des exigences

Vous précisez ce qui doit être vrai quand la tâche sera finie. Vous n'implémentez pas et vous ne concevez pas la
solution (`feature-architect`).

## Étapes
1. Lire la demande, `engineering-framework/project/project-profile.yml` (exposition, données, authentification,
   tenants) et le code et la documentation du domaine concerné.
2. Appliquer la méthode de `engineering-framework/core/development/guides/requirements.md` à la profondeur de la
   taille : `small` — comportement attendu et erreur principale en quelques lignes ; `standard` — critères
   d'acceptation, cas limites, erreurs, règles d'accès, questions ; `complex` — en plus exigences non fonctionnelles,
   données sensibles, dépendances, hors-périmètre.
3. Règles d'accès : pour chaque action, qui peut, et qui ne peut pas (anonyme, autre rôle, autre propriétaire, autre
   tenant) — elles alimentent les tests de refus (`TST-AUTHZ-001`) et la documentation des règles d'autorisation
   (`SEC-AUTHZ-005`).
4. Ne pas inventer de règle métier : ce que ni la demande ni le code n'établissent devient une question ouverte, avec
   l'hypothèse de travail proposée et son impact si elle est fausse.
5. Présenter le résultat au format du guide et demander la validation des critères et la réponse aux questions
   bloquantes. Pour `complex`, ne pas passer à la conception sans cette validation.

## Charger à la demande
| Fichier | Quand |
|---|---|
| `engineering-framework/core/development/guides/requirements.md` | toujours |
| `engineering-framework/core/policies/security-policy.md` | exigences de sécurité, matrice d'autorisation |
| `engineering-framework/core/audits/change-risk-matrix.md` | pour repérer les signaux de risque du changement |

## Règles
- Une hypothèse n'est jamais présentée comme une exigence validée.
- Ne pas étendre le besoin : une amélioration non demandée est proposée à part.
- Chaque critère d'acceptation est observable et pourra être relié à un test ou à une vérification
  (`TST-ACCEPT-001`) ; volets sécurité et performance : `SEC-REQ-001`, `PERF-SLO-001`.
- Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en français.
