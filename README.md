# Engineering Standards Platform

Cadre de gouvernance de la qualité et de la sécurité pour le développement assisté par IA : un **catalogue de
contrôles** versionné, des **packs technologiques**, des **profils d'architecture**, un **moteur de contrôle**
(`engstd`) qui calcule des verdicts à partir de preuves, et des **skills Claude Code** pour développer et auditer.

- Technologies prises en charge : **Java / Spring Boot / Spring Security** et **Angular / TypeScript**. Les packs
  Django, Flutter, React et Node.js sont **planifiés, non fonctionnels** : seuls les contrôles universels s'appliquent
  à ces composants.
- Architectures : monolithe, monolithe modulaire, microservices, hybride, serverless.
- Agent : Claude Code. Le catalogue, le moteur et les quality gates fonctionnent sans lui.

Ce framework ne constitue ni une certification ni une garantie d'absence de vulnérabilité. Le score de maturité est un
indicateur de pilotage.

## Essayer avant d'installer

[`examples/`](examples/README.md) contient une boutique de démonstration (Spring Boot et Angular, tests réussis,
profil déjà rempli) et sept tutoriels guidés : préparation, moteur, correction d'un bug, fonctionnalité, audit de sécurité,
correction d'un finding, garde-fous. Quelques défauts y sont placés volontairement pour que les audits aient quelque
chose à trouver. Le tout se fait sur une copie, sans toucher à vos projets.

## Démarrage rapide

1. **Installer** le framework dans le projet (ci-dessous).
2. **Compléter** `engineering-framework/project/project-profile.yml` : l'installateur renseigne les versions
   détectées ; la criticité, la classification des données, l'exposition, le modèle d'authentification et les
   responsables restent `REPLACE_ME` (« non défini », jamais une valeur) et doivent être décidés par un humain.
3. **Vérifier** la sélection des contrôles : `python3 engineering-framework/tools/engstd.py controls --explain`.
4. **Mesurer** : `python3 engineering-framework/tools/engstd.py gate` exécute les checks automatisés disponibles et
   produit un rapport dans `audits/`. Examiner les faux positifs sur une branche avant de rendre le gate bloquant.
5. **Auditer** : dans Claude Code, `/project-assessment` (état des lieux et maturité) ou `/full-audit`.
6. **Développer** : `/development-workflow <la tâche>` choisit la procédure et les skills adaptées
   ([guide du Development Framework](docs/development-framework/README.md), [exemples](docs/development-framework/examples.md)).
7. **Désigner** un responsable humain pour accepter les risques et autoriser la mise en production.

Prérequis : git ; bash (Linux, macOS, Git Bash) ou PowerShell 5.1 / 7 (Windows) pour l'installation ; Python 3.9 ou
plus récent et PyYAML (`python3 -m pip install -r engineering-framework/tools/requirements.txt`) pour le moteur.
Sans Python, l'installation fonctionne et les skills passent en mode manuel : ce qui exige le moteur est `NOT_RUN`.

## Installation

```bash
curl -fsSL https://raw.githubusercontent.com/suprac0de/engineering-standards/main/scripts/install.sh -o install.sh
bash install.sh --dry-run /chemin/du/projet   # simulation : rien n'est modifié
bash install.sh /chemin/du/projet
rm install.sh
```

```powershell
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/suprac0de/engineering-standards/main/scripts/install.ps1" -OutFile install.ps1
.\install.ps1 -TargetPath "C:\chemin\du\projet" -DryRun
.\install.ps1 -TargetPath "C:\chemin\du\projet"
Remove-Item install.ps1
```

L'installateur télécharge la **dernière version publiée** (tag `vX.Y.Z`). Tant qu'aucune version n'est publiée, il
installe la branche `main` et le signale comme non reproductible. `install.sh --help` (ou `-Help`) liste toutes les
options.

