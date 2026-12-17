# Guide — Codage sécurisé

Méthode de la skill `secure-coding-guardian`. Objectif : appliquer les pratiques de sécurité **pendant** l'écriture du
code, là où elles coûtent le moins. Ce n'est pas un audit : l'audit de sécurité indépendant reste nécessaire pour les
changements sensibles (skill `security-audit`). Politique de référence : `core/policies/security-policy.md` ;
précisions technologiques : guides de sécurité des packs.

## Avant d'écrire
1. **Frontières de confiance** — d'où viennent les données (client, en-tête, fichier, message, service externe,
   base partagée) : tout ce qui franchit une frontière est non fiable.
2. **Actifs et accès** — données sensibles touchées (`SEC-DATA-002`), qui doit y accéder, ce qui doit être refusé.
3. **Changement sensible** (authentification, session, autorisation, paiement, données personnelles, fichiers,
   intégration externe) — modélisation des menaces avec `feature-architect` (`SEC-THREAT-001`).

## En écrivant
| Sujet | Pratique | Contrôles |
|---|---|---|
| Entrées | validation positive côté serveur (type, format, bornes, liste autorisée), dans une couche de confiance | `SEC-INPUT-001`, `CQ-TYPE-001` |
| Autorisation | refus par défaut ; vérifier fonction, objet (propriété), tenant et propriétés à chaque opération, côté serveur | `SEC-AUTHZ-001` à `SEC-AUTHZ-004`, `NG-SEC-002` |
| Injection | requêtes paramétrées ; jamais de commande système, d'expression ou de code évalué à partir d'une entrée | `SEC-INJ-001`, `SEC-INJ-002` |
| Sortie | encodage selon le contexte ; pas d'insertion HTML brute ni de contournement du sanitizer non revu | `SEC-XSS-001`, `NG-SEC-001` |
| Authentification et session | mécanisme du framework, jamais réimplémenté ; mots de passe hachés par un algorithme adaptatif ; jetons validés complètement | `SEC-AUTHN-001`, `SEC-AUTHN-002`, `SEC-SESS-001`, `SEC-TOKEN-001` |
| Secrets | jamais dans le code, les tests, les journaux ou les rapports ; fournis par le gestionnaire du projet | `SEC-SECRET-001`, `SEC-SECRET-002`, `NG-SEC-003` |
| Cryptographie | algorithmes approuvés de bibliothèques reconnues, aléa cryptographique ; aucune primitive maison | `SEC-CRYPTO-001` |
| Désérialisation et XML | formats et types autorisés, entités externes désactivées | `SEC-DESER-001` |
| Fichiers | type vérifié par le contenu, taille maximale, nom généré, stockage hors racine web, autorisation au téléchargement | `SEC-FILE-001` |
| Appels sortants | destinations autorisées, pas d'URL fournie par l'utilisateur sans contrôle, délais | `SEC-SSRF-001`, `REL-TIMEOUT-001` |
| Callbacks entrants | signature ou authentification, anti-rejeu | `SEC-WEBHOOK-001` |
| Erreurs et journaux | aucun détail interne au client ; aucune donnée sensible dans les journaux ; événements de sécurité journalisés | `SEC-ERR-001`, `SEC-LOG-001`, `SEC-AUDIT-001` |
| Navigateur | cookies sécurisés, protection CSRF conservée, CORS restrictif, en-têtes de sécurité | `SEC-COOKIE-001`, `SEC-CSRF-001`, `SEC-CORS-001`, `SEC-HDR-001` |
| Flux à forte valeur | invariants métier vérifiés côté serveur, idempotence, piste d'audit | `SEC-BIZ-001`, `REL-IDEMP-001` |

## Après avoir écrit
- Tests de refus pour chaque accès protégé : anonyme, mauvais rôle, mauvais propriétaire, autre tenant
  (`TST-AUTHZ-001`), et cas d'entrée invalide (`TST-NEG-001`).
- Relire le diff pour les secrets, les journaux et les messages d'erreur.
- Analyses disponibles (`engstd gate` : analyse statique, dépendances, secrets) ; ce qui n'est pas exécuté est
  `NOT_RUN`.

## Règles
- Ne jamais affaiblir un contrôle existant (désactiver CSRF, élargir CORS, relâcher une autorisation, passer une
  vérification de certificat) sans approbation explicite et exception enregistrée (`project/exceptions.yml`).
- Ne jamais présenter le code comme « sûr » : décrire les mesures prises et ce qui reste à vérifier.
- Recommander `security-audit` pour tout signal de sécurité (authentification, multi-tenant, fichiers, paiement,
  intégration externe, infrastructure).
