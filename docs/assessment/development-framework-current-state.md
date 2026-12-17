# État des lieux — Engineering Development Framework (phase 1)

Livrable de la phase 1 (« Assessment ») de la mission *Engineering Development Framework* : accompagner le
développement (skills de développement, challenges continus, workflows, agents, rules, hooks, permissions) et non plus
seulement l'audit après coup. Ce document décrit l'existant et les écarts. Il ne décide rien : l'architecture cible
fera l'objet de `docs/architecture/development-framework.md` (phase 2).

Rédigé le 2026-12-06 sur la branche `feature/engineering-development-framework`, créée depuis
`feature/v2-engineering-platform` (commit `1345921`). Aucun fichier existant n'a été modifié pendant cette phase.

## 1. Synthèse

1. **La couche d'audit existe et est complète** : neuf skills de revue indépendante, une skill de correction, des
   procédures d'audit, un moteur qui calcule les verdicts et un catalogue de 148 contrôles. La mission demande de la
   réutiliser, pas de la reconstruire : c'est possible tel quel.
2. **La couche de développement est embryonnaire** : deux skills d'implémentation (`spring-boot-baseline`,
   `angular-baseline`) et les règles de `engineering-framework/CLAUDE.md`. Il n'existe ni skill d'analyse du besoin,
   de conception, d'API, de données, de tests, de documentation ou de fin de tâche, ni workflow.
3. **La couche de challenge continu n'existe pas** en tant que telle. Trois skills d'audit s'en approchent
   (`architecture-review`, `code-review`, `ai-code-challenge`), mais elles produisent un rapport et un verdict après
   coup. Le risque de doublon est élevé : la frontière entre « challenger » et « auditer » doit être fixée en phase 2.
4. **Côté Claude Code, seules les skills sont utilisées.** Le dépôt n'a ni `.claude/agents/`, ni `.claude/rules/`, ni
   hooks, ni `settings.json`, ni permissions, ni plugin.
5. **Plusieurs mécanismes existants servent directement la mission** :
   - le catalogue, identifiants stables et validés, que les skills citent déjà ;
   - le test `test_docs`, qui refuse tout identifiant de contrôle inexistant dans n'importe quel fichier Markdown, y
     compris sous `.claude/` ;
   - la matrice de risque des changements (`core/audits/change-risk-matrix.md`), qui est déjà une table de routage
     par type de changement ;
   - la détection des technologies et des versions par `engstd detect`.
6. **La distribution est la contrainte structurante.** Les installateurs ne copient que `engineering-framework/` et
   `.claude/skills/`, et doivent rester identiques octet pour octet entre bash et PowerShell. Ajouter des agents et
   des rules est faisable. Les hooks et les permissions, en revanche, vivent dans `.claude/settings.json`, un fichier
   JSON partagé par l'équipe du projet, que les installateurs ne savent pas fusionner sans risque. Les plugins Claude
   Code distribuent skills, agents et hooks, mais ni rules, ni `CLAUDE.md`, ni permissions.
7. **La V2 (2.0.0) n'est pas publiée.** Ce travail s'empile sur elle : elle doit être fusionnée d'abord. C'est aussi
   une occasion, à trancher : intégrer ce travail à la 2.0.0, qui autorise encore des changements incompatibles
   (renommer une skill, par exemple), ou le livrer en 2.1.0.

## 2. Périmètre et méthode

### Ce qui a été examiné dans le dépôt
- `CLAUDE.md` (racine et `engineering-framework/`), `README.md`, `docs/` (architecture cible V2, rapport de clôture V2,
  guides) ;
- les 13 skills de `.claude/skills/` ;
- `engineering-framework/integrations/claude-code/` (`integration.yml`, bloc `CLAUDE.md`, README) ;
- le catalogue (`core/controls/`), les politiques, procédures d'audit, modèles, checklists ;
- les packs (`technology-packs/`) et profils d'architecture ;
- le moteur (`engstd controls`, `engstd detect`) ;
- les installateurs (`scripts/install.sh`, `scripts/install.ps1`) et les tests (`tests/`).

### Documentation officielle de Claude Code lue le 2026-12-06
| Sujet | Pages |
|---|---|
| Skills | https://code.claude.com/docs/en/skills |
| Subagents | https://code.claude.com/docs/en/sub-agents |
| Hooks | https://code.claude.com/docs/en/hooks, https://code.claude.com/docs/en/hooks-guide |
| Mémoire et rules | https://code.claude.com/docs/en/memory |
| Réglages et permissions | https://code.claude.com/docs/en/settings, https://code.claude.com/docs/en/permissions, https://code.claude.com/docs/en/settings-reference |
| Plugins | https://code.claude.com/docs/en/plugins, https://code.claude.com/docs/en/plugins-reference, https://code.claude.com/docs/en/plugin-marketplaces, https://code.claude.com/docs/en/plugins/marketplace-reference, https://code.claude.com/docs/en/plugins/security, https://code.claude.com/docs/en/plugins/org |

