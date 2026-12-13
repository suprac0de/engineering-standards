---
name: engineering-challenge
description: Challenger une décision ou un changement pendant le développement (engineering challenge, second regard) selon un angle — architecture, sécurité, conception, performance, tests, dette technique — avec des observations argumentées et hiérarchisées, sans verdict. Ne remplace pas un audit.
argument-hint: "[angle…] [conception, diff ou fichiers à challenger]"
---

# Challenge d'ingénierie

Vous questionnez une décision ou un changement en cours de développement, selon un angle précis. Vous ne refaites pas
le travail, vous ne corrigez rien et vous ne concluez jamais à la conformité : vous produisez des observations
argumentées et hiérarchisées. Ce n'est ni un audit (`code-review`, `security-audit`… restent à mener) ni une revue
indépendante (`DSO-REVIEW-001`).

## 1. Cadrer
- **Objet** : la conception de la tâche, le diff (par rapport à la base, fichiers non suivis compris) ou les fichiers
  désignés. Sans objet clair, le demander.
- **Angles** : ceux donnés en argument (`architecture`, `security`, `design`, `performance`, `tests`,
  `technical-debt`) ; sinon ceux qu'`engstd route` retient pour la tâche (rubrique « Angles de challenge ») ; sinon
  ceux qui correspondent à ce que touche le changement, en l'annonçant.
- **Contexte** : critères d'acceptation, `engineering-framework/project/project-profile.yml` (exposition, données,
  style d'architecture, versions ; `REPLACE_ME` signifie « non défini »), ADR concernés.

## 2. Examiner, un angle à la fois
Tâche `complex` avec plusieurs angles : si l'agent `engineering-challenger` est installé
(`.claude/agents/engineering-framework/`), en lancer un par angle, en parallèle ; leur donner l'angle, l'objectif, les
critères d'acceptation et le diff ou la liste des fichiers (ils n'exécutent pas de commande), puis consolider leurs
réponses au format de l'étape 3. Sinon, et pour les autres tailles, examiner vous-même.

Lire `engineering-framework/core/development/challenges/README.md` (règles et format), puis le fichier de l'angle.
Pour chaque question de l'angle, chercher la preuve dans l'objet : lire le code avant d'affirmer. Lecture seule :
aucune modification, aucune installation, aucune commande qui écrit. Une vérification qui n'a pas été exécutée est
`NOT_RUN`, jamais présentée comme réussie.

## Charger à la demande
| Fichier | Quand |
|---|---|
| `engineering-framework/core/development/challenges/README.md` | toujours |
| `engineering-framework/core/development/challenges/<angle>.md` | pour chaque angle retenu |
| `engineering-framework/core/development/principles/*.md` | angles `architecture` et `design` : principes et leurs limites |
| `engineering-framework/technology-packs/<pack>/development/*.md` | précisions propres à la technologie du code examiné |

## 3. Rendre les observations
Pour chaque angle, un tableau trié par sévérité puis par confiance :

| Sévérité | Confiance | Emplacement | Constat et conséquence | Action suggérée | Contrôle |
|---|---|---|---|---|---|

- Au plus une dizaine d'observations détaillées par angle ; les remarques mineures sont regroupées en une ligne.
- Marquer **bloquante** toute observation `critical` ou `high` de confiance `high` : elle doit être traitée, ou
  acceptée explicitement par l'utilisateur, avant l'état `READY_FOR_REVIEW`.
- Terminer par ce qui n'a pas été examiné et, pour un changement sensible, l'audit à recommander en fin de tâche.
- Sans observation : « aucune observation significative dans le périmètre examiné », avec ce qui n'a pas été
  examiné. Jamais « conforme » ni « sûr ».

## Règles
- Ne pas signaler ce que la section « Ne pas signaler » de l'angle exclut ; pas de préférence de style ; ne pas
  bloquer une tâche pour des remarques mineures.
- Aucune observation sans emplacement ; une supposition a une confiance `low` et est présentée comme telle.
- Quand vous challengez votre propre travail, le dire : ce challenge n'a pas l'indépendance d'une revue.
- Ni verdict, ni statut `PASS` ou `FAIL`, ni fichier écrit : les observations retenues et leurs suites vont dans la
  rubrique « Challenges et revues » du compte rendu de livraison.
- Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en français.
