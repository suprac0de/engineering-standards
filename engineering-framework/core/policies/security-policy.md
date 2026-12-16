# Politique de sécurité

Cette politique résume les exigences de sécurité du framework et renvoie aux contrôles qui les définissent. Chaque
exigence est définie une seule fois, dans le catalogue (`core/controls/` et les packs technologiques), avec son
applicabilité, sa vérification et ses références ; en cas d'écart, le catalogue fait foi. Un contrôle conditionnel ne
s'applique que si la fonctionnalité concernée est présente (upload, cookies, jetons…) : la sélection pour un projet
et ses raisons sont données par `python3 engineering-framework/tools/engstd.py controls --explain`.

## Exigences de sécurité

| # | Exigence | Contrôles |
|---|---|---|
| 1 | Autorisation côté serveur pour chaque opération protégée, y compris la propriété des objets et les frontières entre tenants. | `SEC-AUTHZ-001`, `SEC-AUTHZ-002`, `SEC-AUTHZ-003` |
| 2 | Refus par défaut, moindre privilège, endpoints publics déclarés explicitement. | `SEC-AUTHZ-001` |
| 3 | Validation des entrées aux frontières de confiance, par listes d'autorisation et contraintes du domaine. | `SEC-INPUT-001` |
| 4 | Accès aux données paramétré ; aucune requête SQL ou HQL construite par concaténation. | `SEC-INJ-001` |
| 5 | Mots de passe hachés par un encodeur dédié ; jamais de chiffrement réversible des mots de passe. | `SEC-AUTHN-001` |
| 6 | Secrets externalisés dans un coffre approuvé ou injectés de façon protégée à l'exécution. | `SEC-SECRET-001`, `SEC-SECRET-002` |
| 7 | TLS en transit ; chiffrement au repos lorsque la classification des données et le modèle de menace l'exigent. | `SEC-TLS-001`, `SEC-DATA-002` |
| 8 | Cookies, sessions et jetons maîtrisés : expiration explicite, stratégie de rotation ou de révocation, conception CSRF. | `SEC-COOKIE-001`, `SEC-SESS-001`, `SEC-TOKEN-001`, `SEC-CSRF-001` |
| 9 | En-têtes de sécurité ; politiques CORS et CSP restrictives et testées. | `SEC-HDR-001`, `SEC-CORS-001` |
| 10 | Upload : autorisation, limites de taille et de type, inspection du contenu si pertinent, stockage non exécutable, en-têtes de téléchargement sûrs. | `SEC-FILE-001` |
| 11 | Aucune donnée sensible, aucun jeton, mot de passe ni enregistrement personnel complet dans les journaux. | `SEC-LOG-001` |
| 12 | Analyse des dépendances, des conteneurs et de la configuration avant la mise en production. | `DSO-SCA-001`, `DSO-CONTAINER-001`, `DSO-IAC-001` |
| 13 | Événements d'audit pour les actions sensibles, avec accès protégé et politique de rétention. | `SEC-AUDIT-001`, `OBS-PROTECT-001` |
| 14 | Réponses d'erreur sans trace de pile, secret, SQL, chemin de fichier ni topologie interne. | `SEC-ERR-001` |
| 15 | Limitation de débit et protection contre les abus pour l'authentification, les endpoints coûteux et les flux sensibles. | `SEC-RATE-001`, `SEC-AUTHN-002` |

Le catalogue couvre aussi : exigences et modélisation des menaces (`SEC-REQ-001`, `SEC-THREAT-001`), autorisation au
niveau des propriétés et règles d'autorisation documentées (`SEC-AUTHZ-004`, `SEC-AUTHZ-005`), interfaces
d'administration (`SEC-AUTHZ-006`), données sensibles hors des URL (`SEC-DATA-001`), injection de commandes
(`SEC-INJ-002`), XSS (`SEC-XSS-001`), désérialisation (`SEC-DESER-001`), SSRF (`SEC-SSRF-001`), callbacks entrants
(`SEC-WEBHOOK-001`), cryptographie (`SEC-CRYPTO-001`), configuration de production (`SEC-CONF-001`) et intégrité des
flux métier (`SEC-BIZ-001`).

Les packs raffinent ces contrôles pour leur technologie : `SPRING-SEC-001` à `SPRING-SEC-008` (Spring Security) et
`NG-SEC-001` à `NG-SEC-005` (Angular). Un raffinement précise la mise en œuvre ; il ne remplace pas le contrôle du
Core.

## Matrice de tests d'autorisation

Contrôle `TST-AUTHZ-001` (raffiné par `SPRING-TEST-001`). Pour chaque ressource et chaque opération, tester :

- un appelant anonyme ;
- un appelant authentifié sans le rôle ou l'autorisation requis ;
- le bon rôle, mais un autre propriétaire de la ressource ;
- le bon rôle, mais un autre tenant ;
- une ressource inexistante ;
- un identifiant falsifié (chemin, paramètre de requête, corps) ;
- un utilisateur privilégié et le flux d'administration explicitement autorisé ;
- des identifiants révoqués ou expirés.

## Exceptions de risque

Contrôle `DSO-EXC-001`. Toute exception identifie l'exigence (identifiant de contrôle, de check ou de finding), le
motif, le périmètre concerné, le contrôle compensatoire, le responsable du risque, l'approbateur, la date d'expiration
et le ticket de remédiation. Aucune exception permanente ni non documentée.

Les exceptions sont enregistrées dans `project/exceptions.yml` (modèle : `core/templates/exceptions.example.yml`,
schéma : `core/schemas/exceptions.schema.json`) et vérifiées par le moteur. Une exception valide rend un blocage
conditionnel sans jamais changer le statut d'un contrôle ni d'un finding : un `FAIL` reste `FAIL`. Expirée, elle ne
couvre plus rien. Durée maximale et sévérités admises : politique de gate du projet (`core/quality-gates/policies/`).
