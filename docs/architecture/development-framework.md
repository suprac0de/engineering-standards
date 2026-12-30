# Architecture cible — Engineering Development Framework

Livrable de la phase 2 de la mission *Engineering Development Framework*. Il s'appuie sur l'état des lieux
[`development-framework-current-state.md`](../assessment/development-framework-current-state.md) et répond aux huit
questions de son §11. Les mainteneurs ont délégué ces choix le 2026-12-06 (« choisir ce qui est recommandé ») : les
décisions ci-dessous sont celles retenues, avec leurs raisons et les alternatives écartées. Rédigé le 2026-12-06.

Ce document complète l'architecture de la V2 ([`target-architecture.md`](target-architecture.md)) sans la remplacer :
décisions D1 à D9 inchangées.

## 1. Principes directeurs

1. **Trois responsabilités distinctes.** Développer (couche A), challenger pendant le développement (couche B),
   auditer après coup (couche C). Une skill de développement ne se déclare jamais conforme ; un challenger ne calcule
   pas de verdict ; un audit ne corrige pas.
2. **Le catalogue reste la source unique des exigences.** Guides, skills, rules et agents citent des identifiants de
   contrôles ; ils n'en définissent pas. Ce qui n'est pas dans le catalogue est signalé comme « recommandation non
   référencée ».
3. **Proportionné à la tâche.** Une correction triviale ne déclenche ni workflow complet, ni challenger, ni agent.
4. **Peu de composants, chacun avec une responsabilité nette.** Le nombre de skills est limité par le budget de
   descriptions de Claude Code et par le risque de déclenchements imprécis.
5. **Contenu indépendant de l'agent, intégration mince.** Comme les procédures d'audit (`core/audits/`), les guides et
   workflows vivent sous `engineering-framework/` ; les fichiers `.claude/` ne sont que des points d'entrée.
6. **Rien n'est présenté comme vérifié sans l'avoir été.** Statuts `NOT_RUN` et `NOT_VALIDATED` partout où une
   exécution manque.

## 2. Décisions

### DF1 — Version : 2.1.0, publiée après la 2.0.0
- **Décision** : ce travail est une version mineure, 2.1.0, construite sur la 2.0.0 et publiée après elle.
- **Raisons** : tout est additif et compatible (aucune skill renommée, aucun contrôle retiré, aucune option
  d'installateur supprimée) ; la 2.0.0 est terminée et vérifiée, l'élargir retarderait sa publication et invaliderait
  ses résultats de test.
- **Alternative écartée** : intégrer ce travail à la 2.0.0 pour profiter de la fenêtre de changements incompatibles.
  Inutile puisque DF2 n'en exige aucun.
- **Conséquence** : pendant le développement, le `CHANGELOG.md` reçoit une section « Non publié » ; `VERSION` passe à
  `2.1.0` à la préparation de la publication (procédure de [`versioning.md`](../development/versioning.md)).

### DF2 — Les skills de socle gardent leur nom et deviennent les points d'entrée technologiques
- **Décision** : `spring-boot-baseline` et `angular-baseline` sont conservées et enrichies. Les « spécialistes » de la
  mission (Java, Spring Boot, Spring Security, tests Spring ; TypeScript, Angular, sécurité Angular, tests Angular)
  deviennent des **guides de référence du pack**, chargés à la demande par la skill de socle.
- **Raisons** : une tâche backend mobilise presque toujours Java, Spring, la sécurité et les tests ensemble ; quatre
  skills déclenchées par des descriptions voisines se concurrenceraient. Renommer une skill distribuée est un
  changement incompatible (réservé à une version majeure).
- **Alternative écartée** : huit skills technologiques distinctes. Coût en descriptions, recouvrements, aucun gain
  fonctionnel par rapport à des références chargées à la demande.

### DF3 — Distribution : installateurs étendus pour agents et rules ; hooks et permissions sur demande explicite
- **Décision** :
  - les agents et les rules sont des fichiers copiés par les installateurs, comme les skills, dans des sous-dossiers
    réservés : `.claude/agents/engineering-framework/` et `.claude/rules/engineering-framework/` (Claude Code parcourt
    ces dossiers récursivement) ;
  - les scripts de hooks et un fragment de réglages sont installés sous `engineering-framework/integrations/claude-code/` ;
  - les installateurs **ne modifient jamais** un fichier de réglages de Claude Code. La nouvelle commande
    `engstd claude-settings` affiche la fusion proposée et ne l'écrit qu'avec `--write`, après sauvegarde, par défaut
    dans `.claude/settings.local.json` (personnel), ou dans `.claude/settings.json` avec `--shared`.
- **Raisons** : agents et rules sont des fichiers simples, gérés par le manifeste, la détection des modifications
  locales et la parité existants. Fusionner du JSON dans un fichier d'équipe sans analyseur (bash 3.2) et avec une
  parité octet pour octet est hors de portée des installateurs ; en Python, c'est sûr et testable. Par défaut, le
  fichier personnel évite d'imposer des hooks à des coéquipiers qui n'ont pas installé le framework (dossier ignoré
  par git).
- **Alternatives écartées** :
  - plugin Claude Code : ni rules, ni `CLAUDE.md`, ni permissions ; noms préfixés (`/<plugin>:<skill>`), donc skills
    renommées ; installation à faire par chaque développeur ; second canal de distribution à maintenir. Option
    réexaminée si une organisation le demande (réglages gérés) ;
  - fusion du JSON par les installateurs : risque de corrompre la configuration d'une équipe ;
  - hooks dans l'en-tête des skills : actifs seulement pendant une skill, alors que les protections visées (secrets,
    commandes destructrices) doivent valoir pour toute la session.

