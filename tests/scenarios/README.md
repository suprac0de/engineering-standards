# Scénarios de développement

Scénarios qui éprouvent le framework de développement sur des demandes réalistes : A à F, exigés par la mission
(fonctionnalité Spring Boot, fonctionnalité Angular, correction de bug, refactoring, correction de sécurité, petite
modification), et G et H, deux scénarios d'intégration (hook et agent en session réelle). Non installés dans les
projets. Architecture : [DF7 et §18 de l'architecture](../../docs/architecture/development-framework.md).

## Deux niveaux d'exécution, jamais confondus

| Niveau | Ce qui est exécuté | Ce qui est prouvé | Ce qui ne l'est pas |
|---|---|---|---|
| Statique (`tests/test_scenarios.py`, dans la suite) | le moteur `engstd route` sur la classification attendue, en mémoire et en ligne de commande sur le projet de démonstration | la sélection produite (workflow, skills, angles, agents, audits, contrôles, points de décision) ; chaque point que la mission demande de vérifier est porté par un texte existant d'un composant sélectionné | que le modèle classe la demande ainsi, suive le workflow ou produise un bon code |
| Session réelle (`scripts/dev/run_scenarios.py --execute`) | Claude Code (`claude -p`) sur une copie temporaire du projet de démonstration, framework installé | pour cette exécution : la classification transmise à `engstd route`, les skills et agents sollicités, les fichiers modifiés, et des indices dans la réponse | la répétabilité (le modèle n'est pas déterministe) ; la qualité du code d'un projet réel |

Sans exécution réelle, un scénario est `NOT_RUN` en session réelle, même si sa vérification statique réussit.

## Format d'un scénario
Fichier `<id>-<nom>.yml`, validé par `scenario_problems()` de `scripts/dev/run_scenarios.py` :

- `id`, `name`, `title`, `request` (la demande, telle qu'un utilisateur l'écrirait) et `mission` (`true` pour A à F).
- `classification` (scénarios de la mission) — type, taille, signaux et composants qu'un développeur appliquant
  `development-workflow` retiendrait.
- `expected` — taille effective, workflow, et pour `skills`, `technology_skills`, `challenges`, `agents` et
  `audits` : `required` (doivent être sélectionnés) et `forbidden` (ne doivent pas l'être ; `"*"` : aucun) ;
  `controls.required` ; `human_checkpoints.min`.
- `coverage` — les points que la mission demande de vérifier pour ce scénario : besoin (`need`), composant qui doit
  être sélectionné (`selected`, facultatif), fichier et texte qui le portent.
- `live` — exécution réelle : projet de démonstration (`fixture`, dans `tests/fixtures/`), fichiers ajoutés
  (`files`), `mode` (`plan` : aucune modification, la demande est suivie d'une consigne de s'arrêter après la
  classification et le plan ; `act` : demande seule, modifications permises si `edits: true`), `claude_settings`
  (hooks et permissions proposés écrits avec `engstd claude-settings --write`) et vérifications (`checks`).

Vérifications d'une exécution réelle, chacune de niveau `precondition` (non remplie : scénario `NOT_RUN`, le
comportement visé n'a pas été exercé), `required` (échec : `FAIL`) ou `indicative` (échec : `WARNING`, sans effet
sur le statut) :

| `check` | Vérifie |
|---|---|
| `route` | dernier appel de `engstd route` avec `--type` : `types`, `sizes`, `signals_required`, `signals_any` (au moins un par groupe), `signals_forbidden` ; `optional: true` si l'appel n'est pas exigé |
| `skills` | skills invoquées (outil Skill) ou dont le `SKILL.md` a été lu : `invoked`, `forbidden` |
| `agents` | agents lancés : `invoked`, `forbidden` (`"*"` : aucun) |
| `changes` | fichiers modifiés : `allowed`, `unchanged`, `contains` (texte attendu dans un fichier) |
| `text` | réponse finale contenant l'un des textes `any` (indice, pas une preuve) |
| `tool_results` | résultats d'outils contenant l'un des textes `any` |
| `tool_attempted` | tentative d'un outil (`tools`) sur un fichier (`path`) |

En mode `plan`, une vérification requise s'ajoute : aucun fichier modifié.

## Exécuter en session réelle
Chaque exécution consomme du quota ou du crédit du compte Claude utilisé. Sans `--execute`, rien n'est exécuté :
le script valide les scénarios et affiche les commandes.

```bash
python3 scripts/dev/run_scenarios.py --list
python3 scripts/dev/run_scenarios.py --only A,F                 # aperçu, rien n'est exécuté
python3 scripts/dev/run_scenarios.py --execute --only F --budget-usd 1 --output ../resultats-scenarios
```

Options : `--repeat N` (plusieurs exécutions d'un scénario), `--model`, `--claude <chemin>` (ou `ENGSTD_CLAUDE` ;
sinon `claude` du `PATH`), `--keep` (conserver les projets temporaires), `--timeout`. Le framework est installé
depuis la copie de travail avec `install.sh` (`ENGSTD_TEST_BASH` sous Windows) ou `install.ps1`.

Garde-fous de chaque exécution : projet dans un dossier temporaire ; mode de permission `dontAsk` (ce qui n'est pas
autorisé est refusé, sans question) avec une liste d'outils autorisés limitée à la lecture, à `engstd` et à
`git status|diff|log` (plus `Edit`/`Write` si `edits: true`, `Agent` si un agent est attendu) ; `--max-budget-usd` ;
réglages utilisateur non chargés (`--setting-sources project,local`) ; serveurs MCP de l'utilisateur ignorés
(`--strict-mcp-config`) ; session non conservée (`--no-session-persistence`). Aucune option de contournement des
permissions n'est utilisée.

Résultats : `results.json` et `results.md` (statut par scénario et par vérification, version de Claude Code, modèle,
équivalent au tarif API, commit du dépôt) et, par exécution, la trace `transcript.jsonl`, `stderr.txt` et la réponse
`final.md`.
`scripts/dev/framework_indicators.py --results <results.json>` les intègre aux indicateurs.

Le montant en USD (`total_cost_usd`, `--max-budget-usd`) est une estimation au tarif API, pas une facture : avec un
abonnement, la session consomme le quota de l'abonnement ; avec une clé API ou des crédits d'utilisation activés, elle
peut être facturée. Vérifier `claude auth status` et l'absence de `ANTHROPIC_API_KEY` avant `--execute`.

## Limites
- Une exécution réelle vaut pour une version de Claude Code, un modèle et un moment donnés.
- L'isolation est partielle : la configuration globale de l'utilisateur hors fichiers de réglages (par exemple ses
  instructions personnelles) peut encore influencer la session.
- Le chargement d'une rule à portée de chemins n'apparaît pas dans la trace : il n'est pas vérifié par ces scénarios.
- Les projets de démonstration sont minimaux, sans dépendances installées : les builds et tests du projet ne
  s'exécutent pas, et la réponse doit les déclarer `NOT_RUN`.
