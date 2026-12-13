# Intégration Claude Code

Le Core, les packs et les profils d'architecture ne dépendent d'aucun agent. Ce dossier décrit uniquement comment le
framework s'intègre à Claude Code :

| Fichier | Rôle |
|---|---|
| `integration.yml` | skills, agents et rules distribués dans les projets ; skills internes au dépôt source |
| `claude-md-block.md` | bloc inséré ou remplacé dans le `CLAUDE.md` du projet, entre les marqueurs `engineering-framework:start/end` ; il importe `engineering-framework/CLAUDE.md` (ligne `@engineering-framework/CLAUDE.md`) |
| `settings.fragment.json` | hooks et permissions `ask` proposés ; jamais appliqués par l'installateur |
| `hooks/run-hook.sh`, `hooks/engstd_hook.py` | hooks H1 à H4 (bibliothèque standard Python seulement) |

## Ce que l'installateur place sous `.claude/`
- **Skills** (`.claude/skills/<id>/SKILL.md`) : format natif de Claude Code, invoquées par `/<id>`. Elles s'appuient sur
  le moteur `engstd` quand Python est disponible et basculent sinon sur un travail manuel, en le signalant.
- **Agents** (`.claude/agents/engineering-framework/`) : `engineering-challenger` (un angle de challenge, outils
  `Read`, `Grep`, `Glob` seulement) et `verification-runner` (exécute les vérifications qu'on lui donne, ne modifie
  rien). Proposés par `engstd route` à partir d'une taille de tâche, jamais obligatoires ; aucun ne peut lancer
  d'autre agent ni écrire de fichier.
- **Rules** (`.claude/rules/engineering-framework/`) : consignes à portée de chemin (Java et Spring, TypeScript,
  Angular, base de données, tests, sécurité), chargées par Claude Code seulement quand il lit ou modifie un fichier
  correspondant. Les règles globales restent dans `engineering-framework/CLAUDE.md`.

Ces dossiers sont réservés au framework : un agent ou une rule propre au projet se place à côté, hors de
`engineering-framework/`. Un fichier du framework modifié localement est détecté par la mise à jour suivante, comme
tout fichier installé.

## Hooks et permissions (facultatifs)
L'installateur ne modifie jamais un fichier de réglages de Claude Code. Pour activer les hooks et les permissions
proposés :

```bash
python3 engineering-framework/tools/engstd.py claude-settings            # aperçu de la fusion, rien n'est écrit
python3 engineering-framework/tools/engstd.py claude-settings --write    # écrit .claude/settings.local.json
python3 engineering-framework/tools/engstd.py claude-settings --remove --write   # retire ces entrées
```

Par défaut, le fichier visé est `.claude/settings.local.json` (personnel, exclu de git par le bloc `.gitignore` du
framework) ; `--shared` vise `.claude/settings.json`, partagé avec l'équipe. La fusion ajoute les règles et hooks
manquants sans toucher aux autres clés ; elle est idempotente ; le fichier existant est d'abord sauvegardé sous
`engineering-framework/.backups/` ; un JSON invalide est refusé sans modification. `--remove` retire les entrées
identiques à celles du fragment, y compris une règle identique que vous auriez ajoutée vous-même.

| Hook | Événement et outils | Effet |
|---|---|---|
| H1 secrets | `PreToolUse` sur `Write`, `Edit` | contenu ressemblant à un secret (clé privée, clé AWS, jetons GitHub, GitLab, Slack, clé Google ou Stripe, mot de passe littéral dans une URL de connexion) : demande de confirmation, `SEC-SECRET-001` ; le secret n'est jamais recopié |
| H2 commandes destructrices | `PreToolUse` sur `Bash`, `PowerShell` | `git push` forcé ou supprimant une branche principale, `git reset --hard`, `git clean` forcé, `git branch -D`, suppression récursive hors dossier temporaire, `flyway clean`, `liquibase drop-all`, `DROP` ou `TRUNCATE` passé à un client SQL : demande de confirmation |
| H3 fichiers protégés | `PreToolUse` sur `Write`, `Edit` | `engineering-framework/project/approvals.yml` et `exceptions.yml` (décisions humaines), fichier installé du framework, migration Flyway versionnée (`V…__….sql`) déjà suivie par git : demande de confirmation |
| H4 dépendances | `PostToolUse` sur `Write`, `Edit` | modification de `pom.xml`, `build.gradle(.kts)`, `package.json` ou `libs.versions.toml` : rappel en contexte (`MNT-DEPS-001`, `DSO-SCA-001`), sans blocage |