### DF4 — En-tête des skills : liste blanche réduite
- **Décision** : `name` et `description` obligatoires ; `argument-hint` autorisé. Aucun autre champ.
- **Raisons** : `argument-hint` documente l'argument des skills paramétrées (type de workflow, angle de challenge).
  `disable-model-invocation` empêcherait la skill de routage d'invoquer les autres ; `allowed-tools` pré-autoriserait
  des outils ; `context: fork` priverait la skill de l'historique ; `paths` ferait dépendre le déclenchement d'une
  heuristique de chemins mal adaptée aux skills transverses. Le test `test_skill_frontmatter_is_native` devient une
  liste blanche.
- **Alternative écartée** : autoriser tous les champs documentés. Gain faible, risque de sécurité (`allowed-tools`)
  et perte de lisibilité.

### DF5 — Pas de pack de langage séparé dans la 2.1
- **Décision** : les guides du langage Java vivent dans le pack `java/spring-boot`, ceux de TypeScript dans le pack
  `typescript/angular` (dossier `development/`). Ils seront extraits à un niveau commun au langage quand un second pack
  du même langage sera implémenté (par exemple `typescript/react`).
- **Raisons** : un seul pack implémenté par langage aujourd'hui ; un pack de langage exigerait détection, `pack.yml`
  et règles de sélection pour un bénéfice nul (YAGNI). Les installateurs filtrent les fichiers par dossier de pack :
  aucun changement nécessaire.
- **Alternative écartée** : packs `java/` et `typescript/` au niveau langage, avec `pack.yml`. Prématuré.

### DF6 — Compatibilité Claude Code : fonctions documentées sans version minimale
- **Décision** : n'utiliser que des fonctions décrites sans mention de version minimale dans la documentation lue le
  2026-12-06 : skills (`name`, `description`, `argument-hint`), subagents (`name`, `description`, `tools`, `model`),
  rules (`paths`), import `@` dans `CLAUDE.md`, hooks de type `command` (codes de sortie 0 et 2,
  `hookSpecificOutput.permissionDecision`, `additionalContext`), permissions `ask`. Le rapport final indiquera la
  version de Claude Code effectivement utilisée pour la validation.
- **Raisons** : pas de version minimale annoncée par Claude Code pour ces fonctions ; éviter les fonctions récentes
  (`onFailure`, `omitClaudeMd`, épinglage de marketplace) protège les utilisateurs d'anciennes versions.
- **Alternative écartée** : exiger une version précise. Invérifiable par l'installateur, qui ne dépend pas de Claude
  Code.

### DF7 — Scénarios : vérification statique toujours, exécution réelle facultative
- **Décision** : chaque scénario (A à F de la mission) est un fichier YAML qui décrit la demande, la classification
  attendue et la sélection attendue (composants obligatoires et interdits). Un test `unittest` vérifie que le routage
  produit cette sélection (déterministe). Un script facultatif (`scripts/dev/run_scenarios.py`) exécute les scénarios
  avec `claude -p` et enregistre les résultats ; sans exécution, le comportement du modèle reste `NOT_VALIDATED`.
  Trois scénarios d'intégration (G : hook sur un fichier installé ; H : agent `engineering-challenger` ; I : correction
  de bug menée jusqu'au code, dont le lanceur relance lui-même les tests) exercent en session réelle ce qu'aucun test
  unitaire ne peut prouver. Format, garde-fous et limites :
  [`tests/scenarios/README.md`](../../tests/scenarios/README.md).
- **Raisons** : le comportement d'un modèle n'est pas déterministe et son exécution a un coût (accès au modèle) ; un
  test statique prouve la cohérence du routage, pas le comportement. Les deux sont distingués dans le rapport.

### DF8 — Hooks en Python, bibliothèque standard seulement
- **Décision** : un script Python unique (`engineering-framework/integrations/claude-code/hooks/engstd_hook.py`),
  sans dépendance hors bibliothèque standard, lancé par un petit script `sh` qui cherche `python3` puis `python`
  (3.9 ou plus récent). Commande des réglages :
  `sh "${CLAUDE_PROJECT_DIR}/engineering-framework/integrations/claude-code/hooks/run-hook.sh" <événement>` ; passer
  par `sh` évite de dépendre du bit d'exécution, perdu par certaines copies.
- **Raisons** : lecture du JSON d'entrée native (pas de `jq`), un seul code pour trois systèmes, testable par
  `unittest` dans la CI Linux, macOS et Windows ; Python est déjà requis par le moteur (D2), et les hooks sont
  facultatifs comme lui. Sous Windows, Claude Code exécute les hooks avec Git Bash par défaut : prérequis documenté.
- **Alternative écartée** : bash et PowerShell en parallèle, comme les installateurs. Double maintenance, analyse
  JSON fragile en bash.

### DF9 — Workflows : skills et procédures Markdown, pas de « dynamic workflows »
- **Décision** : un workflow est une procédure Markdown (`core/development/workflows/`) suivie par la skill
  `development-workflow`. Les *dynamic workflows* de Claude Code (scripts JavaScript qui orchestrent des subagents)
  ne sont pas utilisés.
