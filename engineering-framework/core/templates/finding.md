# Finding : [ID] — [titre court]

Format de référence : `core/schemas/finding.schema.json` (version machine : `findings.example.yml`).

| Champ | Valeur |
|---|---|
| Contrôle (`control_id`) | ID du catalogue, ex. `SEC-AUTHZ-002` (vérifié avec `engstd controls`) |
| Domaine | security / code-quality / architecture / performance / testing / reliability / observability / documentation / devsecops / maintainability |
| Sévérité | critical / high / medium / low / info — justifier le choix |
| Confiance | high (constaté et reproductible) / medium (constaté, impact à confirmer) / low (hypothèse) |
| Statut | OPEN / FIXED / ACCEPTED / FALSE_POSITIVE |
| Justification du statut | `status_justification` : obligatoire pour FALSE_POSITIVE (sinon le moteur en fait une condition) |
| Emplacement | `fichier:ligne`, endpoint ou configuration |
| Propriétaire | |
| Créé le / mis à jour le | AAAA-MM-JJ |
| Exception | `exception_id` (`EXC-…`) et `exception_expiry`, le cas échéant |

## Description
Ce qui a été **observé**, factuellement. Une hypothèse non vérifiée est présentée comme telle (confiance `low`).

## Impact
Confidentialité, intégrité, disponibilité, impact métier ; conditions nécessaires à l'exploitation.

## Preuves
Fichier et ligne, extrait de configuration, sortie de commande, test, rapport d'outil. Jamais de secret ni de donnée personnelle réelle.

## Reproduction
Étapes minimales et **sûres** (environnement autorisé, données fictives). « Non reproduit » si c'est le cas.

## Recommandation
Correction précise et proportionnée, conforme au contrôle cité — pas une bonne pratique générique.

## Test de non-régression
Test qui échoue avant la correction et réussit après.

## Acceptation du risque (si statut ACCEPTED)
Uniquement par une exception enregistrée dans `engineering-framework/project/exceptions.yml` (approbateur, justification, mesures compensatoires, expiration, ticket). Une acceptation ne transforme jamais le finding en PASS.