| Option (`install.sh`) | PowerShell | Rôle |
|---|---|---|
| `--version X.Y.Z` | `-Version` | installer cette version publiée |
| `--update` | `-Update` | passer à la dernière version publiée (sinon, la version verrouillée est réinstallée) |
| `--allow-major` | `-AllowMajor` | autoriser un changement de version majeure (ex. 1.x vers 2.x) |
| `--ref <branche\|tag>` | `-Ref` | installer une référence non publiée (préversion, test) |
| `--source <dossier>` | `-Source` | installer depuis une copie locale du dépôt (hors ligne) |
| `--expected-commit <sha>` | `-ExpectedCommit` | refuser l'installation si le commit obtenu diffère |
| `--packs <liste>` | `-Packs` | packs à installer (ex. `java/spring-boot`), ou `all` (défaut) |
| `--track-project-config` | `-TrackProjectConfig` | versionner `engineering-framework/project/` (nécessaire en CI) |
| `--dry-run` | `-DryRun` | afficher ce qui serait fait, sans rien modifier |
| `--on-modified abort\|keep\|overwrite` | `-OnModified` | fichiers du framework modifiés localement : arrêter (défaut), les conserver, ou les remplacer après sauvegarde |

Codes retour : `0` succès ; `1` échec avant écriture (téléchargement, intégrité) ; `2` usage ou prérequis ; `3`
fichiers modifiés localement ; `4` politique de version ; `5` échec pendant l'écriture, état initial restauré ; `6`
échec de la restauration. Miroir interne : variable `ENGSTD_INSTALL_REPO_URL` (`https://` ou `file://`).

### Ce que l'installation ajoute au projet

- `.claude/skills/<skill>/` : les 22 skills distribuées. Les autres skills du projet ne sont pas touchées.
- `.claude/agents/engineering-framework/` : 2 agents (`engineering-challenger`, `verification-runner`) ;
  `.claude/rules/engineering-framework/` : 6 rules à portée de chemin (Java et Spring, TypeScript, Angular, base de
  données, tests, sécurité). Les agents et rules propres au projet ne sont pas touchés.
- `engineering-framework/` : Core, packs, profils d'architecture, moteur, intégrations, et `project/` :
  - `project-profile.yml` : créé s'il manque, **jamais écrasé** ; versions et outils détectés pré-remplis ;
  - `framework.lock` : version, tag et commit installés.
- Un bloc balisé dans `CLAUDE.md` (qui importe `engineering-framework/CLAUDE.md`) et dans `.gitignore`
  (`engineering-framework/*`, skills, agents et rules distribués, `.claude/settings.local.json`, `audits/`). Le reste
  de ces fichiers n'est jamais modifié.

L'installation ne modifie aucun fichier de réglages de Claude Code. Hooks (secrets, commandes destructrices,
fichiers protégés, dépendances) et permissions `ask` proposés : `engstd claude-settings` en affiche la fusion,
`--write` l'applique après sauvegarde ([détails](engineering-framework/integrations/claude-code/README.md)).

Garanties : un fichier du framework modifié localement n'est jamais écrasé ni supprimé en silence ; chaque fichier
remplacé est sauvegardé dans `engineering-framework/.backups/<horodatage>/` ; en cas d'échec pendant l'écriture,
l'état initial est restauré automatiquement.

### Version verrouillée et mise à jour

Relancer l'installateur **réinstalle la version du verrou**, même si une version plus récente existe : toute l'équipe
et la CI utilisent la même. Pour changer de version : `--update` (dernière version publiée) ou `--version X.Y.Z`.
Un changement de version majeure exige `--allow-major` ; simuler d'abord avec `--dry-run`. Politique complète :
[`docs/development/versioning.md`](docs/development/versioning.md).

Depuis une installation 1.x : [`docs/getting-started/migration-1.x-to-2.0.md`](docs/getting-started/migration-1.x-to-2.0.md).

### Désinstaller

Aucune commande de désinstallation n'est fournie. À la main, depuis la racine du projet :

1. Sauvegarder `engineering-framework/project/` s'il contient des décisions à conserver (profil, exceptions, ADR
   d'acceptation de risque).
2. Si `engstd claude-settings --write` a été utilisé, retirer ses entrées :
   `python3 engineering-framework/tools/engstd.py claude-settings --remove --write` (ajouter `--shared` pour
   `.claude/settings.json`).
3. Supprimer `engineering-framework/`, `.claude/agents/engineering-framework/`, `.claude/rules/engineering-framework/`
   et, dans `.claude/skills/`, les dossiers des 22 skills listées ci-dessous.