- **Raisons** : un workflow de développement doit pouvoir s'arrêter pour demander une décision ; un dynamic workflow
  n'accepte aucune intervention de l'utilisateur pendant son exécution et coûte nettement plus de jetons. Il pourrait
  servir plus tard à paralléliser un audit complet, hors périmètre.

### DF10 — Aucun nouveau contrôle dans la 2.1
- **Décision** : le catalogue n'est pas modifié. Les besoins non couverts (critères d'acceptation, hygiène des
  commits…) sont des recommandations non référencées, et les candidats à un nouveau contrôle sont listés dans le
  rapport final pour décision des mainteneurs.
- **Raisons** : un nouveau contrôle s'applique à tous les projets et peut changer leurs verdicts ; il mérite une
  décision séparée.
- **Révision du 2026-12-16** : décision prise par le mainteneur, les deux candidats sont ajoutés (`TST-ACCEPT-001`,
  `medium` ; `MNT-COMMIT-001`, `low`). Contrôles manuels, hors du quality gate ; effets mesurés par
  `tests/test_reports.py` et annoncés dans `CHANGELOG.md`.

### DF11 — Les règles globales restent dans `engineering-framework/CLAUDE.md`, importé automatiquement
- **Décision** : le bloc `CLAUDE.md` installé dans le projet importe `@engineering-framework/CLAUDE.md` au lieu de
  demander sa lecture. Ce fichier reste la source unique des règles globales (mission §11 « Global Engineering
  Rules ») ; les rules de `.claude/rules/` ne portent que des règles **à portée de chemin**.
- **Raisons** : chargement garanti au démarrage sans dupliquer le contenu dans une rule globale ; fichier interne au
  projet, donc sans demande d'approbation d'import externe.
- **Contrainte** : `engineering-framework/CLAUDE.md` reste sous 150 lignes.

### DF12 — Frontière entre challenger et audit
| | Challenger (couche B) | Audit (couche C) |
|---|---|---|
| Moment | pendant le développement, avant de considérer la tâche finie | après, sur un changement ou un état terminé |
| Sortie | observations hiérarchisées dans la conversation | `evaluations.yml`, `findings.yml`, rapport, verdict calculé |
| Moteur | non requis | `engstd report` |
| Blocage | seulement une observation `critical` ou `high` de confiance `high` | verdict `NO_GO` |
| Indépendance | angle neuf, sans prétention d'indépendance | revue indépendante, jamais par l'auteur (`DSO-REVIEW-001`) |

Un challenger peut recommander un audit ; il ne le remplace jamais.

## 3. Vue d'ensemble

| Couche | Composants | Emplacement |
|---|---|---|
| Règles permanentes | `engineering-framework/CLAUDE.md` (importé), 6 rules à portée de chemin | `engineering-framework/`, `.claude/rules/engineering-framework/` |
| A — développement | skill de routage, 8 skills de développement, 2 skills technologiques, guides du Core et des packs, workflows | `.claude/skills/`, `engineering-framework/core/development/`, `technology-packs/*/*/development/` |
| B — challenge | skill `engineering-challenge`, 6 angles, agent `engineering-challenger` | `.claude/skills/`, `core/development/challenges/`, `.claude/agents/engineering-framework/` |
| C — audit | 9 skills d'audit et `remediate-findings` (inchangées) | existant |
| Garde-fous | hooks, permissions `ask` | `integrations/claude-code/`, activés par `engstd claude-settings` |
| Routage | `core/development/routing.yml`, `engstd route` | `engineering-framework/` |

Déroulé type d'une tâche non triviale : classification (type, taille, signaux) → `engstd route` → workflow et skills
retenues → conception et implémentation → vérifications ciblées → challenges retenus → corrections →
`feature-completion` (compte rendu, audits recommandés) → audit indépendant si le routage l'exige.

## 4. Arborescence

Nouveaux fichiers (`+`) et fichiers modifiés (`~`) :

```text
.claude/
├── skills/
│   ├── development-workflow/SKILL.md            + routage et exécution des workflows
│   ├── requirements-engineer/SKILL.md           +
│   ├── feature-architect/SKILL.md               +
│   ├── api-designer/SKILL.md                    +
│   ├── database-engineer/SKILL.md               +
│   ├── secure-coding-guardian/SKILL.md          +
│   ├── test-engineer/SKILL.md                   +
│   ├── documentation-engineer/SKILL.md          +
│   ├── feature-completion/SKILL.md              +
│   ├── engineering-challenge/SKILL.md           +
│   ├── spring-boot-baseline/SKILL.md            ~ table des guides du pack
│   └── angular-baseline/SKILL.md                ~ table des guides du pack
├── agents/engineering-framework/
│   ├── engineering-challenger.md                +
│   └── verification-runner.md                   +
└── rules/engineering-framework/
    ├── java-spring.md  typescript.md  angular.md  database.md  tests.md  security.md   +

engineering-framework/
├── CLAUDE.md                                    ~ routage, renvoi au modèle de compte rendu
├── core/development/                            +
│   ├── README.md                                vue d'ensemble, carte des guides
│   ├── routing.yml                              table de routage (schéma dans core/schemas/)
│   ├── principles/                              principes avec critères d'application
│   ├── guides/                                  besoin, conception, API, données, sécurité, tests, documentation
│   ├── workflows/                               11 workflows
│   └── challenges/                              6 angles de challenge
├── core/templates/delivery-report.md            + modèle unique du compte rendu de livraison
├── core/schemas/routing.schema.json             +
├── technology-packs/java/spring-boot/development/      + java, spring-boot, spring-security, spring-testing, persistence
├── technology-packs/typescript/angular/development/    + typescript, angular, angular-security, angular-testing
├── integrations/claude-code/
│   ├── integration.yml                          ~ listes agents et rules
│   ├── claude-md-block.md                       ~ import @, nouvelles skills
│   ├── settings.fragment.json                   + hooks et permissions proposés
│   └── hooks/run-hook.sh, hooks/engstd_hook.py  +
└── tools/lib/engstd/                            ~ commandes route et claude-settings

scripts/install.sh, scripts/install.ps1          ~ agents et rules, bloc .gitignore
scripts/dev/framework_indicators.py, run_scenarios.py   + (non installés)
tests/scenarios/*.yml                            + scénarios A à I
tests/test_development_framework.py, test_claude_components.py, test_hooks.py,
      test_claude_settings.py, test_routing.py   +
docs/development-framework/                      + guides utilisateur
docs/reports/engineering-development-framework-implementation.md   + rapport final
```

