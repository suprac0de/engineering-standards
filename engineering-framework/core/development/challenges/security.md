# Angle — Sécurité

Questionne ce que le changement ajoute ou modifie du point de vue d'un attaquant. Règles communes et format des
observations : [README.md](README.md). Ce n'est pas un audit de sécurité : pour un changement sensible (signaux
d'authentification, de données d'autres tenants, de paiement, de fichiers, d'intégration externe), recommander
`security-audit` en fin de tâche.

## Questions
1. **Nouvelles surfaces d'attaque** — endpoints, paramètres, en-têtes, fichiers reçus, messages, webhooks, pages ou
   routes ajoutés ; ce qui est exposé et à qui (exposition du profil).
2. **Permissions** — chaque opération vérifie-t-elle la fonction, la propriété de l'objet, le tenant et les
   propriétés modifiables, côté serveur, avec un refus par défaut ? Un guard ou un masquage d'interface tient-il lieu
   de contrôle ?
3. **Validations** — toute entrée non fiable est-elle validée côté serveur (type, format, bornes, liste autorisée)
   avant usage ? Requêtes, commandes et rendus sont-ils paramétrés ou encodés ?
4. **Données sensibles** — lesquelles sont touchées, où vont-elles (réponses, URL, journaux, caches, stockage
   navigateur, exports) et qui peut les lire ?
5. **Secrets** — un secret, un jeton ou une donnée réelle apparaît-il dans le code, les tests, la configuration
   versionnée ou les journaux ?
6. **Dépendances** — une dépendance est-elle ajoutée ou mise à jour ? Est-elle nécessaire, maintenue, sans
   vulnérabilité connue, d'une source fiable ?
7. **Erreurs et journaux** — les erreurs révèlent-elles des détails internes ? Les événements de sécurité
   (connexion, refus, changement de droits) sont-ils journalisés, sans donnée sensible ?
8. **Systèmes externes** — appels sortants vers des destinations contrôlées, avec délais ; réponses et callbacks
   entrants authentifiés et traités comme non fiables.

## Preuves à examiner
- Le diff et la conception ; la modélisation des menaces si elle existe (`feature-architect`).
- `project/project-profile.yml` : exposition, classification des données, modèle d'authentification.
- La configuration de sécurité (chaîne de filtres, CORS, CSRF, CSP), les tests de refus d'accès.
- Les fichiers de dépendances et leur lockfile ; les résultats d'analyse disponibles (`engstd gate`), sinon `NOT_RUN`.

## Contrôles liés
| Question | Contrôles |
|---|---|
| 1 | `SEC-THREAT-001`, `SEC-RATE-001` |
| 2 | `SEC-AUTHZ-001`, `SEC-AUTHZ-002`, `SEC-AUTHZ-003`, `SEC-AUTHZ-004`, `NG-SEC-002`, `SPRING-SEC-002` |
| 3 | `SEC-INPUT-001`, `SEC-INJ-001`, `SEC-INJ-002`, `SEC-XSS-001`, `SEC-FILE-001`, `SEC-DESER-001` |
| 4 | `SEC-DATA-001`, `SEC-DATA-002` |
| 5 | `SEC-SECRET-001`, `SEC-SECRET-002` |
| 6 | `MNT-DEPS-001`, `DSO-SCA-001` |
| 7 | `SEC-ERR-001`, `SEC-LOG-001`, `SEC-AUDIT-001` |
| 8 | `SEC-SSRF-001`, `SEC-WEBHOOK-001`, `REL-TIMEOUT-001` |

## Sévérité indicative
- `critical` : contournement d'authentification ; opération exposant ou modifiant les données d'autres utilisateurs
  sans contrôle ; injection exploitable ; secret réel versionné.
- `high` : contrôle de propriété ou de tenant absent sur une ressource protégée ; donnée sensible dans une URL ou un
  journal ; protection CSRF désactivée avec une authentification par cookie ; dépendance ajoutée avec une
  vulnérabilité connue grave.
- `medium` : validation incomplète à impact limité ; message d'erreur trop détaillé ; événement de sécurité non
  journalisé.
- `low` : durcissement manquant sans exposition réelle dans le contexte du profil.

## Ne pas signaler
- Une attaque sans chemin réaliste compte tenu de l'exposition du profil (traitement interne sans entrée externe,
  par exemple) : au plus une hypothèse de confiance `low`.
- Une vulnérabilité sans emplacement ni mécanisme décrit.
- Un durcissement déjà assuré ailleurs et documenté (passerelle, hébergement), une fois la documentation vérifiée.
