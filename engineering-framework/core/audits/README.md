# Procédures d'audit

Ces procédures décrivent **comment examiner** un projet. Les exigences elles-mêmes sont définies une seule fois, dans le
catalogue de contrôles (`core/controls/`, packs et profils d'architecture) : une procédure cite des identifiants de
contrôles, elle n'invente pas d'exigence.

| Audit | Procédure | Périmètre par défaut du moteur (`engstd report --kind`) |
|---|---|---|
| Revue de code d'un changement | [code-review.md](code-review.md) | contrôles pour lesquels une preuve est fournie |
| Audit de sécurité | [security-audit.md](security-audit.md) | domaines `security` et `devsecops` |
| Revue d'architecture | [architecture-review.md](architecture-review.md) | domaine `architecture` et contrôles du profil d'architecture |
| Audit de performance | [performance-audit.md](performance-audit.md) | domaine `performance` |
| Audit des tests | [testing-audit.md](testing-audit.md) | domaine `testing` |
| Préparation à la mise en production | [release-audit.md](release-audit.md) | tous les contrôles applicables |
| Évaluation globale du projet | [project-assessment.md](project-assessment.md) | tous les contrôles applicables, avec maturité |
| Audit complet | [full-audit.md](full-audit.md) | tous les contrôles applicables |
| Challenge de code produit par une IA | [ai-code-challenge.md](ai-code-challenge.md) | contrôles pour lesquels une preuve est fournie |

Le choix de l'audit et du niveau de revue selon le type de changement : [change-risk-matrix.md](change-risk-matrix.md).
`--domain` et `--control` remplacent le périmètre par défaut. Un contrôle hors périmètre pour lequel une preuve est
fournie est toujours réintégré : un échec constaté n'est jamais écarté par le cadrage.

## Règles communes à tous les audits

1. **Indépendance** : l'auteur d'un changement ne l'approuve pas (`DSO-REVIEW-001`). Un agent qui a écrit le code
   dans la conversation en cours ne l'audite pas : il passe la main (voir « Passer la main » ci-dessous).
2. **Aucune modification pendant un audit** : ni code, ni configuration, ni tests, ni dépendances. Les seuls fichiers
   écrits sont les fichiers d'entrée de l'audit (évaluations, findings, synthèse) et les rapports, sous `audits/`.
   La correction est un acte séparé (skill `remediate-findings`, un finding sélectionné à la fois).
3. **Faits et hypothèses séparés** : un constat vérifié (fichier et ligne lus, commande exécutée, test reproduit) a une
   confiance `high` ou `medium` ; une supposition a une confiance `low` et n'est jamais présentée comme une
   vulnérabilité confirmée. Le moteur ne bloque pas sur une hypothèse : il en fait une condition.
4. **Aucune vulnérabilité inventée** : pas de finding sans emplacement et sans preuve. Une absence de preuve n'est pas
   une preuve d'absence : un contrôle non examiné reste `NOT_RUN`, jamais `PASS`.
5. **Sécurité de l'audit** : uniquement des systèmes pour lesquels une autorisation existe ; données fictives ou
   non productives ; aucune exploitation destructive ; aucun secret ni donnée personnelle réelle dans les preuves.
6. **Versions réelles** : les versions et choix du projet (`project-profile.yml`, fichiers de build) priment sur les
   exemples génériques. `REPLACE_ME` signifie « non défini ».
7. **Langue** : `project.reporting_language` du profil ; français par défaut.

## Passer la main à une nouvelle conversation
Quand l'audit demandé porte sur du code écrit dans la conversation en cours, ne pas commencer l'audit. Dire à
l'utilisateur, simplement :
- pourquoi : l'auteur ne relit pas son propre code ;
- quoi faire : ouvrir une **nouvelle conversation** de l'assistant, **sur le même ordinateur et dans le même dossier**
  (des changements non commités n'existent que là), puis y coller la demande préparée ;
- que cette relecture par une IA ne remplace pas celle d'une personne avant la fusion.

Fournir la demande prête à coller : la commande de l'audit (par exemple `/code-review`), la mention que le code vient
d'une autre conversation, le périmètre (branche et commit de base, changements commités ou non), la demande d'origine,
les critères d'acceptation et les décisions validées. Présenter les résultats de tests comme des affirmations à
vérifier. Demander de ne pas modifier le code pendant l'audit.

Si l'utilisateur, informé, demande quand même une relecture sur place, la faire en l'indiquant en tête du rapport :
`DSO-REVIEW-001` y reste `NOT_RUN`.

## Déroulé commun

Les commandes sont lancées depuis la racine du projet audité. `python3` peut être `python` ou `py -3` selon le poste.

```bash
# 1. Contexte : profil, technologies, niveau de risque, contrôles applicables et pourquoi
python3 engineering-framework/tools/engstd.py profile check
python3 engineering-framework/tools/engstd.py detect
python3 engineering-framework/tools/engstd.py controls --explain --domain security

# 2. Preuves automatisées (facultatif mais recommandé) : outils disponibles localement
python3 engineering-framework/tools/engstd.py gate
#    → audits/<AAAA-MM-JJ-HHMM>-quality-gate/report.json

# 3. Examen manuel, consigné dans deux fichiers (format : core/templates/*.example.yml)
#    audits/inputs/<AAAA-MM-JJ>-<type>/evaluations.yml   une entrée par contrôle examiné
#    audits/inputs/<AAAA-MM-JJ>-<type>/findings.yml      un finding par écart constaté

# 4. Rapport : Markdown, JSON et SARIF, verdict calculé par le moteur
python3 engineering-framework/tools/engstd.py report --kind security-audit \
  --evaluations audits/inputs/2026-12-04-security-audit/evaluations.yml \
  --findings audits/inputs/2026-12-04-security-audit/findings.yml \
  --gate-result audits/2026-12-04-1012-quality-gate/report.json \
  --scope "Module orders, commit 3f2a1c9" \
  --summary-file audits/inputs/2026-12-04-security-audit/synthese.md
```

Le verdict est **calculé** par le moteur à partir des preuves et de la politique ; l'auditeur ne le choisit pas :

| Verdict | Signification |
|---|---|
| `NO_GO` | contrôle en échec ou finding confirmé à une sévérité bloquante, sans exception active ; ou validation de release refusée |
| `INSUFFICIENT_EVIDENCE` | un contrôle qui exige une preuve (selon la politique) n'a pas été vérifié, ou rien n'a été évalué |
| `GO_WITH_CONDITIONS` | exceptions, avertissements, échecs non bloquants, hypothèses à confirmer, validation humaine manquante |
| `GO` | aucun des cas précédents |

Codes retour : 0 (GO, GO_WITH_CONDITIONS), 1 (NO_GO), 2 (erreur d'usage ou de configuration), 3 (INSUFFICIENT_EVIDENCE).

### Écrire les évaluations
- Une entrée par contrôle **réellement examiné**, avec des preuves vérifiables (`file`, `command`, `test`, `document`,
  `tool-report`, `observation`) et une `justification`. `evidence_quality` : `strong` (preuve directe et
  reproductible), `moderate` (preuve partielle), `weak` (déclaratif) ; sans preuve, le moteur retient `weak`.
- `NOT_APPLICABLE` exige une justification (sinon le moteur le traite comme `NOT_RUN`).
- `NOT_RUN` est légitime : il dit ce qui n'a pas pu être vérifié et pourquoi.
- Un `FAIL` renvoie au finding correspondant (`finding_ids`).

### Écrire les findings
Modèle commun : `core/templates/finding.md` (lecture humaine) et `core/schemas/finding.schema.json` (machine).
Champs indispensables : contrôle concerné, sévérité justifiée, confiance, emplacement précis, description factuelle,
impact, preuves, recommandation, test de non-régression, statut (`OPEN`, `FIXED`, `ACCEPTED`, `FALSE_POSITIVE`).
`ACCEPTED` suppose une exception enregistrée ; `FALSE_POSITIVE` exige une justification.

### Sans Python
Si le moteur ne peut pas être exécuté, le rapport est rédigé à la main selon `core/templates/audit-report.md`, avec le
même vocabulaire, et la limite « moteur engstd non exécuté : verdict établi manuellement » est indiquée.