## 5. Core Development (`engineering-framework/core/development/`)

### 5.1 Principes (`principles/`)
Quatre fichiers regroupant les principes de la mission §4.1 :
- `design.md` : Clean Code, SOLID, DRY, KISS, YAGNI, séparation des responsabilités, design patterns ;
- `architecture.md` : structure interne (en couches, hexagonale, Clean Architecture, DDD), choix et coût ;
- `operability.md` : observabilité, journalisation, gestion des erreurs, configuration, scalabilité ;
- `evolution.md` : gestion des dépendances, testabilité, documentation, gestion de version, dette technique.

Pour chaque principe : **objet**, **quand l'appliquer**, **quand s'en abstenir**, **risques d'une application
mécanique**, **contrôles liés** (identifiants du catalogue). Ces fichiers servent de référence à `feature-architect`
et aux challengers ; ils ne sont pas chargés par défaut.

### 5.2 Guides (`guides/`)
Un guide par skill de développement : `requirements.md`, `feature-design.md`, `api-design.md`, `database.md`,
`secure-coding.md`, `testing.md`, `documentation.md`. Indépendants des technologies ; les précisions propres à une
technologie sont dans les packs.

### 5.3 Workflows (`workflows/`)
`feature-development`, `bug-fixing`, `refactoring`, `legacy-modernization`, `api-development`, `database-change`,
`security-fix`, `performance-optimization`, `technical-debt-reduction`, `code-review` (renvoie à la skill d'audit
existante) et `feature-completion`.

Sections obligatoires, vérifiées par test : **Déclenchement**, **Informations nécessaires**, **Étapes**, **Skills
sollicitées**, **Validations**, **Livrables**, **Conditions de sortie**, **Intervention humaine**. Les étapes sont
annotées par taille (`trivial`, `small`, `standard`, `complex`) : une étape absente pour une taille n'est pas exécutée.

### 5.4 Compte rendu de livraison
`core/templates/delivery-report.md` devient le modèle unique. Il fusionne le « compte rendu obligatoire » de
`engineering-framework/CLAUDE.md` et les catégories de la mission : implémenté, testé (commandes et résultats), non
testé (`NOT_RUN`), problèmes rencontrés, risques connus, actions restantes, impact base de données, configuration et
déploiement, audits recommandés. `engineering-framework/CLAUDE.md` et les skills y renvoient au lieu de le répéter.

États de fin de tâche (distincts des verdicts d'audit) : `READY_FOR_REVIEW` (critères de sortie remplis, revue
indépendante possible), `INCOMPLETE` (critères non remplis, liste des manques), `BLOCKED` (décision humaine ou
prérequis manquant). Aucun état ne signifie « conforme ».

## 6. Skills

| Skill | Couche | Rôle | Charge à la demande |
|---|---|---|---|
| `development-workflow` | A | classe la tâche, lance `engstd route`, suit le workflow retenu | `core/development/workflows/*.md`, `routing.yml` |
| `requirements-engineer` | A | exigences, critères d'acceptation, cas limites, questions ouvertes ; profondeur proportionnée | `guides/requirements.md` |
| `feature-architect` | A | impacts, options comparées, solution, risques, stratégie de tests, ADR si justifié | `guides/feature-design.md`, `principles/*.md`, `core/templates/adr.md` |
| `api-designer` | A | contrat, sémantique HTTP, erreurs, pagination, versionnement, compatibilité, OpenAPI | `guides/api-design.md` |
| `database-engineer` | A | modèle, contraintes, index, transactions, migrations réversibles, données sensibles | `guides/database.md`, `persistence.md` du pack |
| `secure-coding-guardian` | A | pratiques de sécurité concrètes pendant l'écriture, selon la technologie | `guides/secure-coding.md`, guides de sécurité du pack |
| `test-engineer` | A | stratégie et écriture de tests de comportement, cas négatifs et limites | `guides/testing.md`, guides de tests du pack |
| `documentation-engineer` | A | documentation utile et à jour, sans redondance | `guides/documentation.md` |
| `feature-completion` | A | critères de sortie, vérifications ciblées, compte rendu, audits recommandés | `workflows/feature-completion.md`, `delivery-report.md` |
| `spring-boot-baseline` | A | implémentation Java / Spring Boot (existante, enrichie) | `technology-packs/java/spring-boot/development/*.md` |
| `angular-baseline` | A | implémentation TypeScript / Angular (existante, enrichie) | `technology-packs/typescript/angular/development/*.md` |
| `engineering-challenge` | B | un ou plusieurs angles de challenge, observations hiérarchisées | `core/development/challenges/*.md` |

