# Plan d'implémentation V2

Écarts entre l'existant ([diagnostic](current-state.md)) et la cible ([architecture](../architecture/target-architecture.md)), découpés en lots indépendants et ordonnés.

## 1. Écarts

| Exigence de la mission | Existant 1.x | Écart |
|---|---|---|
| Catalogue central, ID stables, validateur | Règles en prose dupliquées | Total |
| Séparation Core / Packs / Profils / Agents | Dossiers par type de document | Total |
| Quality gates exécutables | Liste de commandes | Total |
| Statuts PASS/FAIL/WARNING/N/A/NOT_RUN/ERROR | PASS/FAIL/PARTIAL/NOT RUN | Partiel |
| Exceptions traçables et expirables | Format en prose | Partiel |
| Findings standardisés, rapports MD/JSON/SARIF | Modèles Markdown | Partiel (MD seul) |
| Verdicts GO / GO WITH CONDITIONS / NO-GO / INSUFFICIENT EVIDENCE | 3 vocabulaires différents | Partiel |
| Risque et maturité | Profil non exploité | Total |
| Fitness functions | Mention dans une skill | Total |
| Skills : project-assessment, performance-audit, testing-audit, standards-maintenance, AI challenge | Absentes | Total |
| Installateurs : version, dry-run, packs, update, prérequis, intégrité, sauvegarde, restauration | Aucun | Total |
| VERSION, CHANGELOG, migration, compatibilité | Aucun | Total |
| Tests et CI | Aucun | Total |

## 2. Ordre retenu et justification

L'ordre de la mission est conservé, avec deux ajustements dictés par des dépendances réelles :
- les **schémas et le validateur** (lot 3) sont écrits en même temps que le catalogue (lot 2), car chaque fichier de contrôle doit être validé dès son écriture ;
- le **modèle de findings et de rapports** (lot 5) précède les quality gates (lot 6), car le moteur de gates produit des rapports dans ce modèle.

## 3. Lots

### Lot 1 — Architecture Core
- **Objectif** : créer l'arborescence `core/`, `technology-packs/`, `architecture-profiles/`, `integrations/`, `tools/` ; migrer les politiques, procédures, modèles et référentiels sous `core/` ; laisser des redirections aux chemins 1.x.
- **Fichiers** : `engineering-framework/core/**`, fichiers de redirection 1.x.
- **Dépendances** : aucune.
- **Risques** : liens cassés dans les skills 1.x installées. Atténuation : redirections et vérificateur de liens.
- **Tests** : vérification des liens internes (`tools/dev/check_links.py`).
- **Acceptation** : chaque ancien chemin existe encore et renvoie vers son successeur ; aucun lien interne cassé.

### Lot 2 — Catalogue des contrôles
- **Objectif** : définir une seule fois chaque exigence universelle (10 domaines), avec ID stable, applicabilité, vérification, preuves, références ASVS 5.0.0 / CWE / API Top 10 2023 / SSDF / ISO 25010, remédiation et statut.
- **Fichiers** : `core/controls/catalog.yml`, `core/controls/<domaine>/*.yml`, `core/standards/references.yml`, `core/standards/data/owasp-asvs-5.0.0-ids.txt`.
- **Dépendances** : lot 1.
- **Risques** : références inventées. Atténuation : liste officielle des ID ASVS téléchargée depuis le dépôt OWASP au tag `v5.0.0` (empreinte SHA-256 consignée), contrôle de chaque référence par le validateur.
- **Acceptation** : chaque règle 1.x est rattachée à au moins un contrôle (table de correspondance dans `docs/controls/legacy-mapping.md`).

### Lot 3 — Validateur du catalogue
- **Objectif** : `engstd validate` détecte ID dupliqués, champs manquants, références incorrectes, sévérités et statuts invalides, incohérences de schéma, préfixes usurpés, `refines` et `checks` pendants, fichiers orphelins.
- **Fichiers** : `core/schemas/*.schema.json`, `tools/lib/engstd/{schema,catalog,loader}.py`.
- **Tests** : catalogue réel valide ; une mutation par catégorie d'erreur (au moins 10 cas) ; comparaison avec `jsonschema` quand il est installé.
- **Acceptation** : `engstd validate` renvoie 0 sur le dépôt et non-0 sur chaque mutation.

### Lot 4 — Technology Packs
- **Objectif** : packs Spring Boot et Angular implémentés (contrôles `SPRING-*` / `NG-*`, checks, checklists, guides de revue) ; Django, Flutter, React et Node.js déclarés `planned` ; convention d'ajout.
- **Fichiers** : `technology-packs/**`, `docs/technology-packs/`.
- **Dépendances** : lots 2 et 3.
- **Tests** : détection sur projets de démonstration (Maven, Gradle KTS, Angular, multi-stack, inconnu, plusieurs fichiers de configuration, Flutter planifié).
- **Acceptation** : aucun pack planifié n'est présenté comme fonctionnel, ni par le moteur ni dans la documentation.

### Lot 5 — Findings et rapports
- **Objectif** : schémas `finding`, `evaluations`, `report` ; rendus Markdown, JSON et SARIF 2.1.0 ; calcul du verdict.
- **Fichiers** : `tools/lib/engstd/{findings,report,render_md,render_sarif,verdict}.py`, `core/templates/`.
- **Tests** : rapports PASS, FAIL, NOT_RUN, avec exceptions, avec plusieurs findings ; structure SARIF.
- **Acceptation** : les trois formats produits pour chaque scénario ; un `PASS` sans preuve est rétrogradé.

