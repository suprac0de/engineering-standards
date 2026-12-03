# Engineering Quality & Security Framework
**Stack de référence : Java / Spring Boot / Spring Security / Angular / TypeScript**  
**Agent cible : Claude Code**  
**Architecture : adaptable (monolithe modulaire, microservices, hybride)**

## Objectif
Ce dépôt fournit un cadre indépendant pour cadrer le développement assisté par IA, auditer les changements, automatiser les contrôles et décider si une livraison est acceptable. Il ne constitue ni une certification ni une garantie d'absence de vulnérabilité.

## Démarrage rapide
1. Copier ce dossier à la racine du dépôt (ou reprendre ses fichiers).
2. Adapter `project/project-profile.yml` aux versions, composants, données et risques réels.
3. Fusionner `CLAUDE.md` avec les instructions déjà présentes. Ne pas écraser les décisions projet.
4. Copier `.claude/` dans le dépôt pour activer les procédures `/security-audit`, `/code-review`, `/architecture-review` et `/release-readiness`.
5. Adapter les commandes de `quality-gates/commands.example.md` à Maven ou Gradle, npm/pnpm/yarn et à la CI existante.
6. Exécuter d'abord les contrôles sur une branche et examiner les faux positifs avant de les rendre bloquants.
7. Définir un responsable humain pour accepter les risques et autoriser la production.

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

## Cycle recommandé
Planifier → concevoir → implémenter → vérifier automatiquement → revue indépendante → corriger → re-vérifier → accepter les risques résiduels → livrer → surveiller.

## Limites
Ce framework ne remplace pas un pentest spécialisé, une revue juridique/réglementaire, une analyse de menace propre au métier, ni une validation humaine des exigences. Les outils automatisés ne détectent pas toutes les vulnérabilités.