Règles communes :
- `SKILL.md` de 120 lignes au plus : rôle, déclenchement, étapes, table « guide — à charger quand », règles, sortie ;
- descriptions de 300 caractères au plus pour les nouvelles skills, 350 pour toutes ; somme des descriptions des
  skills distribuées plafonnée à 6 000 caractères (budget de Claude Code) ; les deux vérifiés par
  `tests/test_integration_claude.py` ;
- chaque skill cite des contrôles existants et signale les recommandations non référencées ;
- aucune skill de la couche A ne conclut à la conformité : elle renvoie à `feature-completion` et aux audits.

Total : 22 skills distribuées (12 existantes, 10 nouvelles) et 1 interne.

## 7. Challengers

- Six angles (`core/development/challenges/`) : `architecture`, `security`, `design`, `performance`, `tests`,
  `technical-debt`. Chacun liste ses questions (reprises de la mission §8), les preuves à examiner, les contrôles
  liés, une sévérité indicative, et ce qu'il **ne doit pas** signaler (préférences de style, optimisation sans
  mesure ni risque crédible).
- Sortie : observations avec emplacement, constat, conséquence, sévérité (`critical`, `high`, `medium`, `low`, même
  échelle que le catalogue), confiance (`high`, `medium`, `low`), action suggérée, contrôle lié ou « non référencé ».
  Pas de verdict, pas de fichier écrit.
- Exécution : par défaut dans la conversation (`/engineering-challenge <angle>`) ; pour un changement `complex`, le
  workflow lance un agent `engineering-challenger` par angle retenu, en parallèle, en lecture seule.
- Le choix des angles vient du routage (§9) : angles du type par taille, plus ceux des signaux ; aucun angle n'est
  lancé pour une tâche `trivial`. Une observation `critical` ou `high` de confiance `high` bloque la clôture jusqu'à
  ce qu'elle soit traitée ou explicitement acceptée par l'utilisateur ; `feature-completion` le vérifie.

## 8. Packs technologiques

- `technology-packs/java/spring-boot/development/` : `README.md` (table « guide — à charger quand »), `java.md`,
  `spring-boot.md`, `spring-security.md`, `spring-testing.md`, `persistence.md` (JPA, Hibernate, Flyway, Liquibase).
- `technology-packs/typescript/angular/development/` : `README.md`, `typescript.md`, `angular.md`,
  `angular-security.md`, `angular-testing.md`.
- Chaque guide commence par « Versions » : il s'appuie sur les versions détectées (`engstd detect`, profil) et sur la
  plage de `pack.yml`, signale les différences entre versions majeures prises en charge, et dit quoi faire quand la
  version est inconnue (le signaler, ne pas supposer). Rédigés à partir de la documentation officielle, citée.
- Ajouter une technologie : un pack `planned` reçoit d'abord des guides `development/`, puis des contrôles ; la
  procédure est ajoutée à [`docs/technology-packs/README.md`](../technology-packs/README.md).

## 9. Routage

### 9.1 Table (`core/development/routing.yml`)
- **Tailles** : `trivial` (texte, configuration non sensible, aucune logique métier), `small` (correction locale, un
  composant, aucun contrat modifié), `standard` (plusieurs fichiers ou un contrat), `complex` (plusieurs composants,
  données, sécurité, migration, nouvelle dépendance structurante).
- **Types** : `feature`, `bug-fix`, `refactoring`, `legacy-modernization`, `api`, `database`, `security-fix`,
  `performance`, `technical-debt`, `review`, `completion`. Chacun désigne son workflow et ses skills par taille.
- **Signaux** : endpoint ou DTO, authentification, multi-tenant, migration, upload, paiement, intégration externe,
  infrastructure, nouveau service, code produit par une IA. Ils reprennent les lignes de la matrice de risque des
  changements ([`change-risk-matrix.md`](../../engineering-framework/core/audits/change-risk-matrix.md)) : skills
  ajoutées, angles de challenge, audit recommandé en fin de tâche, contrôles à garder en vue. Un test vérifie que les
  contrôles de chaque signal sont ceux de la ligne correspondante de la matrice.
- **Skills facultatives** (`optional_skills`) : à une taille donnée, une skill dont une rule à portée de chemin porte
  l'essentiel peut ne pas être invoquée ; le compte rendu le dit et nomme la rule. Seule `test-engineer` l'est, pour
  `small` (rule `tests`) : dans le scénario N, une petite fonctionnalité a reçu des tests complets sans elle, quatre
  fois sur quatre. Les skills de contrat, de données et de sécurité ne sont jamais facultatives (vérifié par test).
  Toute autre skill retenue est à invoquer, et une skill non invoquée est signalée dans le compte rendu.
- **Technologies** : composant `backend` avec le pack `java/spring-boot` → `spring-boot-baseline` ; `frontend` avec
  `typescript/angular` → `angular-baseline` ; pack planifié ou technologie inconnue → aucune skill technologique,
  signalé.

