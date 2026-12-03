# Engineering Quality & Security Framework
**Stack de référence : Java / Spring Boot / Spring Security / Angular / TypeScript**  
**Agent cible : Claude Code**  
**Architecture : adaptable (monolithe modulaire, microservices, hybride)**

## Objectif
Ce dépôt fournit un cadre indépendant pour cadrer le développement assisté par IA, auditer les changements, automatiser les contrôles et décider si une livraison est acceptable. Il ne constitue ni une certification ni une garantie d'absence de vulnérabilité.

## Démarrage rapide
1. Installer le framework sur le projet cible (voir ci-dessous) — versions, commandes des quality gates et pointeur `CLAUDE.md` sont pris en charge automatiquement.
2. Compléter dans `engineering-framework/project/project-profile.yml` les champs métier/sécurité que le script n'a pas pu deviner (criticité, classification des données, modèle d'auth, propriétaires).
3. Relire `engineering-framework/quality-gates/commands.md` (généré automatiquement à partir de ce qui est réellement présent dans le projet) et combler les gates signalés comme non configurés (ex. plugin checkstyle absent, aucun script `lint`, aucune CI détectée).
4. Exécuter d'abord les contrôles sur une branche et examiner les faux positifs avant de les rendre bloquants.
5. Définir un responsable humain pour accepter les risques et autoriser la production.

## Installation détaillée

L'installation n'ajoute que **deux choses** à la racine du projet cible, pour ne pas polluer son arborescence :
- `.claude/skills/` — emplacement imposé par Claude Code pour que les skills soient détectées.
- `engineering-framework/` — un seul dossier qui contient tout le reste (policies, checklists, standards, templates, architecture, quality-gates, baselines backend/frontend, `project/project-profile.yml`, et le `CLAUDE.md` propre au framework).

Le script gère aussi le `.gitignore` du projet cible, pour qu'aucun des deux (ni le dossier `audits/` où `full-audit` écrit ses rapports) ne se retrouve sur le dépôt distant du projet.

Un script prêt à l'emploi fait tout cela en une commande, dans `scripts/`.

**Bash / Git Bash / Linux / macOS :**
```bash
curl -fsSL https://raw.githubusercontent.com/suprac0de/engineering-standards/main/scripts/install.sh -o install.sh
bash install.sh /chemin/vers/votre/projet
rm install.sh
```

**PowerShell (Windows) :**
```powershell
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/suprac0de/engineering-standards/main/scripts/install.ps1" -OutFile install.ps1
.\install.ps1 -TargetPath "C:\chemin\vers\votre\projet"
Remove-Item install.ps1
```

> `raw.githubusercontent.com` met en cache les fichiers quelques minutes côté GitHub. Si vous venez de pousser une modification du framework et que l'installation semble servir une ancienne version, ajoutez un paramètre anti-cache : `...install.ps1?nocache=$(Get-Random)`.

