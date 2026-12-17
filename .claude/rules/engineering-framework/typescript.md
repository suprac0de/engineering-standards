---
paths:
  - "**/*.ts"
  - "**/tsconfig*.json"
---

# Code TypeScript

Rule du framework `engineering-standards`, chargée pour les sources TypeScript et leur configuration.

- Garder le mode strict ; pas de `any` aux frontières (réponses HTTP, stockage local, paramètres de route) : typer
  et valider (`CQ-TYPE-001`).
- Traiter comme non fiable tout ce qui vient du serveur, de l'URL ou du stockage du navigateur.
- Aucun jeton, secret ni donnée sensible dans le code livré au navigateur, les URL ou la console (`NG-SEC-003`).
- Pas de `@ts-ignore` ni de désactivation du lint sans justification écrite à côté.
- Garder la version de TypeScript déclarée par `package.json` ; aucune nouvelle dépendance sans justification
  (`MNT-DEPS-001`).
- Pour du code Angular, utiliser la skill `angular-baseline`.