Permissions proposées : uniquement des règles `ask` — `git push`, `git reset --hard`, `git clean`, `git branch -D`
(sous `Bash` et `PowerShell`), lecture de `.env`, `.env.*`, `*.pem` et `*.key`, modification des fichiers
d'approbations et d'exceptions. Aucune règle `allow`, aucun `defaultMode`, aucune désactivation de mode : ces choix
appartiennent à l'équipe. `Read(.env.*)` demande aussi confirmation pour un `.env.example` : c'est le prix d'un `ask`
plutôt que d'un `deny`.

Propriétés des hooks : décision toujours `ask` (un humain tranche) ; aucune écriture de fichier ni accès réseau, la
seule commande lancée étant `git ls-files` (lecture) pour H3 ; délai déclaré de 10 secondes ; rien n'est affiché
quand il n'y a rien à signaler. Une entrée invalide, une erreur interne ou l'absence de Python est écrite sur la
sortie d'erreur avec le code 1, que Claude Code affiche comme un échec non bloquant : un contrôle non exécuté n'est
jamais présenté comme réussi.

Prérequis : `sh` et Python 3.9 ou plus récent. Sous Windows, Claude Code exécute les hooks avec Git Bash ; sans Git
Bash, il utilise PowerShell, où `sh` est absent : le hook échoue alors de façon visible.

Limites :
- ni les hooks ni les règles de permission ne sont une frontière de sécurité : une commande peut être formulée de
  façon à leur échapper (la documentation de Claude Code le dit des motifs `Bash`). Ils évitent les erreurs, pas les
  contournements ; là où il existe (macOS, Linux, WSL2), le sandbox de Claude Code apporte une vraie isolation ;
- la détection des secrets ne reconnaît que des formats précis : un mot de passe ordinaire n'est pas détecté ;
- les changelogs Liquibase ne sont pas protégés par H3 (ajouter un changeset à un fichier existant est un usage
  normal) : seule la rule `database` rappelle de ne pas modifier un changeset appliqué.

Formatage ou lint après chaque modification : non activé par défaut (coût, outils propres au projet). Pour l'ajouter,
déclarer dans vos réglages un hook `PostToolUse` de matcher `Write|Edit` qui lance la commande de votre projet ; le
chemin du fichier modifié est dans `tool_input.file_path` de l'entrée JSON du hook (documentation des hooks de Claude
Code).

## Ajouter ou renommer une skill, un agent ou une rule
1. Créer ou renommer le fichier dans le dépôt source : `.claude/skills/<id>/SKILL.md`,
   `.claude/agents/engineering-framework/<id>.md` ou `.claude/rules/engineering-framework/<id>.md`.
2. L'ajouter à la liste correspondante d'`integration.yml` (`skills`, `internal_skills`, `agents` ou `rules`) ; un
   agent proposé par le routage se déclare aussi dans `core/development/routing.yml` (`agents`).
3. Skill : mettre à jour `claude-md-block.md`, la liste de `engineering-framework/CLAUDE.md` et le tableau du
   `README.md`. Agent : `claude-md-block.md`.
4. Lancer les tests : `tests/test_integration_claude.py` et `tests/test_claude_components.py` vérifient la cohérence
   de ces listes, les en-têtes et les outils autorisés.

Renommer une skill ou un agent distribué est un changement incompatible (les utilisateurs l'invoquent par son nom) :
réservé à une version MAJEURE. Les installateurs ne retirent un fichier d'un projet que s'il n'a pas été modifié.

## Autres agents
Une intégration pour un autre agent ajouterait un dossier `integrations/<agent>/` sans modifier le Core. Aucune autre
intégration n'est fournie.
