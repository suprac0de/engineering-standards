# Workflows et routage

Chaque tâche reçoit trois informations : un **type**, une **taille** et des **signaux**. La commande `engstd route` en
déduit le workflow, les skills, les angles de challenge, les agents proposés, les audits recommandés et les points où
une décision humaine est attendue.

## Classer une tâche

### Type

| Type | Tâche | Workflow |
|---|---|---|
| `feature` | nouvelle fonctionnalité | [feature-development](../../engineering-framework/core/development/workflows/feature-development.md) |
| `bug-fix` | correction d'anomalie | [bug-fixing](../../engineering-framework/core/development/workflows/bug-fixing.md) |
| `refactoring` | restructuration sans changement de comportement | [refactoring](../../engineering-framework/core/development/workflows/refactoring.md) |
| `legacy-modernization` | modernisation d'un existant | [legacy-modernization](../../engineering-framework/core/development/workflows/legacy-modernization.md) |
| `api` | création ou évolution d'API | [api-development](../../engineering-framework/core/development/workflows/api-development.md) |
| `database` | changement de schéma ou de données | [database-change](../../engineering-framework/core/development/workflows/database-change.md) |
| `security-fix` | correction de sécurité | [security-fix](../../engineering-framework/core/development/workflows/security-fix.md) |
| `performance` | optimisation | [performance-optimization](../../engineering-framework/core/development/workflows/performance-optimization.md) |
| `technical-debt` | réduction de dette | [technical-debt-reduction](../../engineering-framework/core/development/workflows/technical-debt-reduction.md) |
| `review` | revue demandée | [code-review](../../engineering-framework/core/development/workflows/code-review.md) |
| `completion` | vérification de fin de tâche | [feature-completion](../../engineering-framework/core/development/workflows/feature-completion.md) |

### Taille

| Taille | Tâche | Effet |
|---|---|---|
| `trivial` | texte, libellé, renommage local | ni workflow, ni challenge, ni agent |
| `small` | changement local, sans contrat, schéma ni sécurité | workflow court |
| `standard` | plusieurs fichiers ou un contrat | critères d'acceptation à confirmer, `feature-completion` pour clore |
| `complex` | plusieurs composants, données, sécurité, architecture | conception à valider avant d'implémenter |

Entre deux tailles, la plus grande est retenue. Un type ou un signal peut aussi relever la taille : `engstd route`
l'affiche alors avec la taille demandée.

### Signaux

Un signal décrit ce que le changement touche, et ajoute ce qu'il faut à la sélection.

| Signal | Changement |
|---|---|
| `ui-text` | texte, style ou libellé |
| `frontend-feature` | fonctionnalité frontend ou consommation d'API |
| `api-endpoint` | nouvel endpoint ou DTO |
| `authentication` | authentification, session, jetons, rôles |
| `multi-tenant` | propriété ou cloisonnement des données |
| `database-migration` | schéma ou migration |
| `file-transfer` | envoi ou téléchargement de fichiers |
| `payment` | paiement ou flux financier |
| `external-integration` | système externe ou webhook |
| `infrastructure` | infrastructure, déploiement, secrets |
| `new-service` | nouveau service ou architecture événementielle |
| `ai-generated` | code produit ou fortement assisté par une IA |

## Interroger le routage soi-même

```bash
python3 engineering-framework/tools/engstd.py route --list
python3 engineering-framework/tools/engstd.py route --type api --size standard \
  --signal api-endpoint,multi-tenant --component backend --explain
```

- `--explain` donne la raison de chaque élément ; `--json` sert aux scripts.
- `--component` (`backend`, `frontend`…) désigne ce que la tâche touche. Sans lui, la skill technologique est proposée
  sous condition.
- Les contrôles affichés portent la mention `applicable` ou `non applicable au projet`, d'après le profil.

La commande ne lit que le dépôt : elle n'écrit rien et ne lance aucune skill.

## Suivre un workflow

Un workflow a toujours les mêmes rubriques, dont les étapes, les conditions de sortie et les cas où un humain décide.
Chaque étape indique la plus petite taille qui la concerne : `[small+]`, `[standard+]` ou `[complex]`. Une tâche
`small` saute donc les étapes `[standard+]`.

Trois règles valent pour tous :

1. **Reclasser** si le travail révèle un signal imprévu ou une taille supérieure, et l'annoncer.
2. **S'arrêter** aux décisions irréversibles : migration destructive, suppression de données, protection affaiblie,
   dépendance structurante, changement d'architecture.
3. **Prouver** : commandes et résultats réels ; ce qui n'a pas été exécuté est `NOT_RUN`.

Règles complètes :
[workflows du framework](../../engineering-framework/core/development/workflows/README.md#règles-communes).
