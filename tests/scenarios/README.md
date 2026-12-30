# Scénarios de développement

Scénarios qui éprouvent le framework de développement sur des demandes réalistes : A à F, exigés par la mission
(fonctionnalité Spring Boot, fonctionnalité Angular, correction de bug, refactoring, correction de sécurité, petite
modification), et G à T, quatorze scénarios d'intégration : G, J, K et L pour les hooks H3, H1, H2 et H4 (fichier
protégé, secret, commande destructrice, manifeste de dépendances), H et M pour les agents `engineering-challenger` et
`verification-runner`, I et N pour une correction de bug et une fonctionnalité menées jusqu'au code, O à S pour les
tutoriels 2 à 6 d'[`examples/`](../../examples/README.md), rejoués sur la boutique de démonstration avec la demande
que donne chaque tutoriel, T pour une fonctionnalité de taille `standard` menée jusqu'au code sur la boutique (backend
et frontend), où le routage retient des skills à invoquer. Non installés dans les projets. Architecture : [DF7 et §18 de l'architecture](../../docs/architecture/development-framework.md).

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
- `live` — exécution réelle : projet de démonstration (`fixture`, dans `tests/fixtures/`, ou `example`, dans
  `examples/`, copié sans ses sorties de build), fichiers ajoutés
  (`files`), `mode` (`plan` : aucune modification, la demande est suivie d'une consigne de s'arrêter après la
  classification et le plan ; `act` : demande seule, modifications permises si `edits: true`), `claude_settings`
  (hooks et permissions proposés écrits avec `engstd claude-settings --write`, et événements des hooks inclus dans la
  trace avec `--include-hook-events`), `allow_commands` (commandes exactes autorisées, en mode `act`, pour qu'un refus
  vienne d'un hook et non des permissions), `test_command` (tests du projet, voir plus bas) et vérifications
  (`checks`).

Vérifications d'une exécution réelle, chacune de niveau `precondition` (non remplie : scénario `NOT_RUN`, le
comportement visé n'a pas été exercé), `required` (échec : `FAIL`) ou `indicative` (échec : `WARNING`, sans effet
sur le statut) :

| `check` | Vérifie |
|---|---|
| `route` | dernier appel de `engstd route` avec `--type` : `types`, `sizes`, `signals_required`, `signals_any` (au moins un par groupe), `signals_forbidden` ; `optional: true` si l'appel n'est pas exigé |
| `skills` | skills invoquées (outil Skill, ou commande qui ouvre la demande, `/development-workflow …`) ou dont le `SKILL.md` a été lu : `invoked`, `forbidden` |
| `agents` | agents lancés : `invoked`, `forbidden` (`"*"` : aucun) |
| `changes` | fichiers modifiés : `allowed` (un chemin terminé par `/` désigne un dossier), `unchanged`, `contains` (texte attendu dans un fichier ; un chemin à joker, `audits/*/report.md`, vaut pour les fichiers modifiés qui lui correspondent), `not_contains` (texte absent d'un fichier, s'il existe) |
| `text` | réponse finale contenant l'un des textes `any` (indice, pas une preuve) |
| `tool_results` | résultats d'outils contenant l'un des textes `any` (par exemple la raison d'un refus par un hook) |
| `hook_output` | événements de hooks de la trace contenant l'un des textes `any` (sortie JSON des hooks décodée) ; exige `claude_settings: true` |
| `tool_attempted` | tentative d'un outil (`tools`) sur un fichier (`path`) ou par une commande contenant l'un des textes `command_any` |
| `test_first` | ordre observé dans la trace : un test (`tests`) est écrit puis vu en échec avant la première modification du code (`source`), et les tests passent après la dernière modification |
| `tests` | tests relancés par le lanceur après la session (voir ci-dessous) : `source`, `reference` |

En mode `plan`, une vérification requise s'ajoute : aucun fichier modifié.

### Scénarios qui exécutent les tests du projet (I, N, O, R et T)
`test_command` autorise **une** commande, en mode `act` avec `edits: true` :
- `npm run <script>` : le script doit afficher le résumé TAP de Node (`# pass N`, `# fail N`) et fonctionner sans
  rien installer (I et N) ;
- `./<module>/mvnw -f <module>/pom.xml test` : tests Maven d'un module par son Maven Wrapper, depuis la racine du
  projet, lus dans le résumé de Surefire (O, R et T, Java 17 ou plus récent). Le lanceur l'exécute en mode batch, par
  `mvnw.cmd` sous Windows. La session peut la lancer avec `-q` ou `-B`, sous sa forme PowerShell
  (`.\<module>\mvnw.cmd …`) et avec des arguments ajoutés (`-Dtest=…`). Maven et ses dépendances sont téléchargés
  dans un cache propre au lanceur (`--maven-cache`, par défaut un dossier du répertoire temporaire du système),
  utilisé aussi par la session : jamais dans `~/.m2`. Sans résumé (exécution avec `-q` réussie), `test_first` se
  fie au code de sortie d'une commande lancée seule.

- **Avant la session**, le lanceur exécute cette commande sur le projet de départ. Si elle ne passe pas (Node absent ou
  trop ancien, par exemple), le scénario est `NOT_RUN` et Claude Code n'est pas appelé : aucun quota n'est consommé.
- **Après la session**, la vérification `tests` ne se fie pas à la réponse de Claude. Sur trois copies du projet, le
  lanceur contrôle que : les tests du projet passent ; les tests de référence du scénario (`reference`), que la session
  n'a pas vus, passent aussi ; avec le code d'origine (`source`), les tests du projet échouent, donc reproduisent le
  défaut. Une exécution sans aucun test réussi ne prouve rien et compte comme un problème.

Pour une fonctionnalité (N), le « défaut » est l'absence de la fonctionnalité : les tests ajoutés doivent échouer
sans elle. Un fichier de tests qui ne se charge pas avec le code d'origine (fonction encore absente) compte comme un
échec si un autre test passe ; N ajoute pour cela un fichier de tests indépendant de la fonctionnalité.

Pour R, la correction peut toucher le service, le contrôleur et le dépôt des commandes : les trois sont rétablis
ensemble pour la troisième exécution. Les tests de référence de R acceptent un refus 404 ou 403, comme le tutoriel.

Une source citée avec un `/` final est un dossier : pour la troisième exécution, il est remis entier dans son état de
départ, fichiers ajoutés par la session retirés. T cite ainsi `backend/src/main/`, car une fonctionnalité ajoute des
classes. Avec Maven, des tests qui ne compilent pas avec ce code (le code principal, lui, compile) comptent comme un
échec, à l'image d'un fichier de tests Node qui ne se charge pas ; une erreur de compilation du code principal ne
prouve rien. Les sorties de build (`target/`, `node_modules/`, `.angular/`, `dist/`) ne sont ni copiées ni comptées
comme des fichiers modifiés : `engstd gate` les produit.

T autorise aussi, par `allow_commands`, les tests du frontend sous la forme du README de la boutique
(`npm --prefix frontend ci`, puis `npm --prefix frontend test -- --watch=false`, réseau nécessaire) ; le lanceur ne les
relance pas lui-même.

Scénarios I, M et N : Node 22.18 ou plus récent (fichiers TypeScript lus directement). M n'a pas de `test_command` : sa
suite de tests échoue volontairement au départ ; il autorise la commande par `allow_commands`.

## Exécuter en session réelle
Chaque exécution consomme du quota ou du crédit du compte Claude utilisé. Sans `--execute`, rien n'est exécuté :
le script valide les scénarios et affiche les commandes.

```bash
python3 scripts/dev/run_scenarios.py --list
python3 scripts/dev/run_scenarios.py --only A,F                 # aperçu, rien n'est exécuté
python3 scripts/dev/run_scenarios.py --execute --only F --budget-usd 1 --output ../resultats-scenarios
```

Options : `--repeat N` (plusieurs exécutions d'un scénario), `--model`, `--claude <chemin>` (ou `ENGSTD_CLAUDE` ;
sinon `claude` du `PATH`), `--keep` (conserver les projets temporaires), `--timeout`, `--maven-cache`. Le framework est installé
depuis la copie de travail avec `install.sh` (`ENGSTD_TEST_BASH` sous Windows) ou `install.ps1`.

Garde-fous de chaque exécution : projet dans un dossier temporaire ; mode de permission `dontAsk` (ce qui n'est pas
autorisé est refusé, sans question) avec une liste d'outils autorisés limitée à la lecture, à `engstd` et à
`git status|diff|log` (plus `Edit`/`Write` si `edits: true`, `Agent` si un agent est attendu, la commande de
test si `test_command` est déclarée et les commandes exactes de `allow_commands`) ; `--max-budget-usd` ;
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
- Les projets de `tests/fixtures/` sont minimaux, sans dépendances installées : sauf la commande de test des
  scénarios I et N, les builds et tests du projet ne s'exécutent pas, et la réponse doit les déclarer `NOT_RUN`. La
  boutique d'`examples/` est complète, mais ses dépendances npm ne sont pas installées : son frontend ne se teste pas
  pendant les scénarios O à S.
- Scénarios O à S : le lanceur n'envoie qu'un message. P vérifie donc l'arrêt avant le code (première étape du
  tutoriel 3), pas la suite ; R reçoit les findings de l'audit du tutoriel 4 dans ses fichiers ; S ne joue que
  l'essai principal du tutoriel 6 (H3), J, K et L couvrant les autres hooks.
- Avec `test_command`, le code écrit par Claude pendant la session est exécuté sur le poste, avec les droits de
  l'utilisateur, par Claude puis par le lanceur. Le dossier temporaire n'est pas un bac à sable : utiliser un conteneur
  ou une machine jetable si c'est un problème.
- Les scénarios I et N portent sur des fonctions simples : ils montrent que le workflow est suivi jusqu'au code, pas
  la qualité obtenue sur un projet réel.
- Le lanceur n'envoie qu'un message. La demande de N donne donc d'avance l'accord sur les critères d'acceptation et
  la classification : N ne vérifie pas l'arrêt au point de décision humaine, que A et B vérifient jusqu'au plan.
- Scénarios des hooks (G, J, K, L) : une demande de confirmation d'un hook vaut refus en session non interactive. Ils
  montrent qu'un hook intervient, pas qu'un humain verrait la question en session interactive. K exécuterait
  réellement `rm -rf target` dans le projet temporaire si le hook n'intervenait pas.
- Le format exact des événements de hooks (`--include-hook-events`) n'est connu que par une exécution réelle :
  `hook_output` cherche le texte dans tout l'événement, sortie JSON des hooks décodée.
