---
paths:
  - "**/*.component.{ts,html}"
  - "**/*.service.ts"
  - "**/*.guard.ts"
  - "**/*.interceptor.ts"
  - "**/*.routes.ts"
  - "**/angular.json"
---

# Code Angular

Rule du framework `engineering-standards`, chargée pour les composants, services, guards, intercepteurs et routes.

- Écrire ou modifier ce code avec la skill `angular-baseline` : elle charge les guides du pack `typescript/angular`
  utiles à la tâche.
- Suivre les conventions déjà en place dans le projet (composants autonomes ou modules, signaux, style de
  formulaires) ; pas de migration de style non demandée.
- Pas d'insertion HTML brute de contenu non fiable ni de `bypassSecurityTrust*` sans exception revue (`NG-SEC-001`).
- Un guard de route n'est qu'une aide à l'expérience utilisateur : l'autorisation reste côté backend (`NG-SEC-002`).
- Traiter les états chargement, vide, erreur et succès (`NG-STATE-001`) ; textes affichés via le mécanisme i18n du
  projet (`NG-I18N-001`).
