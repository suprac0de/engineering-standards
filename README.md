# Engineering Quality & Security Framework
**Stack de référence : Java / Spring Boot / Spring Security / Angular / TypeScript**  
**Agent cible : Claude Code**  
**Architecture : adaptable (monolithe modulaire, microservices, hybride)**

## Objectif
Ce dépôt fournit un cadre indépendant pour cadrer le développement assisté par IA, auditer les changements, automatiser les contrôles et décider si une livraison est acceptable. Il ne constitue ni une certification ni une garantie d'absence de vulnérabilité.

## Démarrage rapide
1. Installer le framework (voir ci-dessous : sur un projet précis, ou globalement pour tous vos projets).
2. Adapter `project/project-profile.yml` aux versions, composants, données et risques réels.
3. Fusionner `CLAUDE.md` avec les instructions déjà présentes. Ne pas écraser les décisions projet.
4. Adapter les commandes de `quality-gates/commands.example.md` à Maven ou Gradle, npm/pnpm/yarn et à la CI existante.
5. Exécuter d'abord les contrôles sur une branche et examiner les faux positifs avant de les rendre bloquants.
6. Définir un responsable humain pour accepter les risques et autoriser la production.

## Installation détaillée

Deux niveaux d'installation existent dans Claude Code : **projet** (`.claude/skills/` à la racine d'un dépôt, utilisable seulement dans ce dépôt) et **global** (`~/.claude/skills/`, utilisable dans tous les projets ouverts sur cette machine, pour ce compte utilisateur). Un script prêt à l'emploi existe pour chaque cas, dans `scripts/`.

### Option A — sur un projet spécifique (recommandé par défaut)

Installe les skills **et** les documents de référence (policies, checklists, standards, templates, architecture, baselines backend/frontend) directement dans le dépôt du projet. `project/project-profile.yml` et `CLAUDE.md` ne sont créés que s'ils n'existent pas déjà — vos décisions existantes ne sont jamais écrasées.

**Bash / Git Bash / Linux / macOS :**
```bash
curl -fsSL https://raw.githubusercontent.com/suprac0de/engineering-standards/main/scripts/install.sh -o install.sh
bash install.sh project /chemin/vers/votre/projet
rm install.sh
```

**PowerShell (Windows) :**
```powershell
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/suprac0de/engineering-standards/main/scripts/install.ps1" -OutFile install.ps1
.\install.ps1 -Mode project -TargetPath "C:\chemin\vers\votre\projet"
Remove-Item install.ps1
```

Après installation : remplir `project/project-profile.yml`, fusionner `CLAUDE.md` si un fichier existait déjà, puis committer les fichiers ajoutés dans le dépôt du projet.

### Option B — globalement, pour tous vos projets

Installe uniquement les skills (`.claude/skills/*`) dans votre dossier utilisateur Claude Code (`~/.claude/skills` ou `%USERPROFILE%\.claude\skills`), donc disponibles immédiatement dans n'importe quel projet que vous ouvrez — sans avoir à relancer l'installation à chaque fois.

**Bash / Git Bash / Linux / macOS :**
```bash
curl -fsSL https://raw.githubusercontent.com/suprac0de/engineering-standards/main/scripts/install.sh -o install.sh
bash install.sh global
rm install.sh
```

**PowerShell (Windows) :**
```powershell
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/suprac0de/engineering-standards/main/scripts/install.ps1" -OutFile install.ps1
.\install.ps1 -Mode global
Remove-Item install.ps1
```

**Limite importante de l'installation globale** : les skills elles-mêmes lisent des fichiers de référence au chemin relatif du projet ouvert (`project/project-profile.yml`, `policies/security-policy.md`, etc.). Installer les skills globalement les rend *invocables* partout, mais chaque projet doit quand même posséder ses propres `policies/`, `checklists/`, `standards/`, `project/project-profile.yml` pour que les skills aient quelque chose à lire — sans cela, les recommandations restent génériques. Pour un projet donné, lancez donc aussi l'option A (au moins pour `project/project-profile.yml`), ou copiez ces dossiers manuellement.

### Mettre à jour une installation existante
Relancez le même script (option A ou B) : il récupère la dernière version du dépôt et remplace les skills et documents de référence, sans jamais toucher à `project/project-profile.yml` ni à `CLAUDE.md` s'ils existent déjà.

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
| `release-readiness` | Verdict GO / GO WITH CONDITIONS / NO-GO sur un commit précis | Avant une mise en production |
| `remediate-findings` | Corriger un finding d'audit identifié, avec test de non-régression | Après un audit, sur un finding explicitement choisi |

Les deux premières **écrivent du code** ; les cinq suivantes **challengent** du code déjà écrit et ne corrigent rien sans demande explicite. Ne jamais utiliser une skill d'audit pour s'auto-approuver : l'agent qui implémente ne doit pas être le seul à relire son propre travail avant une release.

## Comment les utiliser (pour qui découvre le framework)

1. **Prérequis** : le dépôt cible utilise Claude Code, et `.claude/skills/` de ce framework a été copié à sa racine (étape 4 du démarrage rapide) ou le framework entier y a été fusionné.
2. **Invocation** : dans Claude Code, tapez le nom de la skill en slash command, par exemple `/code-review` ou `/security-audit`. Claude charge alors les instructions de la skill et les suit pour la tâche en cours. Vous pouvez aussi demander en langage naturel ("fais une revue de sécurité de ce module") — Claude choisit la skill correspondante si le contexte le permet, mais la commande explicite est plus fiable.
3. **Donner le périmètre** : précisez toujours sur quoi la skill doit travailler (un fichier, un module, une diff, "le backend en entier"). Une skill d'audit sans périmètre clair produira une revue trop large ou incomplète.
4. **Lire le rapport, pas juste le verdict** : chaque skill d'audit distingue les constats confirmés des hypothèses, et marque explicitement `NOT RUN` ce qui n'a pas pu être vérifié (pas d'environnement de test, pas d'accès). Un `NOT RUN` n'est jamais un `PASS` — il faut lever ces points avant une décision finale.
5. **Ne jamais sauter la revue humaine** : ces skills challengent le travail d'un agent, elles ne remplacent pas une approbation humaine sur les décisions de sécurité, de risque ou de mise en production (cf. Principes non négociables).
6. **Exemple de parcours** pour une nouvelle feature :
   `spring-boot-baseline`/`angular-baseline` (implémenter) → `code-review` (revue indépendante) → `security-audit` si le changement touche l'authentification/autorisation/données sensibles → corriger les findings choisis avec `remediate-findings` → `release-readiness` avant la mise en production.
7. **Adapter avant de faire confiance** : ces skills s'appuient sur `project/project-profile.yml` et les baselines backend/frontend — si ces fichiers ne sont pas à jour avec les vraies versions et le vrai contexte du projet, les recommandations seront génériques. Les remplir est la première chose à faire, pas une option.

## Cycle recommandé
Planifier → concevoir → implémenter → vérifier automatiquement → revue indépendante → corriger → re-vérifier → accepter les risques résiduels → livrer → surveiller.

## Limites
Ce framework ne remplace pas un pentest spécialisé, une revue juridique/réglementaire, une analyse de menace propre au métier, ni une validation humaine des exigences. Les outils automatisés ne détectent pas toutes les vulnérabilités.