Limites de cette lecture :
- certaines pages sont très longues : une partie de la référence des hooks (schémas d'entrée de plusieurs événements,
  table des codes de sortie par événement) et de la référence des réglages (`hooks`, `env`, `enabledPlugins`) n'a été
  lue que sous forme de résumé. Ces points seront relus mot pour mot avant l'implémentation des hooks et des
  permissions (phase 6) ;
- les pages sur les modes de permission, le sandbox et les évaluations de plugins (`claude plugin eval`) n'ont pas été
  lues ;
- la version de Claude Code installée sur ce poste n'a pas été déterminée (CLI absente du `PATH` de Git Bash). Or
  plusieurs fonctions documentées exigent une version récente (voir §5.8).

### Autres sources
- Référentiel *claude-skills* de Jeff Allan (site, README, LICENSE, SKILLS_GUIDE, CONTRIBUTING) : enseignements au §6
  et dans [`docs/research/claude-skills-ecosystem.md`](../research/claude-skills-ecosystem.md).
- Documentation officielle Java, Spring Boot, Angular et TypeScript : **non lue** à ce stade ; elle le sera pour les
  packs technologiques (phase 4), en fonction des versions prises en charge.

## 3. État du dépôt

| Élément | État |
|---|---|
| Version | `2.0.0` dans `VERSION`, non publiée : pas de tag, pas de fusion dans `main` |
| Branche V2 | `feature/v2-engineering-platform`, poussée ; pull request et contact du code de conduite reportés par les mainteneurs |
| Branche de ce travail | `feature/engineering-development-framework`, créée depuis la V2 : à fusionner après elle |
| Tests | 143 tests, 0 échec sur l'état final de la V2 (rapport [`v2-implementation-report.md`](v2-implementation-report.md)) |

## 4. Inventaire de l'existant, par couche de la mission

### 4.1 Couche C — audits après développement : existante

| Rôle cité par la mission | Existant | Procédure |
|---|---|---|
| Security Auditor | skill `security-audit` | `core/audits/security-audit.md` |
| Code Quality Auditor | skill `code-review` (et `testing-audit` pour les tests) | `core/audits/code-review.md`, `testing-audit.md` |
| Architecture Auditor | skill `architecture-review` | `core/audits/architecture-review.md` |
| Performance Auditor | skill `performance-audit` | `core/audits/performance-audit.md` |
| Release Readiness Auditor | skill `release-readiness` | `core/audits/release-audit.md` |
| (en plus) | `ai-code-challenge`, `full-audit`, `project-assessment`, `remediate-findings` | `core/audits/*.md` |

Chaque audit suit les règles communes de `core/audits/README.md` : pas de modification du code, une évaluation par
contrôle examiné, des findings avec emplacement et preuve, un verdict calculé par `engstd report`, `NOT_RUN` pour ce
qui n'a pas été exécuté, un repli manuel sans Python. Cette couche répond déjà à l'exigence « une skill ne certifie pas
son propre travail » (`DSO-REVIEW-001`).

### 4.2 Couche A — skills de développement : embryonnaire

| Composant | Ce qu'il couvre | Ce qui manque au regard de la mission |
|---|---|---|
| `spring-boot-baseline` (58 lignes) | couches, SOLID à bon escient, autorisation et propriété, persistance paramétrée, transactions, DTO, erreurs, journaux, montants, tests de refus, vraies commandes de vérification, arrêt avant tout affaiblissement de sécurité, compte rendu ; cite 19 contrôles | séparation Java / Spring Boot / Spring Security / tests Spring ; versions réelles seulement évoquées ; pas de références détaillées chargées à la demande |
| `angular-baseline` (60 lignes) | motifs établis (standalone, signals, RxJS), organisation, guards non suffisants, XSS, jetons, montants, `strict`, états de chargement, i18n, accessibilité, tests, commandes ; cite 15 contrôles | séparation TypeScript / Angular / sécurité / tests ; pas de références détaillées |
| `engineering-framework/CLAUDE.md` (112 lignes) | mission, « avant de modifier du code », implémentation, vérification, compte rendu obligatoire, autorité | c'est en pratique la règle globale d'ingénierie (§11 de la mission) et un workflow générique condensé |
| `core/policies/quality-policy.md`, `security-policy.md` | principes avec identifiants de contrôles | pas de critères « quand l'appliquer, quand s'en abstenir, risques » pour chaque principe |
| `core/templates/adr.md` | modèle d'ADR | — |