### Lot 6 — Quality Gates
- **Objectif** : moteur `engstd gate` : détection d'outils et de versions, exécution sans shell, timeouts, collecte et expurgation des sorties, parseurs (SARIF, Semgrep, Trivy, Gitleaks, npm audit), politiques `default` / `strict` / `internal`, exceptions avec expiration.
- **Fichiers** : `tools/lib/engstd/{runner,gates,parsers,policy,exceptions}.py`, `core/quality-gates/**`, `technology-packs/*/*/quality-gates/checks.yml`.
- **Risques** : commande non exécutée transformée en succès. Atténuation : tests dédiés avec de faux outils (absent, timeout, code inattendu, sortie illisible).
- **Acceptation** : chaque statut est atteignable et testé ; aucun chemin de code ne produit `PASS` sans exécution réussie.

### Lot 7 — Audits indépendants
- **Objectif** : procédures distinctes pour architecture, code, sécurité, performance, tests, release et challenge de code IA, toutes adossées au catalogue ; règles faits / hypothèses / recommandations.
- **Fichiers** : `core/audits/*.md`.
- **Acceptation** : chaque procédure indique les domaines de contrôles évalués, les preuves exigées et la commande `engstd report` correspondante.

### Lot 8 — Évaluation des risques
- **Objectif** : profil V2 (type d'application, exposition, utilisateurs, environnements, disponibilité, fonctionnalités) ; modèle de risque explicable ; sélection traçable ; `engstd profile migrate`.
- **Tests** : profils V1 et V2, champs inconnus traités de manière prudente, justification obligatoire pour une non-applicabilité forcée.

### Lot 9 — Maturity Assessment
- **Objectif** : `engstd assess` : score par domaine et global pondéré par la sévérité et la qualité des preuves, avec plafonds en cas de contrôle critique échoué ou non vérifié, seuil de couverture et plan priorisé.
- **Tests** : un contrôle critique non vérifié plafonne le score malgré 20 contrôles réussis ; les contrôles non applicables sont exclus du calcul ; une couverture insuffisante donne « preuves insuffisantes ».

### Lot 10 — Architecture Fitness Functions
- **Objectif** : `engstd fitness` (imports Java et TypeScript, modules, dépendances interdites ou autorisées seulement, cycles, nommage), check `core.architecture.fitness`, exemples ArchUnit et dependency-cruiser.
- **Tests** : projets Java et TypeScript de démonstration avec violation, cycle et alias.

### Lot 11 — Skills Claude Code
- **Objectif** : mettre à jour les 8 skills existantes ; ajouter `project-assessment`, `performance-audit`, `testing-audit`, `ai-code-challenge`, `standards-maintenance`.
- **Risques** : mécanismes fictifs. Atténuation : frontmatter limité à `name` et `description`, invocation par `/nom` ; n'utiliser que des commandes réellement implémentées.

### Lot 12 — Installateurs, versionnement, migrations
- **Objectif** : options `--version`, `--ref`, `--source`, `--update`, `--allow-major`, `--dry-run`, `--packs`, `--on-modified`, `--track-project-config`, `--expected-commit` ; prérequis ; verrouillage ; manifeste d'installation ; empreintes 1.x ; journal, sauvegarde et restauration automatique ; compatibilité bash 3.2 ; parité PowerShell. Plus `VERSION`, `CHANGELOG.md`, politique de compatibilité et guide de migration.
- **Tests** : installation initiale, réinstallation, mise à jour depuis une installation 1.x reconstruite depuis l'historique git, préservation des fichiers, dry-run, conflit, restauration après échec injecté, entrées invalides. Mêmes scénarios pour PowerShell quand `pwsh` est disponible.

### Lot 13 — CI/CD
- **Objectif** : workflows GitHub Actions (Linux, macOS, Windows) et GitLab CI pour le dépôt ; modèles de pipeline pour les projets adoptants (gate et upload SARIF).
- **Sécurité** : `permissions: contents: read`, aucun secret, `persist-credentials: false`, versions d'outils épinglées.

### Lot 14 — Documentation
README, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, `docs/` (getting-started, controls, technology-packs, audits, ci-cd, development) et rapport final `docs/assessment/v2-implementation-report.md`.

## 4. Plan de migration des projets 1.x

1. Relancer l'installateur avec `--dry-run` : il affiche les fichiers 1.x reconnus, ceux qui sont personnalisés et le passage de version majeure.
2. Relancer avec `--allow-major` (et `--on-modified keep` s'il y a des personnalisations à fusionner) : sauvegarde horodatée dans `engineering-framework/.backups/`.
3. Exécuter `engstd profile migrate` pour voir le profil converti et les points à revoir, puis `profile migrate --output <fichier>` pour l'écrire dans un nouveau fichier : profil 2 complet, valeurs 1.x reprises, sans les commentaires du fichier d'origine, qui n'est jamais modifié. Le relire, puis remplacer le profil à la main.
4. Remplir les nouveaux champs de risque ; exécuter `engstd controls` pour revoir la sélection.

Détails : [`docs/getting-started/migration-1.x-to-2.0.md`](../getting-started/migration-1.x-to-2.0.md).
