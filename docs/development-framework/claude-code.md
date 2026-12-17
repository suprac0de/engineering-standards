# Intégration Claude Code : agents, rules, hooks et permissions

| Mécanisme | Installé | Actif sans rien faire | Rôle |
|---|---|---|---|
| [Agents](#agents) | oui | proposés, jamais obligatoires | travailler dans un contexte séparé |
| [Rules](#rules) | oui | oui, selon les fichiers ouverts | rappeler les consignes propres à un type de fichier |
| [Hooks](#hooks) | scripts seulement | **non** : `engstd claude-settings --write` | demander confirmation avant une action risquée |
| [Permissions](#permissions) | proposition seulement | **non** : même commande | idem, par des règles `ask` de Claude Code |

La référence technique (formats reconnus, propriétés, limites) est dans le
[README de l'intégration](../../engineering-framework/integrations/claude-code/README.md), installé avec le framework.

## Agents

| Agent | Utile quand | Outils |
|---|---|---|
| `engineering-challenger` | tâche `complex` : un regard neuf par angle de challenge, en parallèle | lecture seule |
| `verification-runner` | build ou tests aux journaux volumineux, à partir de `standard` | exécution de commandes, sans outil d'édition |

`engstd route` les propose ; sans eux, le même travail se fait dans la conversation. Pour en demander un :
« lance l'agent engineering-challenger avec l'angle security sur le diff de cette branche ».

- Un agent ne voit pas la conversation : l'objectif, les fichiers et les critères d'acceptation lui sont transmis.
- Seule la conversation principale modifie les fichiers.
- `verification-runner` n'a pas d'outil d'édition, mais une commande qu'il lance peut écrire (un build, par exemple).
  Sa consigne est de n'exécuter que ce qu'on lui donne.
- Un agent ne remplace pas une revue indépendante : il appartient à la session de l'auteur.

## Rules

| Rule | Fichiers concernés |
|---|---|
| `java-spring` | `.java`, `pom.xml`, `build.gradle`, `application*.yml` ou `.properties` |
| `typescript` | `.ts`, `tsconfig*.json` |
| `angular` | composants, services, guards, intercepteurs, routes, `angular.json` |
| `database` | `db/migration/`, `db/changelog/`, `.sql` |
| `tests` | `src/test/`, `.spec.ts`, `.test.ts`, `e2e/` |
| `security` | classes `*Security*`, dossiers `security/` et `auth/`, guards, intercepteurs |

Claude Code ne charge une rule que pour un fichier correspondant. Les règles valables partout sont dans
`engineering-framework/CLAUDE.md`, importé par le `CLAUDE.md` du projet. La commande `/memory` de Claude Code montre
ce qui est chargé.

## Hooks

Les hooks surveillent quatre situations :

| Hook | Réagit à | Effet |
|---|---|---|
| H1 | un contenu ressemblant à un secret, écrit dans un fichier | demande de confirmation |
| H2 | une commande destructrice : `git push --force`, `git reset --hard`, `rm -r`, `DROP`… | demande de confirmation |
| H3 | la modification d'un fichier protégé : approbations, exceptions, fichiers du framework, migration Flyway suivie par git | demande de confirmation |
| H4 | la modification d'un manifeste de dépendances | rappel, sans blocage |

Les activer :

```bash
python3 engineering-framework/tools/engstd.py claude-settings            # aperçu, rien n'est écrit
python3 engineering-framework/tools/engstd.py claude-settings --write    # vos réglages personnels du projet
```

`--write` modifie `.claude/settings.local.json`, après sauvegarde. Avec `--shared`, la cible est
`.claude/settings.json`, partagé par l'équipe : s'assurer d'abord que chacun a installé le framework et Python, sinon
le hook échouera chez eux. Pour tout retirer : `claude-settings --remove --write`, avec `--shared` si besoin.

Un hook ne modifie aucun fichier et n'utilise pas le réseau. S'il ne peut pas s'exécuter, il affiche une erreur et
l'action n'est pas bloquée : elle n'a simplement pas été contrôlée.

## Permissions

La même commande propose des règles `ask` : Claude Code demande confirmation avant `git push`, `git reset --hard`,
`git clean`, `git branch -D`, avant de lire un `.env`, `.pem` ou `.key`, et avant de modifier les approbations ou
exceptions du projet.

Elle n'ajoute aucune autorisation automatique et ne désactive aucune confirmation. Pour adapter ces règles, modifier
directement votre fichier de réglages.

Ces motifs peuvent être contournés par une commande formulée autrement. Pour une isolation réelle, utiliser le sandbox
de Claude Code là où il existe (macOS, Linux, WSL2).
