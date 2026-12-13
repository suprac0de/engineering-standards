---
paths:
  - "**/*Security*.java"
  - "**/security/**"
  - "**/auth/**"
  - "**/*.guard.ts"
  - "**/*.interceptor.ts"
---

# Code sensible pour la sécurité

Rule du framework `engineering-standards`, chargée pour l'authentification, l'autorisation et la configuration de
sécurité.

- Appliquer la skill `secure-coding-guardian` pendant l'écriture, puis l'angle `security` de
  `engineering-challenge` avant de clore.
- Aucun affaiblissement d'un contrôle de sécurité (règle d'accès élargie, CSRF ou CORS assouplis, validation
  retirée) sans approbation explicite de l'utilisateur et exception enregistrée (`DSO-EXC-001`).
- Refus par défaut ; autorisation appliquée côté serveur, au niveau de la fonction et de l'objet (`SEC-AUTHZ-001`,
  `SEC-AUTHZ-002`).
- Pas d'auto-approbation : recommander `security-audit` en fin de tâche (`DSO-REVIEW-001`).
