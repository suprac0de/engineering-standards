# Development Framework

Le Development Framework accompagne une tâche de développement dans Claude Code, de la demande au compte rendu. Il
choisit la procédure et les skills selon la tâche, questionne les décisions risquées en cours de route, puis indique
les audits à demander. Il s'ajoute aux audits du framework sans les remplacer.

Il est disponible à partir de la version 2.1.0 ([journal des modifications](../../CHANGELOG.md)).

## Commencer

1. Installer le framework et compléter le profil du projet : [prise en main](../getting-started/README.md).
2. Dans Claude Code, décrire la tâche, en nommant la skill d'entrée :

   ```text
   /development-workflow Ajoute un endpoint qui liste les factures du client connecté.
   ```

3. Lire la classification annoncée (type, taille, signaux) et la corriger si elle est fausse : tout le reste en
   découle.
4. Répondre aux points de décision. Le travail s'arrête avant une migration destructive, un changement
   d'architecture ou l'affaiblissement d'une protection.
5. Lire le compte rendu final, en particulier les vérifications `NOT_RUN`, puis demander les audits recommandés.

Pour une faute de frappe ou un libellé, demander directement la correction : aucun workflow n'est suivi.

## Trouver un guide

| Je veux… | Guide |
|---|---|
| voir le déroulé d'une tâche comme la mienne | [Exemples](examples.md) |
| savoir quelle skill fait quoi | [Catalogue des skills](skills.md) |
| comprendre la classification et les étapes | [Workflows et routage](workflows.md) |
| comprendre ou activer agents, rules, hooks et permissions | [Intégration Claude Code](claude-code.md) |
| installer, configurer ou adapter à mon projet | [Installation, configuration et personnalisation](customization.md) |
| résoudre un problème | [Dépannage](troubleshooting.md) |
| ajouter une technologie | [Packs technologiques](../technology-packs/README.md#ajouter-une-technologie) |
| modifier le framework | [Contribuer](../../CONTRIBUTING.md) |
| connaître les raisons des choix | [Architecture du Development Framework](../architecture/development-framework.md) |

## Les trois couches

| Couche | Rôle | Quand | Résultat |
|---|---|---|---|
| **Développement** | préciser, concevoir, écrire, tester, documenter | pendant la tâche | code et compte rendu |
| **Challenge** | questionner une décision ou un diff selon un angle | pendant la tâche, si le routage le retient | observations hiérarchisées, sans verdict |
| **Audit** | examiner un changement ou le projet | après, par quelqu'un d'autre que l'auteur | rapport et verdict calculé |

```text
demande → classification → engstd route → workflow et skills → vérifications → challenges retenus
        → feature-completion (compte rendu) → audits recommandés → remediate-findings → release-readiness
```

Les exigences sont définies à un seul endroit, le [catalogue de contrôles](../controls/README.md). Les trois couches
citent les mêmes identifiants : `SEC-AUTHZ-002` guide l'écriture du code, sert de question au challenge, puis est
évalué par l'audit.

### Du développement à l'audit

- Le compte rendu se termine par un état : `READY_FOR_REVIEW`, `INCOMPLETE` ou `BLOCKED`. Aucun ne signifie
  « conforme ».
- Une observation de challenge n'est pas un finding d'audit. Seule une observation `critical` ou `high` de confiance
  `high` empêche l'état `READY_FOR_REVIEW`, jusqu'à ce qu'elle soit traitée ou que vous l'acceptiez explicitement.
- Le routage recommande des audits, il ne les lance pas. L'auteur ne relit pas son propre changement
  (`DSO-REVIEW-001`) : ouvrir une nouvelle conversation Claude Code, sur le même ordinateur et dans le même dossier, ou
  confier l'audit à une autre personne. `/code-review` et `/ai-code-challenge` préparent la demande à y coller.
- Les rapports d'`audits/` sont ignorés par Git. Les décisions validées et la synthèse des audits se recopient donc
  dans la pull request, ou dans un document versionné du projet.
- Après l'audit, `/remediate-findings` corrige les findings que vous choisissez.

Choisir un audit : [guide des audits](../audits/README.md).

## Ce qu'il ne garantit pas

- La classification est faite par le modèle. Le moteur rend la suite déterministe, mais il ne vérifie pas que la tâche
  est bien classée.
- Les skills, workflows et rules sont des consignes données à un modèle : leur respect varie d'une session à l'autre.
- Hooks et permissions évitent des erreurs ; ils ne sont pas une frontière de sécurité.
- Seuls Java / Spring Boot et TypeScript / Angular ont des guides et une skill propres. Pour les autres technologies,
  seuls les guides généraux s'appliquent.

Ce qui a été testé, et ce qui ne l'a pas été, est dans le
[rapport de mise en œuvre](../reports/engineering-development-framework-implementation.md).
