# Architecture cible — Engineering Standards Platform V2

Ce document décrit l'architecture de la V2 et les décisions qui la fondent. Il part du diagnostic [`docs/assessment/current-state.md`](../assessment/current-state.md).

## 1. Vue d'ensemble

```text
                 ┌──────────────────────────── engineering-framework/ (racine distribuée) ────────────────────────────┐
                 │                                                                                                      │
 Agent           │  integrations/claude-code ──► skills (.claude/skills/)          integrations/ci (modèles GitHub/GitLab) │
 (Claude Code)───┼──────────────┬───────────────────────────────────────────────────────────┬──────────────────────────┤
                 │              ▼                                                           ▼                          │
                 │        tools/ — moteur `engstd` (Python) : validate · detect · controls · gate · report · assess · fitness
                 │              │ lit                                                                                  │
                 │   ┌──────────┼────────────────────┬──────────────────────────┬─────────────────────────┐            │
                 │   ▼          ▼                    ▼                          ▼                         ▼            │
                 │  core/     core/controls     technology-packs/       architecture-profiles/     project/ (propre    │
                 │  schemas   catalogue +       <langage>/<framework>   <style>/profile.yml        au projet : profil, │
                 │  policies  domaines          pack.yml, contrôles,    + contrôles                exceptions, lock,   │
                 │  risk      (SEC, CQ, ARC…)   checks, checklists                                  règles d'archi)     │
                 │  maturity                                                                                           │
                 └──────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

Règles de dépendance (vérifiées par la revue et par la structure des fichiers) :

1. **`core/` ne dépend de rien** : ni d'une technologie, ni d'un agent, ni d'une architecture. Il définit les exigences universelles, les schémas, les politiques et les modèles.
2. **Les Technology Packs dépendent du Core** : leurs contrôles *raffinent* des contrôles du Core (`refines`) et leurs vérifications (*checks*) s'y rattachent par ID. Un pack ne redéfinit jamais une exigence universelle.
3. **Les Architecture Profiles dépendent du Core** de la même manière.
4. **Les intégrations d'agents dépendent de tout le reste, et rien n'en dépend.** Retirer `integrations/claude-code/` ne casse ni le catalogue, ni le moteur, ni les quality gates.
5. **Le moteur (`tools/`)** est un consommateur générique des fichiers de données : il ne contient aucune règle propre à une technologie. Tout ce qui est spécifique (marqueurs de détection, commandes, parseurs choisis) est déclaré dans les fichiers des packs.

## 2. Arborescence

```text
engineering-standards/                    # dépôt source
├── engineering-framework/                # RACINE DISTRIBUÉE — copiée telle quelle dans le projet cible
│   ├── CLAUDE.md                         # règles agent pour les projets adoptants
│   ├── core/
│   │   ├── controls/catalog.yml          # index : domaines, préfixes, fonctionnalités, fichiers
│   │   ├── controls/<domaine>/*.yml      # security, code-quality, architecture, performance, testing,
│   │   │                                 # reliability, observability, documentation, devsecops, maintainability
│   │   ├── schemas/*.schema.json         # contrôle, pack, profil d'archi, checks, politique, exception,
│   │   │                                 # finding, évaluations, rapport, règles d'archi, profil projet
│   │   ├── standards/                    # registre des références (+ liste officielle des ID ASVS 5.0.0)
│   │   ├── policies/                     # politiques sécurité / qualité (prose, cite les ID de contrôles)
│   │   ├── quality-gates/                # checks universels, politiques default/strict/internal
│   │   ├── risk/risk-model.yml           # profil → niveau de risque (explicable)
│   │   ├── maturity/maturity-model.yml   # pondérations, plafonds, niveaux
│   │   ├── audits/                       # procédures par type d'audit
│   │   └── templates/                    # ADR, finding, rapport, évaluations, exceptions
│   ├── technology-packs/<langage>/<framework>/   # pack.yml, controls/, quality-gates/, checklists/, audits/
│   ├── architecture-profiles/<style>/            # profile.yml, controls.yml ; fitness/ (exemples)
│   ├── integrations/claude-code/                 # manifeste, bloc CLAUDE.md
│   ├── integrations/ci/                          # modèles GitHub Actions / GitLab CI pour les projets
│   ├── tools/engstd.py + tools/lib/engstd/       # moteur
│   ├── project/                                  # modèles des fichiers propres au projet
│   └── policies/, checklists/, … (1.x)           # fichiers de redirection vers les nouveaux chemins
├── .claude/skills/                       # skills Claude Code (distribuées + `standards-maintenance`, interne)
├── scripts/install.sh, install.ps1       # installateurs
├── docs/                                 # documentation du framework (non distribuée)
├── tests/                                # tests automatisés et projets de démonstration
├── VERSION, CHANGELOG.md, …
└── .github/workflows/, .gitlab-ci.yml    # CI du framework lui-même
```

Dans le projet cible, l'installation produit la même arborescence sous `engineering-framework/`, plus `.claude/skills/<skills distribuées>`.

## 3. Core

### 3.1 Domaines et préfixes

| Domaine | Préfixe | Domaine de maturité |
|---|---|---|
| security | `SEC` | Security |
| code-quality | `CQ` | Code Quality |
| architecture | `ARC` | Architecture |
| performance | `PERF` | Performance |
| testing | `TST` | Testing |
| reliability | `REL` | Reliability |
| observability | `OBS` | Reliability (agrégé) |
| documentation | `DOC` | Documentation |
| devsecops | `DSO` | DevSecOps |
| maintainability | `MNT` | Maintainability |

### 3.2 Modèle de contrôle
Défini par [`core/schemas/control.schema.json`](../../engineering-framework/core/schemas/control.schema.json) et documenté dans [`docs/controls/`](../controls/README.md). Points clés :

- **ID stable** `PRÉFIXE-ZONE-NNN` (ex. `SEC-AUTHZ-002`) : jamais réutilisé ni renuméroté. Un contrôle retiré passe en `deprecated` avec `replaced_by`.
- **Applicabilité explicable** : `level` (`baseline` / `conditional` / `risk-based`), `min_risk_tier`, `components`, `architectures`, `features_any`, `conditions`. Le moteur produit une justification pour chaque décision `APPLICABLE` / `NOT_APPLICABLE`.
- **Vérification** : `mode` (`automated` / `manual` / `automated_and_manual`), méthode, preuves attendues, `checks` (ID des vérifications automatisées qui produisent la preuve).
- **Références** : `{source, id}` contrôlées par le registre `core/standards/references.yml` (motif d'ID par source, liste exhaustive des 345 ID pour l'ASVS 5.0.0).
- **Statut d'implémentation** : `implemented`, `draft`, `planned`, `deprecated`. Seuls les contrôles `implemented` sont évalués.

### 3.3 Statuts, verdicts, sévérités — vocabulaire unique

| Notion | Valeurs |
|---|---|
| Résultat d'un check ou d'un contrôle | `PASS`, `FAIL`, `WARNING`, `NOT_APPLICABLE`, `NOT_RUN`, `ERROR` |
| Verdict d'un rapport | `GO`, `GO_WITH_CONDITIONS`, `NO_GO`, `INSUFFICIENT_EVIDENCE` |
| Sévérité | `critical`, `high`, `medium`, `low`, `info` |
| Statut d'un finding | `OPEN`, `FIXED`, `ACCEPTED`, `FALSE_POSITIVE` |
| Confiance d'un finding | `high` (confirmé, reproductible), `medium`, `low` (hypothèse) |

Règles invariantes, testées :
- `NOT_RUN` et `ERROR` ne comptent jamais comme `PASS`.
- Un `PASS` sans preuve est rétrogradé en `NOT_RUN`.
- Une exception ne change jamais un statut : un `FAIL` couvert reste `FAIL`, annoté de l'ID d'exception. Seul son effet bloquant devient une condition.
- Précédence des verdicts : `NO_GO` > `INSUFFICIENT_EVIDENCE` > `GO_WITH_CONDITIONS` > `GO`.

### 3.4 Risque et sélection
`core/risk/risk-model.yml` calcule un **niveau de risque** (`low`, `moderate`, `high`, `critical`) comme le **maximum** des niveaux de chaque facteur (criticité métier, classification des données, exposition réseau, exigences réglementaires, multi-tenant, disponibilité), complété par des règles d'escalade (ex. internet + données confidentielles ⇒ au moins `high`). Chaque facteur renseigné apparaît dans la justification. Un facteur non renseigné (`REPLACE_ME`) est traité de manière **prudente** (`high`) et signalé : l'absence d'information ne réduit jamais les exigences.

Le niveau de risque détermine les contrôles `risk-based` applicables et la politique de quality gate par défaut (`internal` / `default` / `strict`).

## 4. Technology Packs

Chaque pack est un dossier `technology-packs/<langage>/<framework>/` décrit par `pack.yml` (schéma `pack.schema.json`) : identifiant, version, statut (`implemented` / `planned`), technologies et versions supportées, préfixe de contrôles, marqueurs de détection, dépendances, outils recommandés, fichiers de contrôles et de checks, limites connues.

| Pack | Statut V2.0 | Contenu |
|---|---|---|
| `java/spring-boot` | **implémenté** | contrôles `SPRING-*`, checks Maven/Gradle, checklist, guide de revue |
| `typescript/angular` | **implémenté** | contrôles `NG-*`, checks npm/pnpm/yarn, checklist, guide de revue |
| `python/django` | planifié | `pack.yml` (détection) + README ; aucun contrôle |
| `dart/flutter` | planifié | idem |
| `typescript/react` | planifié | idem |
| `javascript/nodejs` | planifié | idem |

Un pack **planifié** est détecté (pour avertir), mais le moteur indique explicitement que **seuls les contrôles du Core s'appliquent** à ce composant : aucune prise en charge n'est revendiquée.

## 5. Architecture Profiles

Deux axes distincts dans le profil projet :
- `architecture.style` — topologie : `monolith`, `modular-monolith`, `microservices`, `hybrid`, `serverless` ;
- `architecture.internal_structure` — organisation interne : `layered`, `hexagonal`, `clean`, `none`.

Les valeurs 1.x `layered` et `hexagonal` dans `style` sont acceptées et reportées dans `internal_structure`, avec un avertissement ; `style` reste alors non défini (`REPLACE_ME`) plutôt que d'être supposé `monolith`, car une structure en couches ne dit rien de la topologie. Sans style renseigné, aucun contrôle de profil d'architecture n'est sélectionné et le moteur le signale.

Un style `hybrid` sélectionne les contrôles `HYB-*` (dont la carte des contextes, déclarée et tenue par le projet) et les contrôles de communication inter-services du profil `microservices` déclarés applicables à `hybrid`. Le moteur ne sait pas quelles parties du dépôt relèvent de quel style : il n'existe pas de champ `architecture.contexts` en 2.0.

Les **fitness functions** sont des contrôles d'architecture vérifiables en continu :
- **exécutables** par le moteur (`engstd fitness`) à partir de `project/architecture-rules.yml` : modules (paquets Java ou chemins TypeScript), dépendances interdites, dépendances autorisées seulement, cycles, conventions de nommage ;
- **déléguées** à des outils spécialisés lorsqu'ils sont configurés (ArchUnit / Spring Modulith dans les tests Java, dependency-cruiser côté TypeScript), avec des exemples fournis ;
- **manuelles** et documentées lorsqu'aucun outil ne s'applique (ex. contrats inter-services).

## 6. Moteur `engstd`

| Commande | Rôle | Sortie |
|---|---|---|
| `validate` | Valide catalogue, packs, profils, checks, politiques, références (+ fichiers projet avec `--project`) | texte, code retour |
| `detect` | Composants, technologies, versions, CI, outils disponibles et versions | texte / JSON |
| `controls` | Contrôles applicables et non applicables, avec justification | Markdown / JSON |
| `gate` | Exécute les checks, applique politique et exceptions | rapport MD / JSON / SARIF, journaux |
| `report` | Construit un rapport d'audit à partir d'évaluations et de findings | MD / JSON / SARIF |
| `assess` | Évaluation de maturité | MD / JSON |
| `fitness` | Règles d'architecture | texte / JSON |
| `profile` | Vérifie et migre le profil projet | texte |

Exécution contrôlée : arguments en liste (pas de shell), répertoire de travail borné au projet, timeout par check, code retour conservé, sorties tronquées et **expurgées des secrets** avant stockage, outil absent ⇒ `NOT_RUN`, version trop ancienne ⇒ `NOT_RUN`, code retour inattendu ou timeout ⇒ `ERROR`.

Codes retour de `gate` et `report` : `0` = `GO` ou `GO_WITH_CONDITIONS`, `1` = `NO_GO`, `3` = `INSUFFICIENT_EVIDENCE`, `2` = erreur d'usage ou de configuration.

## 7. Intégration agent

`integrations/claude-code/integration.yml` déclare les skills distribuées, le bloc à insérer dans `CLAUDE.md` et les entrées `.gitignore`. Les installateurs lisent ces données au lieu de les coder en dur. Une intégration future (autre agent) ajouterait un dossier `integrations/<agent>/` sans toucher au Core.

Les skills suivent le format natif de Claude Code (`.claude/skills/<nom>/SKILL.md`, frontmatter `name` / `description`). Elles s'appuient sur le moteur quand il est disponible, sinon basculent en mode manuel et marquent `NOT_RUN` ce qui exige le moteur.

## 8. Décisions d'architecture

### D1 — La racine distribuée reste `engineering-framework/`
- **Contexte** : la mission décrit `core/controls/catalog.yml` et `technology-packs/…`. La 1.x installe un dossier unique `engineering-framework/` dans le projet cible.
- **Décision** : `core/`, `technology-packs/`, `architecture-profiles/`, `integrations/` et `tools/` vivent **sous** `engineering-framework/`, dans le dépôt source comme dans le projet cible. Les chemins de la mission s'entendent relativement à cette racine.
- **Raisons** : chemins identiques dans le dépôt source et dans les projets (les skills fonctionnent partout), principe « deux emplacements seulement » préservé, installation = copie d'un arbre.
- **Alternative rejetée** : dossiers à la racine du dépôt source, réorganisés à l'installation. Elle complique les installateurs et casse la correspondance des chemins.

### D2 — Moteur en Python ≥ 3.9 avec PyYAML pour seule dépendance ; installateurs sans Python
- **Raisons** : Python est présent par défaut sur Linux et macOS (3.9 avec les Command Line Tools) ; YAML est le format des fichiers édités par des humains. La validation de schéma est faite par un validateur JSON Schema minimal intégré, qui couvre le sous-ensemble utilisé, au lieu d'ajouter `jsonschema`.
- **Conséquence** : sans Python, l'installation fonctionne toujours et les skills passent en mode manuel. Ce mode est documenté.
- **Alternatives rejetées** : Node.js (absent des projets Java), Java (absent des projets Angular), réécriture des installateurs en Python (régression pour les postes Windows sans Python).

### D3 — Aucun chemin 1.x n'est supprimé en 2.x
Les fichiers déplacés laissent un fichier de redirection. Le retrait est réservé à une future 3.0 et sera annoncé.

### D4 — Versionnement par tags et verrouillage par projet
L'installateur résout une version publiée (`vX.Y.Z`), l'enregistre dans `project/framework.lock`, et réinstalle cette version tant qu'on ne demande pas `--update`. Il refuse de franchir une version majeure sans `--allow-major` ou `--version` explicite. Sans tag publié, il installe `main` en l'indiquant clairement. Voir [`docs/development/versioning.md`](../development/versioning.md).

### D5 — Les modifications locales sont détectées, jamais écrasées silencieusement
L'installateur enregistre l'empreinte de chaque fichier installé (`.install-manifest`). Pour les installations 1.x, qui n'ont pas de manifeste, il compare aux empreintes de toutes les versions historiques des fichiers (`scripts/legacy-checksums.txt`). Les fins de ligne sont normalisées avant calcul. Par défaut, il s'arrête sans rien modifier si un fichier personnalisé devait être remplacé ou supprimé. Les options `--on-modified keep` et `--on-modified overwrite` (avec sauvegarde) laissent le choix à l'utilisateur.

### D6 — Vocabulaire unique de verdicts et de statuts
Voir §3.3. Les anciens verdicts (`APPROVED`, `REJECTED`, `REQUEST_CHANGES`…) sont mis en correspondance dans le [guide de migration](../getting-started/migration-1.x-to-2.0.md).

### D7 — Les skills restent dans `.claude/skills/` du dépôt source
C'est l'emplacement natif de Claude Code : les skills sont utilisables pendant la maintenance du framework, et les anciens installateurs, qui copient `.claude/skills/`, continuent de fonctionner. La liste des skills **distribuées** est déclarée dans `integrations/claude-code/integration.yml`. `standards-maintenance`, propre au dépôt, n'est pas distribuée.

### D8 — Le suivi du dossier projet par git est un choix explicite
Le bloc `.gitignore` passe de `engineering-framework/` à `engineering-framework/*`. L'effet par défaut est le même, mais la ré-inclusion devient possible. L'option `--track-project-config` ajoute `!engineering-framework/project/` pour versionner le profil, les exceptions et le lock, ce qui est nécessaire pour exécuter les quality gates en CI.

## 9. Limites assumées de la V2.0
- Pas d'intégration native avec l'API d'un serveur SonarQube : seul le lancement de `sonar-scanner` avec attente du quality gate est pris en charge.
- Les fitness functions intégrées analysent les imports Java et TypeScript par motifs textuels, sans compilation : alias complexes, réflexion et injection dynamique ne sont pas vus.
- Le score de maturité est un **indicateur de pilotage**, pas une certification.
- Les packs Django, Flutter, React et Node.js sont planifiés, pas implémentés.
