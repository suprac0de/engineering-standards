# Engineering Quality & Security Framework
**Stack de référence : Java / Spring Boot / Spring Security / Angular / TypeScript**  
**Agent cible : Claude Code**  
**Architecture : adaptable (monolithe modulaire, microservices, hybride)**

## Objectif
Ce dépôt fournit un cadre indépendant pour cadrer le développement assisté par IA, auditer les changements, automatiser les contrôles et décider si une livraison est acceptable. Il ne constitue ni une certification ni une garantie d'absence de vulnérabilité.

## Démarrage rapide
1. Installer le framework sur le projet cible (voir ci-dessous) — versions et pointeur `CLAUDE.md` sont pris en charge automatiquement.
2. Compléter dans `project/project-profile.yml` les champs métier/sécurité que le script n'a pas pu deviner (criticité, classification des données, modèle d'auth, propriétaires).
3. Adapter les commandes de `quality-gates/commands.example.md` à Maven ou Gradle, npm/pnpm/yarn et à la CI existante.
4. Exécuter d'abord les contrôles sur une branche et examiner les faux positifs avant de les rendre bloquants.
5. Définir un responsable humain pour accepter les risques et autoriser la production.

## Installation détaillée

Le framework s'installe dans le dépôt du projet cible : `.claude/skills/` à sa racine, aux côtés des documents de référence (policies, checklists, standards, templates, architecture, baselines backend/frontend). Un script prêt à l'emploi fait tout cela en une commande, dans `scripts/`.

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

### Ce qui est automatique
- **`project/project-profile.yml`** : créé uniquement s'il n'existe pas déjà. À sa création, le script détecte et remplit seul, quand les fichiers existent dans le projet cible : `java_version`/`spring_boot_version` et `build_tool` (depuis `pom.xml`/`build.gradle`), `angular_version`/`typescript_version` et `package_manager` (depuis `package.json`, `pnpm-lock.yaml`/`yarn.lock`). Le script affiche ce qu'il a détecté.
- **`CLAUDE.md`** : le contenu du framework est toujours copié dans `ENGINEERING-FRAMEWORK.md` (fichier du framework, rafraîchi à chaque réinstallation). Si le projet n'a pas de `CLAUDE.md`, le script en crée un minimal qui pointe vers `ENGINEERING-FRAMEWORK.md`. S'il en a déjà un, le script y insère (ou met à jour) un seul bloc balisé (`<!-- engineering-framework:start/end -->`) pointant vers `ENGINEERING-FRAMEWORK.md`, sans toucher au reste du fichier.

### Ce qui reste manuel, par nature
Les champs métier/sécurité de `project/project-profile.yml` (`business_criticality`, `data_classification`, `regulated_or_contractual_requirements`, `auth_model`, `sensitive_data`, `trust_boundaries`, `ownership.*`) ne peuvent pas être déduits du code : ce sont des décisions humaines sur le risque et la responsabilité. Ils restent `REPLACE_ME` après installation et doivent être remplis délibérément avant de faire confiance aux skills.

### Mettre à jour une installation existante
Relancez le même script : il récupère la dernière version du dépôt, remplace les skills et documents de référence, rafraîchit `ENGINEERING-FRAMEWORK.md` et le bloc pointeur dans `CLAUDE.md` — sans jamais toucher à `project/project-profile.yml` une fois créé, ni au reste de `CLAUDE.md`.

## Principes non négociables
- Le développeur/agent qui implémente une fonctionnalité ne s'auto-approuve pas.
- Les autorisations sont appliquées côté serveur, au niveau objet et fonction.
- Les tests doivent vérifier des résultats observables, pas simplement exécuter le code.
- Aucun secret réel dans le dépôt, les prompts, les rapports ou les logs.
- Un contrôle non exécuté est `NOT RUN`, jamais `PASS`.
- Toute exception à une règle est documentée, limitée dans le temps et approuvée.
- Les exigences de sécurité sont proportionnées au risque et à la sensibilité des données.
- Les versions et la configuration réelles du projet priment sur les exemples génériques.

## Structure
- `standards/` : référentiels externes et règles de lecture.
- `policies/` : exigences internes applicables.
- `backend-spring/`, `frontend-angular/` : contrôles spécifiques aux technologies.
- `architecture/` : profils et critères selon l'architecture.
- `audits/` : procédures opératoires.
- `checklists/` : listes de contrôle et critères de sortie.
- `templates/` : rapports et décisions de risque.
- `.claude/` : skills Claude Code réutilisables.
- `quality-gates/` : commandes et modèle de pipeline.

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
7. **Juste après l'installation sur un projet**, ou pour faire un état des lieux périodique (pas lié à une PR précise) : invoquez `full-audit`. Elle détecte seule ce qui existe (backend et/ou frontend), applique les checklists correspondantes, et produit un seul rapport consolidé dans `audits/<date>-full-audit.md` du projet audité.
8. **Compléter avant de faire confiance** : l'installation détecte seule les versions techniques, mais les champs métier/sécurité de `project/project-profile.yml` restent `REPLACE_ME` — les remplir est la première chose à faire, pas une option, car les skills s'appuient dessus pour calibrer leurs exigences.

## Cycle recommandé
Planifier → concevoir → implémenter → vérifier automatiquement → revue indépendante → corriger → re-vérifier → accepter les risques résiduels → livrer → surveiller.

## Limites
Ce framework ne remplace pas un pentest spécialisé, une revue juridique/réglementaire, une analyse de menace propre au métier, ni une validation humaine des exigences. Les outils automatisés ne détectent pas toutes les vulnérabilités.