### 9.2 `engstd route`
`engstd route --type <type> --size <taille> [--signal <id>…] [--component backend|frontend] [--explain] [--json]`
renvoie le workflow, les skills, les angles de challenge, les agents, les audits recommandés, les points de décision
humaine et la justification de chaque élément. Les skills sont présentées comme à invoquer, chacune à son étape,
les facultatives avec la rule qui en porte l'essentiel (`invocation` et `rule` en JSON). Les composants et packs sont
déduits de `engstd detect` s'ils ne sont pas fournis ; les contrôles cités sont filtrés par `engstd controls`
(applicabilité au projet). Sans Python, la skill lit `routing.yml` et applique la table à la main, en le signalant.

La classification (type, taille, signaux) est faite par le modèle et annoncée à l'utilisateur, qui peut la
corriger. Le moteur rend la sélection déterministe et explicable une fois la classification posée.

### 9.3 Cas de la mission
| Cas | Classification | Sélection |
|---|---|---|
| Bug simple | `bug-fix`, `small` | workflow bug-fixing, skill technologique, `test-engineer` si un test de reproduction est possible ; aucun challenger |
| Fonctionnalité backend | `feature`, `standard`, signal endpoint | `requirements-engineer`, `feature-architect`, `api-designer`, `spring-boot-baseline`, `secure-coding-guardian`, `test-engineer`, angle `security`, `feature-completion` ; audit recommandé selon la matrice |
| Fonctionnalité frontend | `feature`, `standard` | `requirements-engineer`, `feature-architect`, `angular-baseline`, `test-engineer`, `feature-completion` ; `secure-coding-guardian` si un signal de sécurité est présent |
| Authentification | `feature` ou `security-fix`, `complex`, signal authentification | `feature-architect`, `spring-boot-baseline` (guide Spring Security), `angular-baseline` (guide sécurité) si le frontend est touché, `secure-coding-guardian`, `test-engineer` ; angles `architecture`, `security`, `design`, `tests` (`feature`) ou `security`, `tests` (`security-fix`), en agents ; audit `security-audit` |
| Refactoring important | `refactoring`, `complex` | workflow refactoring, `feature-architect` si la structure change, skill technologique, angles `architecture` et `design`, `test-engineer` (tests de caractérisation) |
| Petite modification | `feature` ou `bug-fix`, `trivial` | skill technologique seulement si du code change ; ni workflow complet, ni challenger, ni agent |

## 10. Agents