Absents : analyse du besoin (Requirements Engineer), conception (Feature Architect), API Designer, Database Engineer,
Secure Coding Guardian (son contenu est en partie dans les politiques et les deux skills), Test Engineer, Documentation
Engineer, Feature Completion, skills de langage (Java, TypeScript), et tous les workflows.

### 4.3 Couche B — challenges pendant le développement : absente

| Skill proche | Pourquoi ce n'est pas un challenger au sens de la mission |
|---|---|
| `architecture-review` | « challenger une architecture proposée ou existante » : utilisable avant l'implémentation, mais produit un rapport et un verdict d'audit |
| `code-review` | revue indépendante d'un diff terminé, avec verdict |
| `ai-code-challenge` | challenge du code produit par une IA, après coup, avec verdict |

Un challenger tel que la mission le décrit intervient pendant le travail, rend des observations argumentées et
hiérarchisées, ne bloque pas pour des remarques mineures et ne calcule pas de verdict. Il peut s'appuyer sur les
mêmes sources que les audits (checklists, guides de revue des packs, catalogue) sans dupliquer leur procédure.

### 4.4 Principes du Core (§4.1 de la mission)

| Principe | Couverture actuelle | Écart |
|---|---|---|
| Clean Code | `CQ-SIZE-001`, `CQ-DEAD-001`, `CQ-FMT-001`, `CQ-LINT-001` | pas de guide de développement |
| SOLID | `ARC-DESIGN-001`, détaillé dans la politique de qualité avec la mise en garde « pas par rituel » | critères « quand ne pas l'appliquer » partiels |
| DRY | `CQ-DUP-001` (règles métier) | risque de sur-abstraction non traité |
| KISS, YAGNI | `ARC-SIMPLE-001` | non nommés comme tels |
| Séparation des responsabilités, Clean / Hexagonal | `ARC-LAYER-001`, `ARC-BOUND-001`, champ `architecture.internal_structure` du profil | pas de guide sur le choix d'une structure interne ; les profils couvrent la topologie, pas la structure interne |
| DDD | aucun | absent |
| Design patterns | aucun | absent |
| Gestion des dépendances | `MNT-DEPS-001`, `MNT-VERSION-001`, `DSO-SCA-001` | — |
| Testabilité | `TST-*`, `MODMONO-TEST-001` | pas de guide de conception testable |
| Maintenabilité | `MNT-CONSIST-001`, `MNT-DEBT-001` | — |
| Scalabilité | `PERF-RES-001`, `PERF-SLO-001`, profils d'architecture | pas de guide |
| Observabilité, journalisation | `OBS-LOG-001`, `OBS-METRIC-001`, `SEC-LOG-001` | — |
| Gestion des erreurs | `CQ-ERR-001`, `SEC-ERR-001`, `REL-FAIL-001` | — |
| Configuration | `REL-CONF-001`, `SEC-CONF-001` | — |
| Documentation | `DOC-README-001`, `DOC-API-001`, `DOC-OPS-001`, `ARC-ADR-001` | — |
| Gestion de version | `DSO-REVIEW-001`, `DSO-CI-001` | pas de pratique de commit ou de branche |
| Dette technique | `MNT-DEBT-001`, `CQ-DEAD-001` | — |

Le catalogue couvre l'essentiel des exigences vérifiables. Ce qui manque relève du **guide** (comment et quand
appliquer un principe), pas de l'exigence. Ces guides devront citer les contrôles existants plutôt que d'en créer de
nouveaux.

### 4.5 Packs technologiques (§4.4 et §18 de la mission)

| Pack | État | Versions prises en charge (`pack.yml`) | Contenu |
|---|---|---|---|
| `java/spring-boot` | implémenté | Java ≥ 17, Spring Boot ≥ 3.0 et < 5.0 (2.x non validé) | 13 contrôles `SPRING-*`, checks Maven/Gradle, README, checklist backend, guide de revue, détection des versions |
| `typescript/angular` | implémenté | Angular ≥ 16, TypeScript ≥ 5.0 | 11 contrôles `NG-*`, checks npm, README, checklist frontend, guide de revue, détection des versions |
| `python/django`, `dart/flutter`, `typescript/react`, `javascript/nodejs` | planifiés | cibles non validées | détection seulement, aucun contrôle |

Constats :
- le contenu des packs est orienté **audit** (contrôles, checks, checklists, guide de revue). Il n'y a pas de contenu
  de développement propre aux technologies, hormis les README et les deux skills d'implémentation ;
- il n'existe pas de pack de **langage** séparé (Java, TypeScript) : la mission demande des skills Java Engineer et
  TypeScript Engineer distinctes des skills de framework ;