4. Retirer de `CLAUDE.md` le bloc entre `<!-- engineering-framework:start -->` et `<!-- engineering-framework:end -->`,
   et de `.gitignore` le bloc entre `# engineering-framework:start` et `# engineering-framework:end`.
5. Les rapports dans `audits/` appartiennent au projet : les garder ou les supprimer selon vos règles.

## Skills (`.claude/skills/`)

| Skill | Rôle | Quand l'invoquer |
|---|---|---|
| `development-workflow` | Point d'entrée d'une tâche de développement : classe la tâche (type, taille, signaux), en déduit workflow, skills, audits et contrôles (`engstd route`) | au début de toute tâche de développement non triviale |
| `requirements-engineer` | Critères d'acceptation, cas limites, règles d'accès, questions ouvertes | avant de concevoir une tâche `standard` ou `complex` |
| `feature-architect` | Impacts, options comparées, solution, risques, stratégie de tests, ADR | avant d'implémenter une tâche `standard` ou `complex` |
| `api-designer` | Contrat d'API : sémantique HTTP, erreurs, autorisation par opération, pagination, compatibilité | avant d'implémenter un endpoint ou un DTO |
| `database-engineer` | Schéma, contraintes, index, migrations compatibles et réversibles | avant un changement de schéma ou de données |
| `secure-coding-guardian` | Pratiques de sécurité pendant l'écriture du code | sur un changement qui touche une frontière de confiance |
| `test-engineer` | Stratégie et écriture des tests : cas négatifs, refus d'accès, non-régression | pendant l'implémentation |
| `documentation-engineer` | Documentation d'API, de configuration, de déploiement, ADR | quand un comportement, un contrat ou la configuration change |
| `feature-completion` | Vérifications de fin de tâche, compte rendu de livraison, audits recommandés | avant de rendre une tâche |
| `engineering-challenge` | Challenger une décision ou un changement selon un angle (architecture, sécurité, conception, performance, tests, dette technique), sans verdict | pendant le développement, aux angles retenus par le routage |
| `spring-boot-baseline` | Implémenter du backend Java / Spring Boot / Spring Security selon le socle du framework | pendant l'écriture de code backend |
| `angular-baseline` | Implémenter du frontend Angular / TypeScript selon le socle du framework | pendant l'écriture de code frontend |
| `code-review` | Revue indépendante d'un diff ou d'une fonctionnalité | avant de fusionner |
| `security-audit` | Audit de sécurité (application, API, Spring Security, Angular, chaîne logicielle, déploiement) | avant de fusionner un changement sensible, avant une mise en production |
| `architecture-review` | Challenger une architecture, fitness functions, projet d'ADR | avant une décision structurante |
| `performance-audit` | Audit de performance (objectifs, accès aux données, ressources, budgets frontend) ; statique par défaut | sur un parcours critique, avant une montée en charge |
| `testing-audit` | Audit de la stratégie et de la qualité des tests | quand la confiance dans les tests est en question |
| `ai-code-challenge` | Challenger du code produit par une IA (API inventées, tests complaisants, hors-périmètre…) | sur tout changement largement écrit par un agent |
| `full-audit` | Audit complet de l'état actuel du projet, rapport consolidé | après l'installation, puis périodiquement |
| `project-assessment` | État des lieux : risque, contrôles applicables, preuves, maturité, plan d'amélioration | à l'adoption, puis à chaque jalon |
| `release-readiness` | Verdict de mise en production d'un commit ou d'un build précis | avant une mise en production |
| `remediate-findings` | Corriger des findings explicitement sélectionnés, avec tests de non-régression | après un audit |

Les skills de développement et les deux skills technologiques **préparent ou écrivent du code** et ne concluent
jamais à la conformité ; `engineering-challenge` **questionne** les décisions pendant le développement, sans verdict
ni modification ; `remediate-findings` corrige ce qu'on lui désigne ; les skills d'audit **évaluent** après coup sans
rien modifier. L'agent qui implémente ne s'auto-approuve jamais.

Agents (`.claude/agents/engineering-framework/`), proposés par `engstd route` et jamais obligatoires :
`engineering-challenger` applique un angle de challenge en lecture seule (un agent par angle pour une tâche
`complex`) ; `verification-runner` exécute les vérifications qu'on lui donne et en rend un résumé exact, sans rien
modifier. Ni l'un ni l'autre ne tient lieu de revue indépendante.

