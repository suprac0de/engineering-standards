# Rapport : [type d'audit] — [projet]

Le rapport de référence est produit par le moteur (`engstd report` ou `engstd gate`) aux formats Markdown, JSON et SARIF.
Ce modèle décrit sa structure et sert lorsqu'un rapport doit être rédigé sans le moteur (Python indisponible) :
dans ce cas, l'indiquer dans les limites.

| | |
|---|---|
| Verdict | **GO / GO_WITH_CONDITIONS / NO_GO / INSUFFICIENT_EVIDENCE** |
| Commit / branche | (et « modifications non commitées » le cas échéant) |
| Date | |
| Auditeur | humain, agent ou outil — jamais l'auteur du changement |
| Politique | default / strict / internal, et sa source |
| Niveau de risque | low / moderate / high / critical, avec ses facteurs |
| Périmètre | composants, modules, endpoints ; exclusions |

## Verdict et justification
- **NO_GO** : un contrôle en échec ou un finding confirmé à une sévérité bloquante, sans exception active.
- **INSUFFICIENT_EVIDENCE** : un contrôle exigeant une preuve (selon la politique) n'a pas pu être vérifié.
- **GO_WITH_CONDITIONS** : exceptions, avertissements, échecs non bloquants, hypothèses à confirmer, validation humaine manquante.
- **GO** : aucun des cas précédents.

## Éléments bloquants
## Preuves manquantes
## Conditions

## Couverture par domaine
| Domaine | Contrôles applicables | PASS | FAIL | WARNING | NOT_RUN | ERROR | Preuves |
|---|---|---|---|---|---|---|---|

Statuts : PASS, FAIL, WARNING, NOT_APPLICABLE, NOT_RUN, ERROR. Un contrôle non vérifié est `NOT_RUN`, jamais `PASS`.

## Findings
Par sévérité décroissante, au format `finding.md`. Séparer les faits constatés (confiance high/medium) des hypothèses (confiance low).

## Vérifications exécutées
| Commande / outil | Version | Résultat | Journal / artefact |
|---|---|---|---|

## Exceptions et risques résiduels
## Recommandations
## Limites
Ce qui n'a pas été examiné ou n'a pas pu être vérifié, et pourquoi. Ce rapport ne constitue ni une certification, ni une attestation
de conformité réglementaire, ni une garantie d'absence de vulnérabilité.