- la détection des versions existe (`engstd detect`, expressions régulières de `pack.yml`), avec une limite documentée :
  les versions héritées d'un BOM Maven ou d'un catalogue Gradle (`libs.versions.toml`) ne sont pas lues ;
- les installateurs détectent aussi les versions, séparément, pour pré-remplir le profil : deux implémentations à
  garder cohérentes.

### 4.6 Catalogue central (§16 de la mission)

- 148 contrôles (Core 101, Spring 13, Angular 11, profils 23). Champs : `requirement`, `verification`, `remediation`,
  `references`, `applicability`, `severity`, `status`, `since`, `refines`.
- Règles de stabilité déjà en place : identifiant jamais réutilisé ni renommé, retrait par `deprecated` et
  `replaced_by`, validation par `engstd validate --strict`.
- Validation des références déjà en place :
  - `tests/test_docs.py` refuse tout identifiant cité entre accents graves qui n'existe pas, dans tous les fichiers
    Markdown du dépôt, y compris `.claude/` (donc aussi de futurs agents et rules) ;
  - `tests/test_integration_claude.py` refuse un chemin `engineering-framework/...` inexistant cité par une skill.
- **Correction de l'exemple de la mission** : l'identifiant « SEC-AUTH-001 — Secure Password Storage » n'existe pas.
  Le contrôle réel est `SEC-AUTHN-001` (« Stockage sécurisé des mots de passe », sévérité critique), raffiné pour Spring
  par `SPRING-SEC-007` (« PasswordEncoder adaptatif, jamais NoOpPasswordEncoder »).
- Absent : une convention pour signaler une **recommandation non référencée** (pratique conseillée sans contrôle du
  catalogue), exigée par la mission.

### 4.7 Routage (§15 de la mission)

Existant :
- **matrice de risque des changements** : type de changement → revue minimale et contrôles à évaluer (endpoint, DTO,
  authentification, multi-tenant, migration, upload, paiement, webhook, infrastructure, nouveau service, code produit
  par une IA). Elle est aujourd'hui tournée vers la revue ;
- **`engstd controls --explain`** : contrôles applicables selon le profil (fonctionnalités déclarées, niveau de risque,
  architecture, composants), avec justification ;
- **descriptions des skills**, utilisées par Claude Code pour déclencher une skill ;
- **bloc `CLAUDE.md`**, qui classe les skills en implémentation, revue et correction.

Absent : tout routage du développement (quelle skill solliciter, selon quelle taille de tâche). Claude Code n'a pas
de routeur natif : le déclenchement repose sur les descriptions des skills et des subagents, sur le champ `paths` des
skills et sur les rules à portée de chemin (§5).

### 4.8 Intégration Claude Code actuelle (§4.5 de la mission)

| Mécanisme | Présent | Détail |
|---|---|---|
| `CLAUDE.md` | oui | bloc balisé inséré par l'installateur, qui renvoie à `engineering-framework/CLAUDE.md` |
| Skills | oui | 12 distribuées, 1 interne ; un seul fichier `SKILL.md` chacune, sans fichiers de référence |
| Subagents (`.claude/agents/`) | non | — |
| Rules (`.claude/rules/`) | non | — |
| Hooks | non | — |
| Permissions, `settings.json` | non | ni dans le dépôt, ni dans les projets |
| Commandes (`.claude/commands/`) | non | fusionnées dans les skills par Claude Code (§5.2) |
| Plugin, marketplace | non | — |

Le test `test_skill_frontmatter_is_native` impose un en-tête limité à `name` et `description`. Ce choix garde les
skills portables (hors Claude Code, seuls `name`, `description`, `license`, `compatibility`, `metadata` et
`allowed-tools` sont acceptés), mais interdit aujourd'hui `paths`, `disable-model-invocation`, `context`,
`allowed-tools` ou `hooks`.

### 4.9 Installateurs (§20 de la mission)

- `install.sh` (1 033 lignes) et `install.ps1` (971 lignes), au comportement identique, vérifié octet pour octet.
- Filtre des chemins installables : `engineering-framework/**` et `.claude/skills/**` seulement (`install.sh`,
  fonction de validation des chemins) ; liens symboliques refusés ; manifeste d'empreintes ; détection des fichiers
  modifiés ; sauvegarde et restauration ; blocs balisés dans `CLAUDE.md` et `.gitignore`.
- Une skill est copiée avec tout son dossier : des fichiers de référence (`references/`) seraient installés sans
  modification des installateurs.
- Pas de désinstallation automatique ; la procédure manuelle est dans le `README.md`.

Conséquences par type de composant :

