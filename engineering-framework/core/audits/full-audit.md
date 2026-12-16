# Audit complet de l'état du projet

Règles communes et commandes : [README.md](README.md). Périmètre du moteur : tous les contrôles applicables
(`engstd report --kind full-audit`, `--maturity` pour ajouter le score).

L'audit complet porte sur **l'état actuel du dépôt**, pas sur un changement. Il couvre les parties qui existent
réellement : backend, frontend ou les deux, selon la détection (`engstd detect`). Une partie absente n'est pas
« conforme » : ses contrôles sont non applicables, avec la justification de la détection.

## Déroulé
1. Contexte : `engstd profile check`, `engstd detect`, `engstd controls --explain`.
2. Preuves automatisées : `engstd gate`.
3. Examen manuel domaine par domaine, en appliquant les procédures :
   [security-audit.md](security-audit.md), [architecture-review.md](architecture-review.md),
   [testing-audit.md](testing-audit.md), [performance-audit.md](performance-audit.md), puis les contrôles de
   qualité de code, fiabilité, observabilité, documentation et maintenabilité (`engstd controls --domain <domaine>`).
4. Un seul fichier d'évaluations et un seul fichier de findings pour l'ensemble (ou un par domaine, passés avec des
   `--evaluations` et `--findings` répétés).
5. Rapport consolidé : `engstd report --kind full-audit --gate-result … --evaluations … --findings … --scope "…"`.
   Les rapports sont écrits dans `audits/<AAAA-MM-JJ-HHMM>-full-audit/` et ne sont jamais écrasés.

Sur un projet important, l'examen manuel porte sur un échantillon : le décrire précisément dans `--scope` et dans les
limites de la synthèse. Les contrôles non examinés restent `NOT_RUN`.
