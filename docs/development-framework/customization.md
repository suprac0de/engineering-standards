# Installation, configuration et personnalisation

## Installer

Le Development Framework est installé avec le reste du framework, sans option particulière :
[installation](../../README.md#installation). Depuis une version 2.0, une mise à jour ajoute les nouveaux fichiers et
n'en retire aucun.

Tant que la 2.1.0 n'est pas publiée, l'installer depuis une copie locale du dépôt, placée sur la bonne branche :

```bash
bash scripts/install.sh --source /chemin/de/engineering-standards --dry-run /chemin/du/projet
```

Retirer `--dry-run` après avoir lu la simulation. Sous Windows : `scripts\install.ps1` avec `-Source` et `-DryRun`.

Vérifier ensuite :

```bash
python3 engineering-framework/tools/engstd.py route --list
```

La liste des types, tailles et signaux doit s'afficher. Dans une nouvelle session Claude Code,
`/development-workflow` doit être proposé. Avant la publication de la 2.1.0, `engstd version` affiche encore `2.0.0`,
même avec le Development Framework installé.

## Configurer

| Réglage | Où | Effet sur le développement |
|---|---|---|
| Exposition, données, authentification, fonctionnalités | `engineering-framework/project/project-profile.yml` | contrôles retenus comme applicables |
| Architecture (`style`, `internal_structure`) | idem | conception et angle `architecture` |
| Langue (`project.reporting_language`) | idem | langue des comptes rendus : `fr` ou `en` |
| Packs installés | option `--packs` de l'installateur | guides technologiques disponibles |
| Hooks et permissions | `engstd claude-settings` | [confirmations avant une action risquée](claude-code.md#hooks) |

Une valeur `REPLACE_ME` signifie « non définie » : le framework la traite avec prudence et retient le contrôle. Un
profil complété réduit donc le bruit. Détail des champs :
[compléter le profil](../getting-started/README.md#3-compléter-le-profil).

## Personnaliser sans modifier le framework

| Besoin | Solution |
|---|---|
| Convention propre au projet | l'écrire dans le `CLAUDE.md` du projet, **hors** du bloc `engineering-framework:start/end` |
| Consigne pour certains fichiers | ajouter une rule dans `.claude/rules/`, hors du dossier `engineering-framework/` |
| Procédure propre à l'équipe | ajouter une skill dans `.claude/skills/`, sous un nom qui n'est pas déjà pris |
| Décision d'architecture | écrire un ADR ; les ADR approuvés priment sur les conseils généraux |
| Dérogation à un contrôle | l'enregistrer dans `engineering-framework/project/exceptions.yml`, datée et approuvée |
| Formatage ou lint automatique | ajouter votre propre hook ([indications](../../engineering-framework/integrations/claude-code/README.md#hooks-et-permissions-facultatifs)) |
| Autre angle, autre skill pour une tâche | le demander dans la conversation ; le routage est un point de départ |

Exemple de convention dans le `CLAUDE.md` du projet :

```markdown
## Conventions du projet
- Les montants passent par `MoneyFormatter`.
- Toute migration est relue par l'équipe données avant d'être écrite.
```

## Modifier un fichier installé

Éviter de modifier les skills, workflows, guides, rules ou `routing.yml` installés. L'installateur détecte ces
changements et, par défaut, refuse la mise à jour (code 3). Vous pouvez alors les conserver avec
`--on-modified keep`, ou les remplacer après sauvegarde avec `--on-modified overwrite`. Un fichier conservé ne reçoit
plus les corrections du framework.

Il n'existe pas de fichier de surcharge pour la table de routage. Si une règle de routage ne convient pas à votre
contexte, proposer le changement dans le dépôt du framework : [contribuer](../../CONTRIBUTING.md).

## Désinstaller

Procédure manuelle : [désinstaller](../../README.md#désinstaller). Retirer d'abord les réglages avec
`claude-settings --remove --write`, tant que le moteur est encore présent.