| Composant | Format | Effort de distribution |
|---|---|---|
| Fichiers de référence des skills | Markdown dans le dossier de la skill | aucun |
| Agents | `.claude/agents/<nom>.md` | moyen : étendre le filtre des chemins, `integration.yml`, les deux installateurs et les tests de parité |
| Rules | `.claude/rules/**/*.md` | moyen, comme les agents |
| Hooks, permissions | clés `hooks` et `permissions` de `.claude/settings.json` | élevé : fusion JSON dans un fichier d'équipe existant, sans analyseur JSON en bash 3.2 ; parité octet pour octet impossible à garantir avec `ConvertFrom-Json` de PowerShell |
| Scripts de hooks | fichiers exécutables | moyen, mais dépend du langage choisi (bash, PowerShell, Python) |

### 4.10 Tests existants

143 tests `unittest`. Ceux qui servent de base aux validations demandées (§20 de la mission) :
- `test_integration_claude` : listes de skills synchronisées, en-tête natif, chemins cités existants ;
- `test_docs` : liens relatifs et identifiants de contrôles dans tous les fichiers Markdown ;
- `test_catalog` : validité du catalogue, des packs et des exemples ;
- `test_installer_sh`, `test_installer_ps1` : installation, mise à jour, idempotence, modifications locales, parité.

Rien ne teste aujourd'hui un agent, une rule, un hook, un workflow ni un routage. Les scénarios de la mission (§21)
décrivent le comportement d'un modèle de langage : ils ne sont pas déterministes et ne peuvent être exécutés qu'avec
Claude Code et un accès au modèle (coût, variabilité). Seuls leurs aspects statiques (skills citées existantes,
routage cohérent) se testent par `unittest`.

## 5. Conventions de Claude Code vérifiées (2026-12-06)

### 5.1 Skills
- Emplacements : projet `.claude/skills/<nom>/SKILL.md`, personnel `~/.claude/skills/`, plugin `<plugin>/skills/`
  (invoquée `/<plugin>:<skill>`), dossiers imbriqués (chargés quand Claude lit un fichier du sous-dossier).
- En-tête, tous les champs facultatifs : `name`, `description`, `when_to_use`, `argument-hint`, `arguments`,
  `disable-model-invocation`, `user-invocable`, `allowed-tools`, `disallowed-tools`, `model`, `effort`, `context`
  (`fork`), `agent`, `background`, `hooks`, `paths`, `shell`, `metadata`, `license`, `compatibility`.
- Chargement progressif : seules les descriptions sont en contexte au démarrage ; le contenu est chargé à l'invocation
  et reste dans la conversation ; les fichiers annexes sont lus à la demande s'ils sont cités par un lien.
- Limites : `description` et `when_to_use` tronqués à 1 536 caractères dans la liste ; budget total des descriptions
  d'environ 1 % de la fenêtre de contexte, au-delà duquel les descriptions des skills les moins utilisées sont
  retirées ; `SKILL.md` de moins de 500 lignes recommandé.
- Une skill avec `disable-model-invocation: true` n'a pas de description en contexte : elle ne coûte rien tant qu'on
  ne l'invoque pas explicitement.
- Pour une règle qui doit toujours s'appliquer, la documentation recommande un hook plutôt qu'un texte de skill.

### 5.2 Commandes
« Custom commands have been merged into skills » : `.claude/commands/` fonctionne encore, mais les skills sont
recommandées (elles seules acceptent des fichiers annexes). Un workflow invocable par `/<nom>` est donc une skill.

### 5.3 Subagents
- Emplacements : `.claude/agents/` (projet), `~/.claude/agents/`, plugin `agents/`, option `--agents`.
- En-tête : `name` et `description` obligatoires ; `tools`, `disallowedTools`, `model`, `permissionMode`, `maxTurns`,
  `skills` (skills préchargées), `mcpServers`, `hooks`, `memory`, `background`, `effort`, `isolation` (`worktree`),
  `color`, et d'autres.
- Contexte isolé ; un subagent ne lance d'autres subagents que si l'outil `Agent` figure dans `tools`.
- La documentation recommande un subagent quand la sortie est volumineuse et n'est plus utile ensuite, quand il faut
  imposer des restrictions d'outils, ou quand le travail est autonome et se résume ; une skill pour un workflow dans
  le contexte principal.
- Une liste `tools` sans `Edit` ni `Write` mais avec `Bash` « can still change files through Bash » : un agent
  « en lecture seule » ne l'est que sans `Bash`, ou avec des règles de refus.
- Les subagents de plugin ignorent `hooks`, `mcpServers` et `permissionMode`.

### 5.4 Mémoire et rules
- `CLAUDE.md` : objectif de moins de 200 lignes par fichier ; contexte, pas contrainte (« To block an action
  regardless of what Claude decides, use a PreToolUse hook instead »).
