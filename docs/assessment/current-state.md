# Diagnostic de l'existant — `engineering-standards` 1.x

- **Référence auditée** : commit `5d7ef8a` (branche `main`, identique à `origin/main` au moment de l'audit), 19 commits, aucun tag.
- **Date** : 2026-12-04.
- **Méthode** : lecture intégrale des 32 fichiers suivis (≈ 1 700 lignes), exécution réelle de `scripts/install.sh` sur un projet de démonstration isolé (copie du script pointant vers le dépôt local, dans un répertoire temporaire). Aucun projet utilisateur n'a été touché.
- **Non exécuté** : `scripts/install.ps1` (PowerShell indisponible au moment du diagnostic) ; tests sous macOS (bash 3.2) et Windows. Les constats sur ces environnements sont des **analyses statiques**, signalées comme telles.

## 1. État actuel

### 1.1 Nature du dépôt
Le dépôt est un **cadre de gouvernance documentaire** pour du développement assisté par Claude Code sur une stack Java/Spring Boot + Angular/TypeScript. Il ne contient aucun code exécutable hormis deux installateurs. Il n'a ni tests, ni CI, ni version publiée.

### 1.2 Inventaire et responsabilités

| Composant | Fichiers | Responsabilité |
|---|---|---|
| Skills Claude Code | `.claude/skills/*/SKILL.md` (8) | 2 skills d'implémentation (`spring-boot-baseline`, `angular-baseline`), 6 skills de revue (`code-review`, `security-audit`, `architecture-review`, `full-audit`, `release-readiness`, `remediate-findings`) |
| Règles agent | `engineering-framework/CLAUDE.md` | Mission, vérification, rapport de fin, autorité |
| Politiques | `policies/security-policy.md`, `policies/quality-policy.md` | 15 contrôles de sécurité obligatoires, matrice de tests d'autorisation, format d'exception, SOLID, tests, performance |
| Baselines techno | `backend-spring/README.md`, `frontend-angular/README.md` | Points de revue Spring Security, persistance, fiabilité ; sécurité Angular, TypeScript strict, performance |
| Checklists | `checklists/{backend,frontend,production}.md` | Critères de sortie (17 + 14 + 13 cases) |
| Procédures d'audit | `audits/{code-review,security-audit,release-audit,change-risk-matrix}.md` | Procédures opératoires, matrice risque → revue minimale |
| Modèles | `templates/{adr,audit-report,finding}.md` | Modèles Markdown |
| Quality gates | `quality-gates/{pipeline-policy,commands.example}.md` + `commands.md` généré | Étapes CI recommandées, exemples de commandes |
| Référentiels | `standards/{README,source-register}.md` | ASVS 5.0.0, API Top 10, SSDF 1.1, ISO 25010:2023, docs Spring/Angular |
| Profil projet | `project/project-profile.yml` | Versions, criticité, classification, architecture, ownership |
| Installateurs | `scripts/install.sh` (365 l.), `scripts/install.ps1` (386 l.) | Copie, détection des versions, génération de `commands.md`, blocs balisés dans `CLAUDE.md` et `.gitignore` |

### 1.3 Fonctionnalités existantes vérifiées
Constats issus de l'exécution de `install.sh` sur un projet `backend/pom.xml` + `frontend/package.json` + `.github/workflows/` :

| Fonctionnalité | Résultat observé |
|---|---|
| Installation initiale | OK — skills, `engineering-framework/`, profil créé |
| Détection Java / Spring Boot / Angular / TypeScript / CI | OK — `21`, `3.3.4`, `18.2.0`, `5.5.2`, GitHub Actions |
| Préservation d'un `CLAUDE.md` existant | OK — bloc balisé ajouté, reste intact |
| Préservation d'un `.gitignore` existant | OK — bloc balisé ajouté |
| Idempotence (2ᵉ exécution) | OK — empreintes SHA-256 identiques avant/après |
| Profil jamais écrasé | OK |
| `bash -n scripts/install.sh` | OK |

## 2. Points forts

1. **Principes solides et cohérents** : pas d'auto-approbation, `NOT RUN` ≠ `PASS`, priorité aux versions réelles, exceptions datées et approuvées, autorisation côté serveur. Ces principes sont la valeur centrale du framework et doivent être conservés à l'identique.
2. **Honnêteté des limites** : le README et les référentiels refusent explicitement toute revendication de certification ou de conformité.
3. **Installation non intrusive** : deux emplacements seulement dans le projet cible, blocs balisés idempotents, profil jamais écrasé.
4. **Détection réelle plutôt que supposée** : `commands.md` signale ce qui manque (plugin absent, script absent, CI absente) au lieu de le deviner.
5. **Séparation implémentation / revue** déjà présente dans les skills.
6. **Contenu technique pertinent** : matrice d'autorisation (anonyme, mauvais rôle, mauvais propriétaire, mauvais tenant…), matrice de risque des changements, points Spring Security précis (ordre des matchers, CSRF, actuator, JWT).

## 3. Problèmes identifiés

Gravité : **H** (élevée) / **M** (moyenne) / **F** (faible). Statut : **vérifié** (exécution ou lecture directe) / **analyse statique** (non exécuté).

### 3.1 Contenu normatif

| # | Problème | Gravité | Statut | Composants |
|---|---|---|---|---|
| C1 | **Aucun identifiant de règle.** Une exigence ne peut être ni citée, ni tracée d'un audit à l'autre, ni filtrée, ni rattachée à une vérification. | H | vérifié | tous les `.md` normatifs |
| C2 | **Duplication des règles.** Exemple : « requêtes paramétrées » apparaît dans `security-policy.md` (n°4), `backend-spring/README.md`, `checklists/backend.md`, `spring-boot-baseline`, `full-audit` et `engineering-framework/CLAUDE.md`, avec des formulations différentes. Toute évolution doit être répercutée à la main en 6 endroits. | H | vérifié | politiques, checklists, skills |
| C3 | **Vocabulaires de verdict incohérents** : `APPROVE/APPROVE_WITH_COMMENTS/REQUEST_CHANGES` (`audits/code-review.md`), `APPROVED/APPROVED WITH CONDITIONS/REJECTED` (`security-audit`, `full-audit`, `audit-report.md`), `GO/GO WITH CONDITIONS/NO-GO` (`release-readiness`). Aucun verdict ne représente « preuves insuffisantes ». | M | vérifié | skills, `audits/`, `templates/` |
| C4 | **Statuts incohérents** : couverture `PASS/FAIL/PARTIAL/NOT RUN` (rapport), finding `Open/In progress/Fixed/Accepted/False positive`. Pas de `NOT_APPLICABLE` ni `ERROR`. | M | vérifié | `templates/` |
| C5 | **Références normatives imprécises** : ASVS cité au niveau du document, jamais au niveau de l'exigence. La skill `security-audit` interdit (à juste titre) de citer des ID non vérifiés, mais le framework n'en fournit aucun. | M | vérifié | `standards/`, skills |
| C6 | **Mélange des langues** : README et commentaires du profil en français ; politiques, checklists, skills et procédures en anglais. | F | vérifié | tout le dépôt |
| C7 | **Architecture : deux axes confondus.** `architecture.style` mélange topologie de déploiement (`modular-monolith`, `microservices`) et structure interne (`layered`, `hexagonal`). `monolith` et `serverless` sont absents. | M | vérifié | profil, `decision-guide.md` |
| C8 | **Valeurs par défaut qui ressemblent à des décisions** : `business_criticality: "medium"`, `data_classification: "internal"`, `internet_exposed: true`, `multi_tenant: false`, `style: "modular-monolith"` sont pré-remplies. Un auditeur ne peut pas distinguer une décision humaine d'une valeur par défaut non revue. | H | vérifié | profil |
| C9 | **Le profil est limité à une stack fixe** (`stack.backend` Java, `stack.frontend` Angular) : aucun moyen de déclarer une autre technologie. | M | vérifié | profil |

### 3.2 Automatisation et preuves

| # | Problème | Gravité | Statut | Composants |
|---|---|---|---|---|
| A1 | **Aucun quality gate exécutable.** `commands.md` est une liste de commandes à lancer à la main ; rien n'exécute, ne mesure de timeout, ne conserve un code de retour ni ne produit de résultat structuré. | H | vérifié | `quality-gates/` |
| A2 | **Aucun format machine** pour les findings et rapports (pas de JSON, pas de SARIF) : impossible d'intégrer les résultats à une CI ou une plateforme de code scanning. | H | vérifié | `templates/` |
| A3 | **Pas d'adaptation au risque** : les mêmes exigences s'appliquent à un outil interne et à une application exposée manipulant des données sensibles ; le profil est lu mais ne pilote aucune sélection explicable. | M | vérifié | skills, profil |
| A4 | **Pas d'évaluation de maturité** ni de vérification continue de l'architecture (fitness functions). | M | vérifié | — |
| A5 | **Exceptions non outillées** : format décrit en prose (`security-policy.md`), sans fichier, sans contrôle d'expiration. | M | vérifié | `policies/` |

### 3.3 Installateurs

| # | Problème | Gravité | Statut | Composants |
|---|---|---|---|---|
| I1 | **Aucun verrouillage de version** : les deux scripts clonent `main` (`git clone --depth 1`) à chaque exécution. Tout push sur `main` est reçu par chaque projet à sa prochaine réinstallation, changements incompatibles compris. | H | vérifié | `install.sh`, `install.ps1` |
| I2 | **Écrasement silencieux de fichiers modifiés localement.** Vérifié : une note ajoutée dans `quality-gates/commands.example.md` est perdue à la réinstallation, alors que `commands.md` (généré) recommande précisément d'y écrire les notes projet. | H | vérifié | `install.sh`, `commands.md` généré |
| I3 | **Fichiers obsolètes jamais retirés** : `cp -r` superpose ; un fichier supprimé ou renommé en amont reste installé indéfiniment, et rien ne distingue un fichier obsolète d'un fichier ajouté par l'utilisateur. | M | vérifié | installateurs |
| I4 | **Pas de `--dry-run`, de sauvegarde ni de restauration** : une erreur au milieu de l'installation laisse le projet dans un état partiel. | M | vérifié (lecture) | installateurs |
| I5 | **Le profil projet est ignoré par git** (`engineering-framework/` entier dans le bloc `.gitignore`) : les décisions humaines (criticité, ownership…) ne sont ni partagées avec l'équipe ni disponibles en CI. De plus, la règle `engineering-framework/` exclut le dossier entier, ce qui empêche git de ré-inclure un sous-dossier par négation (`!engineering-framework/project/` est sans effet). | M | vérifié (`git check-ignore`) | bloc `.gitignore` |
| I6 | **`mapfile` est incompatible avec bash 3.2**, la version livrée par défaut sur macOS. Dès qu'un système de CI est détecté, `install.sh` échoue sous `set -e` sur un macOS sans bash récent. | H | analyse statique (`mapfile` existe depuis bash 4.0) | `install.sh` l.111 |
| I7 | **Duplication intégrale bash / PowerShell** (≈ 750 lignes au total) : listes de skills, de dossiers, bloc `CLAUDE.md` et bloc `.gitignore` codés en dur deux fois. Divergences déjà présentes : l'en-tête de `install.ps1` ne mentionne pas spotless alors que le code le gère ; l'extraction de la version Spring Boot utilise deux méthodes différentes (`grep -A5` contre une regex sur `</artifactId>\s*<version>`). | M | vérifié (lecture) | installateurs |
| I8 | **`install.ps1` dépend de `$env:TEMP`**, absent hors Windows : le script ne fonctionne pas avec PowerShell 7 sous Linux/macOS. | F | analyse statique | `install.ps1` l.57 |
| I9 | **Échec de `git clone` non détecté par `install.ps1`** : avec Windows PowerShell 5.1, `$ErrorActionPreference = "Stop"` ne s'applique pas aux commandes natives. Un clone échoué produit une erreur secondaire peu claire au `Copy-Item`. | F | analyse statique | `install.ps1` l.91 |
| I10 | **Fins de ligne** : sous Windows avec `core.autocrlf=true` (défaut de Git for Windows), `install.ps1` installe des fichiers en CRLF. Toute comparaison d'empreintes entre installations doit normaliser les fins de ligne. | F | analyse statique | `install.ps1` |
| I11 | **Aucune vérification d'intégrité** au-delà de celle du transport git ; aucune possibilité d'épingler un commit attendu. | M | vérifié (lecture) | installateurs |
| I12 | **Checkstyle jamais détecté sous Maven** : les deux scripts cherchent l'artefact `checkstyle-maven-plugin`, alors que le plugin s'appelle `maven-checkstyle-plugin`. Un projet Maven qui configure Checkstyle reçoit un `commands.md` qui l'invite à l'ajouter. Corrigé en 2.0 (constat fait pendant la mise en œuvre, après cet état des lieux). | F | vérifié (lecture) | `install.sh` l.254, `install.ps1` l.266 (commit `5d7ef8a`) |

### 3.4 Gouvernance du dépôt lui-même

| # | Problème | Gravité | Statut |
|---|---|---|---|
| G1 | Aucun test, aucune CI : les installateurs, seule partie exécutable, n'ont jamais été testés automatiquement. | H | vérifié |
| G2 | Ni `VERSION`, ni `CHANGELOG`, ni tag, ni politique de compatibilité. | H | vérifié |
| G3 | Ni `CONTRIBUTING.md` ni `SECURITY.md`. | F | vérifié |
| G4 | Ajouter une skill impose de modifier 5 endroits à la main (dossier, README, `engineering-framework/CLAUDE.md`, bloc pointeur et bloc `.gitignore` dans **chacun** des deux scripts). | M | vérifié |
| G5 | Le `CLAUDE.md` racine (créé juste avant cet audit) affirme que le contenu est en français, ce qui est inexact pour les politiques et les skills (voir C6). | F | vérifié |

## 4. Dépendances entre composants

```text
skills ──lit──► engineering-framework/project/project-profile.yml
   │      └─lit──► policies/, backend-spring/, frontend-angular/, checklists/, templates/, audits/
   └─écrit──► audits/<date-heure>-full-audit.md (projet cible)

install.sh / install.ps1 ──clone──► github.com/suprac0de/engineering-standards@main
   ├─copie──► .claude/skills/ (toutes), engineering-framework/<9 dossiers codés en dur>
   ├─crée si absent──► project/project-profile.yml (+ détection versions)
   ├─régénère──► quality-gates/commands.md
   └─bloc balisé──► CLAUDE.md, .gitignore (liste des 8 skills codée en dur)
```

**Couplages critiques** :
- Les skills référencent des chemins `engineering-framework/...` : déplacer un fichier sans laisser de redirection casse les skills **déjà installées** chez les projets qui n'ont pas encore mis à jour, ainsi que les liens éventuels dans leur propre documentation.
- Les noms de skills sont dupliqués dans 5 emplacements (voir G4).
- Le profil projet est le seul fichier propre au projet : sa structure est un contrat implicite avec les installations existantes.

## 5. Risques techniques

| Risque | Probabilité | Impact | Atténuation retenue pour la V2 |
|---|---|---|---|
| R1 — Une évolution de `main` casse des projets à leur prochaine réinstallation | Élevée | Élevé | Verrouillage de version (fichier lock), résolution par tags, refus des changements de MAJOR sans `--allow-major` |
| R2 — Perte de personnalisations locales lors d'une mise à jour | Élevée (vérifiée) | Moyen | Manifeste d'installation avec empreintes, détection des fichiers modifiés, arrêt par défaut, sauvegarde et restauration |
| R3 — Régression des installations 1.x lors du passage en V2 (chemins déplacés) | Moyenne | Élevé | Fichiers de redirection aux anciens chemins, empreintes connues des fichiers 1.x pour distinguer « non modifié » de « personnalisé », guide de migration |
| R4 — Un outil absent ou une commande non exécutée interprété comme un succès | Moyenne (si moteur naïf) | Élevé | Statuts `NOT_RUN` / `ERROR` explicites, verdict `INSUFFICIENT_EVIDENCE`, tests dédiés |
| R5 — Catalogue de contrôles incohérent (ID dupliqués, références inventées) | Moyenne | Élevé | Validateur automatique en CI, registre des références avec motif d'ID, liste officielle des ID ASVS 5.0.0 |
| R6 — Divergence bash / PowerShell | Élevée (déjà observée) | Moyen | Données partagées (manifestes texte) lues par les deux scripts, mêmes scénarios de test pour les deux |
| R7 — Exécution de commandes dangereuses par le moteur de gates | Faible | Élevé | Exécution sans shell (argv), commandes définies dans des fichiers versionnés, timeouts, masquage des secrets dans les journaux |
| R8 — Score de maturité perçu comme une certification | Moyenne | Moyen | Plafonds sur les contrôles critiques non vérifiés, avertissement explicite dans chaque rapport |
| R9 — Dépendance du moteur à Python, absent sur certains postes Windows | Moyenne | Moyen | L'installateur ne dépend pas de Python ; les skills fonctionnent en mode manuel et marquent `NOT_RUN` ce qui exige le moteur |

## 6. Éléments à conserver

- Les **principes non négociables** (README, `engineering-framework/CLAUDE.md`) : inchangés.
- Les **noms des 8 skills** et leur séparation implémentation / revue.
- L'**emplacement d'installation** : `.claude/skills/` et un dossier unique `engineering-framework/`.
- Les **blocs balisés** `<!-- engineering-framework:start/end -->` et `# engineering-framework:start/end`, et la garantie de ne jamais toucher au reste de `CLAUDE.md` et `.gitignore`.
- La **règle « profil jamais écrasé »** et la détection automatique des versions.
- La **génération de `quality-gates/commands.md`** à partir de ce qui est détecté.
- Le **chemin des rapports** `audits/` dans le projet audité.
- La **langue de rapport** (`project.reporting_language`, français par défaut).
- Tout le **contenu technique** des politiques, baselines et checklists : il est migré dans le catalogue, pas supprimé.

## 7. Améliorations proposées (résumé)

| Amélioration | Résout | Composants concernés |
|---|---|---|
| Catalogue central de contrôles à ID stables, avec schéma et validateur | C1, C2, C5, R5 | nouveau `core/controls/`, politiques, checklists |
| Séparation Core / Technology Packs / Architecture Profiles / intégrations d'agents | C7, C9, extensibilité | nouveaux dossiers, baselines, checklists |
| Modèle commun de finding, de rapport et de verdict (MD / JSON / SARIF) | C3, C4, A2 | `templates/`, skills |
| Moteur de quality gates (détection d'outils, exécution contrôlée, statuts, politiques, exceptions) | A1, A5, R4, R7 | nouveau `tools/`, `quality-gates/` |
| Modèle de risque explicable et sélection des contrôles | A3, C8 | profil, nouveau `core/risk/` |
| Évaluation de maturité et fitness functions d'architecture | A4 | nouveaux `core/maturity/`, `architecture-profiles/` |
| Installateurs : version, verrouillage, dry-run, détection des modifications, sauvegarde/restauration, compatibilité bash 3.2 | I1–I11, R1–R3, R6 | `scripts/` |
| Versionnement, changelog, politique de compatibilité, guide de migration | G2, R1 | racine, `docs/` |
| Tests automatisés et CI GitHub/GitLab | G1 | nouveaux `tests/`, `.github/`, `.gitlab-ci.yml` |

L'architecture cible est décrite dans [`docs/architecture/target-architecture.md`](../architecture/target-architecture.md), et le découpage en lots dans [`implementation-plan.md`](implementation-plan.md).

## 8. Suppressions

**Aucun composant existant n'est supprimé en V2.0.** Les fichiers dont le contenu migre (politiques, baselines, checklists, procédures, modèles) laissent à leur ancien chemin un fichier de redirection, pour ne casser ni les skills 1.x encore installées ni les liens des projets. Leur retrait éventuel relève d'une future version majeure (3.0) et sera annoncé dans le `CHANGELOG`.