### Ce qui est automatique
- **`engineering-framework/project/project-profile.yml`** : créé uniquement s'il n'existe pas déjà. À sa création, le script détecte et remplit seul, quand les fichiers existent dans le projet cible : `java_version`/`spring_boot_version` et `build_tool` (depuis `pom.xml`/`build.gradle`), `angular_version`/`typescript_version` et `package_manager` (depuis `package.json`, `pnpm-lock.yaml`/`yarn.lock`). Le script affiche ce qu'il a détecté.
- **`CLAUDE.md` du projet** : jamais remplacé. Si le projet n'en a pas, le script en crée un minimal qui pointe vers `engineering-framework/CLAUDE.md` (où vit le contenu réel du framework). S'il en a déjà un, le script y insère (ou met à jour) un seul bloc balisé (`<!-- engineering-framework:start/end -->`) pointant vers `engineering-framework/CLAUDE.md`, sans toucher au reste du fichier.
- **`.gitignore` du projet** : le script y insère (ou met à jour) un bloc balisé (`# engineering-framework:start/end`) qui exclut les skills du framework sous `.claude/skills/`, tout `engineering-framework/`, et `audits/` (où `full-audit` écrit ses rapports) — sans toucher au reste du fichier. Ce bloc est systématiquement rafraîchi à chaque réinstallation, contrairement à `project-profile.yml`.
- **`engineering-framework/quality-gates/commands.md`** : régénéré intégralement à chaque exécution (ne pas l'éditer à la main) à partir de ce qui est réellement détecté dans le dépôt cible — Maven ou Gradle (et si checkstyle/spotbugs/jacoco/spotless y sont configurés), npm/pnpm/yarn (et quels scripts `lint`/`test`/`build` existent dans `package.json`), et quel système de CI a un fichier de configuration présent (GitHub Actions, GitLab CI, Jenkins, Azure Pipelines, CircleCI, Bitbucket Pipelines). Ce qui n'est pas détecté est signalé explicitement (ex. « aucune CI détectée », « script lint absent ») plutôt que deviné. `commands.example.md` reste le modèle générique, inchangé, pour vos propres notes.

### Ce qui reste manuel, par nature
Les champs métier/sécurité de `engineering-framework/project/project-profile.yml` (`business_criticality`, `data_classification`, `regulated_or_contractual_requirements`, `auth_model`, `sensitive_data`, `trust_boundaries`, `ownership.*`) ne peuvent pas être déduits du code : ce sont des décisions humaines sur le risque et la responsabilité. Ils restent `REPLACE_ME` après installation et doivent être remplis délibérément avant de faire confiance aux skills. De même, les gates que `commands.md` signale comme non configurés (plugin absent, script manquant, CI absente) nécessitent une décision humaine pour les ajouter ou les ignorer délibérément.

### Langue des rapports
Par défaut, chaque skill rédige son rapport/sa sortie dans la langue de la demande (si vous invoquez `/full-audit` en français, le rapport sort en français). Pour fixer une langue systématique, indépendamment de la langue utilisée pour invoquer la skill, renseignez `project.reporting_language` dans `engineering-framework/project/project-profile.yml` (code ISO 639-1, ex. `"fr"`) — toutes les skills de revue et d'implémentation le respectent.

### Mettre à jour une installation existante
Relancez le même script : il récupère la dernière version du dépôt, remplace `.claude/skills/` et tout le contenu de `engineering-framework/` — sauf `engineering-framework/project/project-profile.yml`, jamais écrasé une fois créé — et rafraîchit les blocs balisés dans `CLAUDE.md` et `.gitignore`, sans jamais toucher au reste de ces deux fichiers.

## Principes non négociables
- Le développeur/agent qui implémente une fonctionnalité ne s'auto-approuve pas.
- Les autorisations sont appliquées côté serveur, au niveau objet et fonction.
- Les tests doivent vérifier des résultats observables, pas simplement exécuter le code.
- Aucun secret réel dans le dépôt, les prompts, les rapports ou les logs.
- Un contrôle non exécuté est `NOT RUN`, jamais `PASS`.
- Toute exception à une règle est documentée, limitée dans le temps et approuvée.
- Les exigences de sécurité sont proportionnées au risque et à la sensibilité des données.
- Les versions et la configuration réelles du projet priment sur les exemples génériques.

## Structure du dépôt (et de ce qui est installé)
- `.claude/skills/` : skills Claude Code réutilisables — installé à la racine du projet cible (emplacement imposé).
- `engineering-framework/` : tout le reste, installé en un seul dossier dans le projet cible.
  - `standards/` : référentiels externes et règles de lecture.
  - `policies/` : exigences internes applicables.
  - `backend-spring/`, `frontend-angular/` : contrôles spécifiques aux technologies.
  - `architecture/` : profils et critères selon l'architecture.
  - `checklists/` : listes de contrôle et critères de sortie.
  - `templates/` : rapports et décisions de risque.
  - `quality-gates/` : `commands.example.md` (modèle générique) + `commands.md` (généré automatiquement pour ce projet) et modèle de pipeline.
  - `project/project-profile.yml` : profil du projet (versions, données, risques, ownership).
  - `CLAUDE.md` : les règles d'ingénierie du framework.
  - `audits/` : procédures opératoires (matériel de référence du framework — à ne pas confondre avec `audits/<date-heure>-full-audit.md` à la racine du projet audité, où `full-audit` écrit ses rapports).
- `scripts/` : scripts d'installation (`install.sh`, `install.ps1`).
- `README.md`, `LICENSE` : documentation et licence du framework lui-même — non installés dans le projet cible.

## Skills disponibles (`.claude/skills/`)

| Skill | Usage | Quand l'invoquer |
|---|---|---|
| `spring-boot-baseline` | Implémenter du backend Java/Spring Boot conforme au framework | Avant/pendant l'écriture de code backend |
| `angular-baseline` | Implémenter du frontend Angular/TypeScript conforme au framework | Avant/pendant l'écriture de code frontend |
| `code-review` | Revue indépendante d'une diff ou d'une feature | Avant de merger une PR |
| `security-audit` | Audit de sécurité indépendant (ASVS, matrice d'autorisation) | Avant de merger du code sensible, avant une release |
| `architecture-review` | Challenger un choix d'architecture (monolithe, microservices, hexagonal…) | Avant une décision structurante, pour produire une ADR |
| `full-audit` | Audit complet de l'état actuel du projet (backend et/ou frontend, selon ce qui existe), rapport consolidé unique | Après installation sur un projet, ou périodiquement, pas pour une diff précise |
| `release-readiness` | Verdict GO / GO WITH CONDITIONS / NO-GO sur un commit précis | Avant une mise en production |
| `remediate-findings` | Corriger un finding d'audit identifié, avec test de non-régression | Après un audit, sur un finding explicitement choisi |

Les deux premières **écrivent du code** ; les cinq suivantes **challengent** du code déjà écrit et ne corrigent rien sans demande explicite. Ne jamais utiliser une skill d'audit pour s'auto-approuver : l'agent qui implémente ne doit pas être le seul à relire son propre travail avant une release.

## Comment les utiliser (pour qui découvre le framework)

1. **Prérequis** : le dépôt cible utilise Claude Code, et le framework y a été installé (voir "Installation détaillée" ci-dessus).
2. **Invocation** : dans Claude Code, tapez le nom de la skill en slash command, par exemple `/code-review` ou `/security-audit`. Claude charge alors les instructions de la skill et les suit pour la tâche en cours. Vous pouvez aussi demander en langage naturel ("fais une revue de sécurité de ce module") — Claude choisit la skill correspondante si le contexte le permet, mais la commande explicite est plus fiable.
3. **Donner le périmètre** : précisez toujours sur quoi la skill doit travailler (un fichier, un module, une diff, "le backend en entier"). Une skill d'audit sans périmètre clair produira une revue trop large ou incomplète.
4. **Lire le rapport, pas juste le verdict** : chaque skill d'audit distingue les constats confirmés des hypothèses, et marque explicitement `NOT RUN` ce qui n'a pas pu être vérifié (pas d'environnement de test, pas d'accès). Un `NOT RUN` n'est jamais un `PASS` — il faut lever ces points avant une décision finale.
5. **Ne jamais sauter la revue humaine** : ces skills challengent le travail d'un agent, elles ne remplacent pas une approbation humaine sur les décisions de sécurité, de risque ou de mise en production (cf. Principes non négociables).
6. **Exemple de parcours** pour une nouvelle feature :
   `spring-boot-baseline`/`angular-baseline` (implémenter) → `code-review` (revue indépendante) → `security-audit` si le changement touche l'authentification/autorisation/données sensibles → corriger les findings choisis avec `remediate-findings` → `release-readiness` avant la mise en production.
7. **Juste après l'installation sur un projet**, ou pour faire un état des lieux périodique (pas lié à une PR précise) : invoquez `full-audit`. Elle détecte seule ce qui existe (backend et/ou frontend), applique les checklists correspondantes, et produit un seul rapport consolidé dans `audits/<date-heure>-full-audit.md` du projet audité (l'heure dans le nom évite qu'une seconde exécution le même jour écrase le rapport précédent).
8. **Compléter avant de faire confiance** : l'installation détecte seule les versions techniques, mais les champs métier/sécurité de `engineering-framework/project/project-profile.yml` restent `REPLACE_ME` — les remplir est la première chose à faire, pas une option, car les skills s'appuient dessus pour calibrer leurs exigences.

## Cycle recommandé
Planifier → concevoir → implémenter → vérifier automatiquement → revue indépendante → corriger → re-vérifier → accepter les risques résiduels → livrer → surveiller.

## Limites
Ce framework ne remplace pas un pentest spécialisé, une revue juridique/réglementaire, une analyse de menace propre au métier, ni une validation humaine des exigences. Les outils automatisés ne détectent pas toutes les vulnérabilités.