| Agent | Mission | Outils | Valeur |
|---|---|---|---|
| `engineering-challenger` | appliquer un angle de challenge à un changement décrit | `Read`, `Grep`, `Glob` | contexte neuf (moins de biais de confirmation que l'auteur), angles en parallèle, lecture seule garantie (pas de `Bash`) |
| `verification-runner` | exécuter des commandes de vérification données et en rendre un résumé exact | `Bash`, `PowerShell`, `Read`, `Grep`, `Glob` | isole des journaux de build volumineux ; consignes : ne rien modifier, ne rien installer, ne rien corriger |

- Proposition par le routage (`routing.yml`, liste `agents`) : `engineering-challenger` à partir de `complex` et
  seulement si des angles sont retenus (`with_challenges`), `verification-runner` à partir de `standard` ; jamais pour
  une tâche `trivial`. Les agents restent facultatifs : sans eux, le travail se fait dans la conversation principale.
- L'agent intégré `Explore` de Claude Code sert à l'analyse d'impact sur un code volumineux : pas d'agent propre.
- Pas d'agent pour l'analyse du besoin ni la conception : un subagent ne peut pas poser de question à l'utilisateur.
- Pas d'agent « relecteur » : les skills d'audit existent ; l'indépendance réelle vient d'une revue humaine ou d'une
  session distincte, pas d'un subagent de la même session.
- Collaboration :
  - seule la conversation principale modifie des fichiers ; les agents lisent ou exécutent ;
  - plusieurs challengers peuvent tourner en parallèle (lecture seule) ; un seul `verification-runner` à la fois ;
  - chaque agent reçoit : l'objectif, la liste des fichiers ou le diff, les critères d'acceptation, l'angle ou les
    commandes ;
  - la conversation principale consolide les résultats ; les décisions significatives reviennent à l'utilisateur ;
  - escalade vers l'utilisateur : observation `critical` ou `high`, commande destructive demandée, échec inexpliqué ;
  - aucun agent n'a l'outil `Agent` (pas de lancement en cascade) ni de `permissionMode`.

## 11. Rules

- **Globales** : `engineering-framework/CLAUDE.md`, importé au démarrage (DF11). Complété par : comprendre avant de
  coder, pas de dépendance sans justification (`MNT-DEPS-001`), invoquer `development-workflow` pour toute tâche non
  triviale, renvoi au compte rendu de livraison.
- **À portée de chemin** (`.claude/rules/engineering-framework/`) :

| Rule | `paths` (extrait) | Contenu |
|---|---|---|
| `java-spring.md` | `**/*.java`, `**/pom.xml`, `**/build.gradle*`, `**/application*.{yml,yaml,properties}` | rappels Spring essentiels, renvoi à `spring-boot-baseline` |
| `typescript.md` | `**/*.ts`, `**/tsconfig*.json` | typage strict, frontières non fiables |
| `angular.md` | `**/*.component.{ts,html}`, `**/*.service.ts`, `**/*.guard.ts`, `**/*.interceptor.ts`, `**/*.routes.ts`, `**/angular.json` | rappels Angular, renvoi à `angular-baseline` |
| `database.md` | `**/db/migration/**`, `**/db/changelog/**`, `**/*.sql` | migration jamais modifiée une fois appliquée, réversibilité, tests (`TST-MIG-001`, `REL-ROLLBACK-001`) |
| `tests.md` | `**/src/test/**`, `**/*.spec.ts`, `**/*.test.ts`, `**/e2e/**` | tests de comportement, jamais affaiblir un test pour passer (`TST-QUAL-001`) |
| `security.md` | `**/*Security*.java`, `**/security/**`, `**/auth/**`, `**/*.guard.ts`, `**/*.interceptor.ts` | changement sensible : `secure-coding-guardian`, angle `security`, aucune dégradation sans approbation |

- Chaque rule : 40 lignes au plus, des renvois plutôt que des répétitions ; un test refuse une même consigne
  recopiée dans plusieurs rules.
- Toutes les rules sont installées ; une rule dont les chemins ne correspondent à aucun fichier du projet n'est
  jamais chargée.

## 12. Hooks

| Hook | Événement et outils | Effet |
|---|---|---|
| H1 secrets | `PreToolUse` sur `Write`, `Edit` | contenu ajouté analysé (clés privées, jetons à format reconnaissable, chaînes de connexion avec mot de passe) : demande de confirmation (`ask`) avec la raison et `SEC-SECRET-001` ; le secret n'est jamais affiché |
| H2 commandes destructrices | `PreToolUse` sur `Bash`, `PowerShell` | `git push --force` et variantes, `git reset --hard`, `git clean -f`, `git branch -D`, suppression d'une branche principale, suppression récursive (`rm -r`, `Remove-Item -Recurse`) hors dossier temporaire, `flyway clean`, `liquibase drop-all`, `DROP`/`TRUNCATE` passés à un client SQL : `ask` avec la raison |
| H3 fichiers protégés | `PreToolUse` sur `Write`, `Edit` | `engineering-framework/project/approvals.yml` et `exceptions.yml` (décisions humaines), fichiers installés du framework (manifeste d'installation), migration Flyway versionnée (`V…__….sql`) déjà suivie par git : `ask`. Les changelogs Liquibase ne sont pas couverts : y ajouter un changeset est un usage normal |
| H4 dépendances | `PostToolUse` sur `Write`, `Edit` | modification de `pom.xml`, `build.gradle*`, `package.json`, `libs.versions.toml` : rappel en contexte (`MNT-DEPS-001`, `DSO-SCA-001`), sans blocage |

Propriétés : aucun hook ne modifie un fichier, n'accède au réseau ni n'écrit de journal hors de sa sortie (seule
commande lancée : `git ls-files`, en lecture, pour H3) ; délai déclaré de 10 secondes ; décision `ask` plutôt que
blocage, pour qu'un humain tranche ; un hook en erreur l'écrit sur sa sortie d'erreur avec le code 1, affiché comme
un échec non bloquant (jamais de faux succès) ; chemins Windows normalisés. H1 ne reconnaît que des formats de secret
précis : la liste plus large du masquage des rapports (`redact.py`) donnerait une demande de confirmation à chaque
`password=` écrit. Le formatage et le lint après chaque
modification ne sont pas activés par défaut (coût, outils propres à chaque projet) : une recette documentée permet de
les ajouter.

## 13. Permissions

Le fragment `settings.fragment.json` ne propose que des règles `ask` :
- `Bash(git push)`, `Bash(git push *)`, `Bash(git reset --hard)`, `Bash(git reset --hard *)`, `Bash(git clean *)`,
  `Bash(git branch -D *)`, et les mêmes sous `PowerShell(...)` ;
- `Read(.env)`, `Read(.env.*)`, `Read(*.pem)`, `Read(*.key)` — une règle `ask` vaut à toute profondeur — (et non
  `deny`, pour ne pas interdire la lecture d'un `.env.example`) ;
- `Edit(/engineering-framework/project/approvals.yml)`, `Edit(/engineering-framework/project/exceptions.yml)`.

Aucune règle `allow`, aucun `defaultMode`, aucune désactivation de mode : ces choix appartiennent à l'équipe ou à
l'organisation. La documentation rappelle que ces motifs ne sont pas une frontière de sécurité (contournables, comme
le dit la documentation de Claude Code), que les hooks H2 et H3 les complètent, et recommande le sandbox de Claude Code
là où il existe (macOS, Linux, WSL2).

## 14. Intégration au catalogue central

- Tout identifiant cité entre accents graves est vérifié par `test_docs`, désormais aussi dans les agents et les rules
  (dossier `.claude/` déjà parcouru) ; `routing.yml` est validé par schéma et ses contrôles doivent exister.
- Convention « recommandation non référencée » : mention explicite dans les guides et `control: none` dans une
  observation de challenger.
- Les guides ne redéfinissent pas les exigences : ils expliquent comment les satisfaire dans une technologie donnée.
- Chaîne illustrée par `SEC-AUTHN-001` (stockage des mots de passe) : `secure-coding-guardian` et le guide
  Spring Security guident l'implémentation (`SPRING-SEC-007`) ; l'angle `security` questionne la solution ;
  `security-audit` vérifie indépendamment ; le check de gate associé, s'il existe, l'exécute.

## 15. Intégration au framework d'audit

- `feature-completion` termine le développement : il recommande les audits selon le routage et la matrice de risque,
  sans les lancer ni s'y substituer.
- Les observations des challengers ne sont pas des findings ; un audit les réexamine s'il le juge utile.
- `remediate-findings` reste le seul chemin pour corriger un finding d'audit sélectionné.
- Les skills d'audit ne sont pas modifiées, sauf leurs descriptions si le budget l'exige.

## 16. Distribution et installateurs

- `integration.yml` : nouvelles clés `agents_dir`, `agents`, `rules_dir`, `rules`, au même format simple que
  `skills`.
- Filtre des chemins installables étendu à `.claude/agents/engineering-framework/` et
  `.claude/rules/engineering-framework/` ; manifeste, modifications locales, sauvegarde, `--dry-run` et parité
  octet pour octet s'appliquent sans changement de principe.
- Bloc `.gitignore` : ces deux dossiers et `.claude/settings.local.json` s'ajoutent aux skills déjà listées.
- Bloc `CLAUDE.md` : import `@engineering-framework/CLAUDE.md`, nouvelles skills par couche, mention de
  `engstd claude-settings`.
- Mise à jour depuis la 2.0 : ajout des nouveaux fichiers ; aucune suppression.
- Désinstallation manuelle documentée : retirer aussi les deux dossiers et, si `engstd claude-settings` a été utilisé,
  les entrées ajoutées (la commande propose `--remove`).

## 17. Stratégie de test

| Composant | Vérifications automatisées |
|---|---|
| Skills | en-tête en liste blanche, nom = dossier, longueur des descriptions et budget total, taille de `SKILL.md`, sections obligatoires, chemins et contrôles cités existants, listes synchronisées (`integration.yml`, bloc, `CLAUDE.md`, `README.md`) |
| Agents | en-tête valide, outils autorisés par agent (pas d'`Edit`, `Write`, `Agent` ; pas de `Bash` pour le challenger), pas de `permissionMode`, nom unique |
| Rules | en-tête `paths` seul, motifs valides, taille, pas de consigne recopiée entre rules |
| Workflows | huit sections obligatoires, skills citées existantes, tailles valides, conditions de sortie présentes |
| Routage | schéma, références (workflows, skills, angles, audits, contrôles), cohérence avec la matrice de risque, scénarios A à F |
| Hooks | entrées JSON simulées pour chaque cas, codes de sortie, sortie JSON valide, chemins Windows, absence d'écriture, temps d'exécution, entrée invalide |
| `engstd claude-settings` | fusion idempotente, conservation des autres clés, sauvegarde, JSON invalide refusé, `--remove` |
| Installateurs | agents et rules installés, préservés s'ils sont modifiés, mis à jour, idempotence, parité bash et PowerShell |
| Scénarios réels | `scripts/dev/run_scenarios.py` avec `claude -p` : facultatif, `NOT_VALIDATED` sans exécution |
| Déclenchement des skills | corpus `tests/triggering/cases.yml` vérifié par `tests/test_skill_triggering.py` (demandes neutres, chaque skill visée) ; mesure facultative avec `scripts/dev/measure_skill_triggering.py` et `claude -p` |

Les tests existants sont conservés ; la CI du dépôt (Linux, macOS, Windows) exécute les nouveaux tests.

## 18. Indicateurs de maturité du framework

`scripts/dev/framework_indicators.py` calcule, à partir du dépôt et des résultats de tests : skills valides / total,
workflows complets / total, contrôles cités / contrôles concernés, hooks testés / hooks fournis, agents validés /
total, scénarios vérifiés statiquement / définis, scénarios exécutés / définis, technologies couvertes par des guides,
documents prévus présents. Ces indicateurs mesurent le dispositif, jamais la qualité du code d'un projet.

Chaque indicateur sépare quatre niveaux de preuve : présent (le fichier existe), vérifié statiquement (forme,
références et sections contrôlées par le script), tests (modules de tests concernés exécutés, avec `--run-tests`) et
session réelle (scénarios exécutés, avec `--results`). Sans exécution, les deux derniers sont `NOT_RUN` ; le
chargement d'une rule, non observable dans une trace, reste `NOT_VALIDATED`.

## 19. Plan par phase

| Phase | Livrables |
|---|---|
| 3 — Core | `core/development/` (principes, guides, workflows, `routing.yml` et schéma), `delivery-report.md`, `engstd route`, 9 skills de la couche A (dont `development-workflow`), `CLAUDE.md` du framework, tests |
| 4 — Packs | guides `development/` des deux packs (documentation officielle lue pour les versions prises en charge), skills de socle enrichies |
| 5 — Challengers | 6 angles, skill `engineering-challenge` |
| 6 — Intégration | agents, rules, import `@`, hooks, fragment de réglages, `engstd claude-settings`, installateurs (bash et PowerShell), bloc `.gitignore` |
| 7 — Validation | suite complète (avec Git Bash), scénarios statiques, scénarios réels si possible, indicateurs |
| 8 — Livraison | `docs/development-framework/`, mises à jour de `README.md`, `CONTRIBUTING.md`, `docs/technology-packs/README.md`, `CHANGELOG.md` (« Non publié »), rapport final |

## 20. Limites assumées
- Le routage dépend d'une classification faite par le modèle ; le moteur ne la vérifie pas, il la rend explicite.
- Les hooks ne sont actifs qu'après `engstd claude-settings` et exigent Python et, sous Windows, Git Bash.
- Les motifs de permission sont un garde-fou, pas une frontière de sécurité.
- Les guides technologiques couvrent les plages de versions de `pack.yml` ; hors de ces plages, ils le signalent.
- Les packs planifiés (Django, React, Node.js, Flutter) ne reçoivent pas de guides dans la 2.1.