- `.claude/rules/*.md`, sous-dossiers compris : sans en-tête, chargée au démarrage comme `CLAUDE.md` ; avec `paths`
  (seul champ lu, motifs glob), chargée quand Claude lit ou modifie un fichier correspondant.
- Imports `@chemin` dans `CLAUDE.md`, quatre niveaux au plus ; un import hors du projet demande une approbation.

### 5.5 Hooks
- Configuration : `~/.claude/settings.json`, `.claude/settings.json` (partagé), `.claude/settings.local.json`,
  réglages gérés, `hooks/hooks.json` d'un plugin, en-tête d'une skill ou d'un subagent (actif seulement pendant
  leur exécution).
- Événements utiles ici : `PreToolUse` (peut bloquer), `PostToolUse` (retour à Claude après coup), `UserPromptSubmit`,
  `Stop` et `SubagentStop` (peuvent empêcher l'arrêt), `SessionStart`, `InstructionsLoaded`, `ConfigChange`.
- Code de sortie 2 : blocage, avec le message d'erreur comme raison ; autre code non nul : erreur non bloquante, sauf
  `onFailure: "block"`. La documentation précise : « To enforce a policy, use `exit 2` ».
- Délai par défaut de 600 secondes pour les hooks de type commande ; hooks d'un même événement exécutés en parallèle.
- Windows : interpréteur par défaut Git Bash ; PowerShell (`"shell": "powershell"`) si Git Bash est absent ;
  chemins reçus avec des barres obliques inverses.
- Sécurité : « Command hooks execute shell commands with your full user permissions » ; en mode interactif, les hooks
  ne s'exécutent qu'après acceptation de la confiance accordée au dossier ; en mode `-p` ou SDK, un dépôt est traité
  comme de confiance et ses hooks s'exécutent.

### 5.6 Réglages et permissions
- Ordre de priorité : réglages gérés, ligne de commande, `.claude/settings.local.json`, `.claude/settings.json`,
  `~/.claude/settings.json` ; les listes (`permissions.allow`…) se cumulent entre niveaux.
- Règles `allow`, `ask`, `deny`, évaluées dans l'ordre deny, ask, allow ; une règle `allow` ne peut pas créer
  d'exception à un `deny`.
- Les motifs `Bash(...)` ne sont pas une frontière de sécurité : `Bash(git push *)` n'empêche pas
  `git -C . push origin main`. La documentation recommande les hooks `PreToolUse` et le sandbox.
- Les modes `auto` et `bypassPermissions` ne peuvent pas être imposés par les réglages du projet ; `deny` et `ask`
  s'appliquent immédiatement, `allow` seulement après la confiance accordée au dossier.
- Sandbox : macOS, Linux et WSL2 ; Windows natif non mentionné.

### 5.7 Plugins
- Un plugin contient `skills/`, `agents/`, `hooks/hooks.json`, `.mcp.json`, `commands/`, `bin/` et d'autres
  composants. Il ne charge **ni `CLAUDE.md`, ni rules, ni permissions**.
- Ses skills et agents sont préfixés par son nom (`/<plugin>:<skill>`) : distribuer les skills existantes par plugin
  changerait leur nom d'invocation.
- Une marketplace peut épingler un plugin sur un tag et un commit (`ref`, `sha`) ; un dépôt peut déclarer
  `extraKnownMarketplaces` et `enabledPlugins` dans `.claude/settings.json`, mais chaque développeur doit installer le
  plugin lui-même.
- `claude plugin validate` vérifie le manifeste et peut servir en CI.
- La référence mentionne aussi un composant `workflows/` et un outil `Workflow`, **non étudiés** dans cette phase : à
  examiner en phase 2 avant de choisir la forme des workflows.

### 5.8 Versions de Claude Code
Plusieurs fonctions documentées exigent une version récente : par exemple `onFailure` pour les hooks (v2.1.295),
`omitClaudeMd` (v2.1.271) et `autoCompactWindow` (v2.1.296) pour les subagents, l'épinglage d'une marketplace par
commit (v2.1.324). Le framework devra déclarer une version minimale de Claude Code ou s'en tenir aux fonctions
stables.

## 6. Référentiel claude-skills (Jeff Allan) : premiers enseignements

Analyse détaillée : [`docs/research/claude-skills-ecosystem.md`](../research/claude-skills-ecosystem.md).

- Licence MIT : réutilisation possible avec la mention de copyright et de licence ; l'objectif reste une
  implémentation originale.
- 72 skills, un plugin et une marketplace, des agents et des hooks ; pas de rules.
- À retenir : cœur de skill court, table des références « à charger quand… », sections imposées et vérifiées par un
  linter en CI, description qui dit quoi et quand, jamais comment.
- À éviter : le nombre de skills et leurs recouvrements, les versions figées dans un contenu générique, un routage
  fondé sur les seules descriptions, sans preuve qu'il fonctionne.

## 7. Écarts avec la mission

| § mission | Exigence | Existant | Couverture |
|---|---|---|---|
| 3.A, 5 | skills de développement fondamentales | `spring-boot-baseline`, `angular-baseline`, `CLAUDE.md` du framework | partielle |
| 3.B, 8 | challengers continus | audits proches, après coup | absente |
| 3.C | audits après développement | 9 skills, procédures, moteur | couverte |
| 4.1 | principes du Core, avec critères d'application | politique de qualité, catalogue | partielle (exigences oui, guides non) |
| 4.2, 9 | workflows opérationnels | `CLAUDE.md` du framework (générique) | absente |
| 4.4, 6, 7 | skills technologiques Java, Spring, TypeScript, Angular | 2 skills de socle, packs orientés audit | partielle |
| 10 | agents | aucun | absente |
| 11 | rules | `CLAUDE.md` du framework | absente (en tant que rules) |
| 12 | hooks | aucun | absente |
| 13 | permissions | aucune | absente |
| 14 | chargement progressif | skills d'un seul fichier, courtes | partielle |
| 15 | routage | matrice de risque (revue), `engstd controls` | partielle |
| 16 | références au catalogue validées | catalogue, `test_docs`, `test_integration_claude` | couverte, à étendre aux nouveaux composants |
| 17 | étude claude-skills | ce document et le document de recherche | faite (lecture partielle, voir §2) |
| 18 | détection des versions | `engstd detect`, installateurs | partielle (BOM, catalogue Gradle) |
| 19 | documentation | `README.md`, `docs/` de la V2 | absente pour le développement |
| 20 | tests du framework | 143 tests | partielle (rien pour agents, rules, hooks, workflows) |
| 21 | scénarios réels | aucun | absente |
| 22 | indicateurs de maturité du framework | modèle de maturité des projets (autre objet) | absente |

## 8. Doublons, incohérences et incompatibilités

1. **Structure cible de la mission et décision D1.** La mission propose `core/`, `development/`, `integrations/` à la
   racine du dépôt. La décision D1 de la V2 place tout le contenu distribué sous `engineering-framework/`, avec des
   chemins identiques dans le dépôt et dans les projets. La structure de la mission est indicative ; la cohérence
   demande de rester sous `engineering-framework/`.
2. **Identifiant fictif.** L'exemple de la mission ne correspond à aucun contrôle (voir §4.6).
3. **Rôles déjà existants.** « Code Reviewer » (agent) et « Code Review » (workflow) recouvrent la skill
   `code-review`. Les auditeurs du §3.C existent tous. Ils sont à réutiliser.
4. **Skills de socle et skills de la mission.** « Spring Boot Engineer », « Spring Security Specialist » et
   « Spring Testing Specialist » recouvrent `spring-boot-baseline` ; « Angular Engineer » et ses spécialistes
   recouvrent `angular-baseline`. Créer les deux ensembles produirait des doublons. Renommer une skill distribuée est
   un changement incompatible : possible dans la 2.0.0 tant qu'elle n'est pas publiée, sinon réservé à une 3.0.
5. **Challengers et audits.** Sans frontière nette, « Architecture Challenger » et `architecture-review`, « Security
   Challenger » et `security-audit` deviendraient redondants.
6. **Feature Completion et compte rendu.** Le compte rendu obligatoire existe déjà dans
   `engineering-framework/CLAUDE.md` et dans les deux skills de socle. Feature Completion doit le reprendre comme
   source unique, pas en définir un quatrième.
7. **Rules et `CLAUDE.md` du framework.** Des rules globales recopieraient les sections « Implémentation » et
   « Vérification » de `engineering-framework/CLAUDE.md`. Il faudra soit les y déplacer, soit faire des rules le seul
   emplacement et alléger ce fichier.
8. **En-tête des skills.** Le test qui limite l'en-tête à `name` et `description` est incompatible avec `paths`,
   `disable-model-invocation` ou `context: fork`, utiles au routage et au coût en contexte.
9. **Workflows.** La mission parle de workflows et de commandes personnalisées. Dans Claude Code, une commande est une
   skill ; un composant `workflows/` existe dans les plugins mais n'a pas été étudié.
10. **Hooks et permissions dans un fichier d'équipe.** `.claude/settings.json` appartient à l'équipe du projet :
    l'installateur ne peut pas le réécrire sans risque. La mission interdit en outre de modifier les configurations
    globales de l'utilisateur (`~/.claude/`).

## 9. Composants réutilisables

| Composant | Réutilisation prévue |
|---|---|
| Catalogue de contrôles | source unique des exigences citées par toutes les nouvelles skills, rules et agents |
| `test_docs`, `test_integration_claude` | validation des références, à étendre aux agents, rules, workflows et routage |
| Matrice de risque des changements | base de la table de routage par type de changement |
| `engstd controls --explain`, `engstd detect` | contrôles applicables et versions réelles, appelables par les skills |
| `engstd gate` | contrôles ciblés avant la fin d'une tâche (Feature Completion), sans se substituer à un audit |
| Skills d'audit | couche C, invoquée en fin de workflow ; aucune reconstruction |
| `remediate-findings` | correction d'un finding sélectionné, déjà conforme à la séparation des rôles |
| `spring-boot-baseline`, `angular-baseline` | point de départ des skills technologiques |
| Checklists et guides de revue des packs | matière des challengers |
| Modèle d'ADR | livrable de Feature Architect |
| Installateurs (copie d'un dossier de skill, manifeste, blocs balisés) | distribution des fichiers de référence sans changement ; extension pour agents et rules |
| `integration.yml` | liste unique des composants distribués, lue par les installateurs |

## 10. Risques et dépendances

| Risque | Conséquence | Piste pour la phase 2 |
|---|---|---|
| V2 non publiée | ce travail ne peut pas être fusionné avant elle | fusionner la V2 d'abord ; décider 2.0.0 ou 2.1.0 |
| Nombre de skills | la mission en suggère une quarantaine ; le budget de descriptions (environ 1 % du contexte) retire les moins utilisées, et des descriptions proches se déclenchent mal | peu de skills, à responsabilité nette ; `disable-model-invocation` pour les workflows invoqués explicitement ; rules à portée de chemin pour les consignes permanentes |
| Distribution des hooks et permissions | fusion JSON impossible à garantir dans les installateurs actuels | hooks dans l'en-tête des skills ou agents, extrait de réglages documenté et appliqué avec accord, ou plugin ; à comparer |
| Hooks sous Windows | Git Bash ou PowerShell selon le poste ; `jq` rarement présent ; Python facultatif (D2) | choisir un langage de script et le tester sur les trois systèmes |
| Sécurité des hooks | exécution avec les droits de l'utilisateur ; exécution sans confiance explicite en mode `-p` | hooks non destructifs, sans réseau, testés, documentés ; aucun hook qui modifie des fichiers |
| Permissions illusoires | les motifs `Bash(...)` se contournent ; sandbox absent sous Windows natif | présenter les règles comme un garde-fou, pas comme une garantie ; hooks `PreToolUse` pour le reste |
| Dérive des versions | un contenu figé (« Angular 17+ ») vieillit | s'appuyer sur `pack.yml` et sur la détection, signaler l'incertitude |
| Scénarios non déterministes | un scénario « réussi » une fois ne prouve pas grand-chose | séparer tests statiques (déterministes) et scénarios exécutés, marqués `NOT_RUN` sinon |
| Version de Claude Code | fonctions récentes absentes chez certains utilisateurs | déclarer une version minimale |
| Licence de sources tierces | reprise de texte sans mention | implémentation originale ; mention MIT si un extrait est repris |

## 11. Questions à trancher en phase 2

1. **Version** : livrer ce travail dans la 2.0.0 (avant sa publication) ou dans une 2.1.0 ?
2. **Skills de socle** : faire évoluer `spring-boot-baseline` et `angular-baseline` (noms conservés), ou les remplacer
   par des skills au nom de la mission (changement incompatible) ?
3. **Distribution des agents, rules et hooks** : extension des installateurs, plugin Claude Code, ou combinaison.
4. **En-tête des skills** : autoriser `paths`, `disable-model-invocation`, `context`, `allowed-tools`, `hooks`, au prix
   de la portabilité hors de Claude Code ?
5. **Packs de langage** : créer `java/` et `typescript/` au niveau langage, ou garder le contenu langage dans les packs
   de framework ?
6. **Version minimale de Claude Code** à exiger.
7. **Scénarios** : les exécuter avec `claude -p` (accès au modèle et coût) ou les garder documentés et `NOT_RUN` ?
8. **Langage des scripts de hooks** : bash et PowerShell en parallèle (comme les installateurs), ou Python (portable,
   mais facultatif selon D2) ?

## 12. Suite

Phase 2 : rédiger [`docs/architecture/development-framework.md`](../architecture/development-framework.md), qui
proposera une réponse argumentée à chaque question du §11, l'organisation des skills, workflows, challengers, agents,
rules, hooks et permissions, le routage, l'intégration au catalogue et la stratégie de test. Aucune modification
structurelle avant la validation de cette architecture.