Guides d'utilisation, exemples et dépannage : [`docs/development-framework/`](docs/development-framework/README.md).

Utilisation : taper `/nom-de-la-skill` dans Claude Code, **avec un périmètre** (un module, un diff, « le backend »).
Parcours type d'une fonctionnalité : `development-workflow` (classification et routage) → skills de développement
retenues et `spring-boot-baseline` / `angular-baseline` → `engineering-challenge` sur les angles retenus →
`feature-completion` → `code-review` (et
`ai-code-challenge` si le code vient d'un agent) → `security-audit` si l'authentification, l'autorisation ou des
données sensibles sont touchées → `remediate-findings` sur les findings retenus → `release-readiness`.

## Verdicts et statuts

| Notion | Valeurs |
|---|---|
| Résultat d'un check ou d'un contrôle | `PASS`, `FAIL`, `WARNING`, `NOT_APPLICABLE`, `NOT_RUN`, `ERROR` |
| Verdict | `GO`, `GO_WITH_CONDITIONS`, `NO_GO`, `INSUFFICIENT_EVIDENCE` |

Un contrôle non exécuté est `NOT_RUN`, jamais `PASS` ; un `PASS` sans preuve est rétrogradé. Une exception
(`engineering-framework/project/exceptions.yml`, datée et approuvée) ne change jamais un statut : elle rend un blocage
conditionnel jusqu'à son expiration. Rapports en Markdown, JSON et SARIF dans
`audits/<AAAA-MM-JJ-HHMM>-<type>/`, en français par défaut (`project.reporting_language` : `fr` ou `en`).

## CI

Des modèles GitHub Actions et GitLab CI exécutent le quality gate à la version verrouillée :
[`engineering-framework/integrations/ci/`](engineering-framework/integrations/ci/README.md).

## Principes non négociables

- Le développeur ou l'agent qui implémente une fonctionnalité ne s'auto-approuve pas.
- Les autorisations sont appliquées côté serveur, au niveau objet et fonction.
- Les tests vérifient des résultats observables, pas seulement l'exécution du code.
- Aucun secret réel dans le dépôt, les prompts, les rapports ou les journaux.
- Un contrôle non exécuté est `NOT_RUN`, jamais `PASS`.
- Toute exception est documentée, limitée dans le temps et approuvée par un humain.
- Les exigences sont proportionnées au risque ; une information inconnue est traitée de façon prudente.
- Les versions et la configuration réelles du projet priment sur les exemples génériques.

## Structure du dépôt

```text
engineering-framework/      racine distribuée (installée telle quelle dans les projets)
  core/                     catalogue de contrôles, schémas, politiques, quality gates, risque, maturité,
                            procédures d'audit, modèles, sources normatives épinglées
  technology-packs/         java/spring-boot, typescript/angular (+ packs planifiés)
  architecture-profiles/    profils d'architecture et fitness functions
  integrations/             claude-code (listes, bloc CLAUDE.md, hooks, réglages proposés), ci (modèles de pipeline)
  tools/                    moteur engstd
  project/                  modèle du profil projet
  CLAUDE.md                 règles d'ingénierie pour les projets adoptants
.claude/skills/             skills Claude Code (22 distribuées + standards-maintenance, interne)
.claude/agents/, .claude/rules/   agents et rules distribués (sous-dossiers engineering-framework/)
scripts/                    install.sh, install.ps1, empreintes des fichiers 1.x
docs/                       guides d'utilisation, architecture, diagnostic, migration, versionnage (non installé)
examples/                   boutique de démonstration et tutoriels pour essayer le framework (non installé)
tests/                      tests automatisés et projets de démonstration (non installé)
```

Contribuer : [`CONTRIBUTING.md`](CONTRIBUTING.md). Signaler une vulnérabilité : [`SECURITY.md`](SECURITY.md).
Historique : [`CHANGELOG.md`](CHANGELOG.md). Licence : [MIT](LICENSE).

## Limites

Ce framework ne remplace ni un test d'intrusion, ni une revue juridique ou réglementaire, ni une analyse de menace
propre au métier, ni une validation humaine des exigences. Les outils automatisés ne détectent pas toutes les
vulnérabilités ; les fitness functions intégrées analysent les imports par motifs textuels, sans compilation.
