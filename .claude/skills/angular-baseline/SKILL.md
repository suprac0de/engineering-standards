---
name: angular-baseline
description: Implémenter du code frontend Angular/TypeScript selon le socle d'architecture, de sécurité et de tests du framework (implement frontend, Angular code). À utiliser pour écrire ou modifier du code frontend, pas pour le relire après coup (utiliser code-review ou security-audit).
---

# Socle d'implémentation Angular

Vous implémentez, vous n'auditez pas. Utilisez `code-review` ou `security-audit` pour challenger le résultat : ce skill
ne remplace pas une revue indépendante (`DSO-REVIEW-001`).

1. Avant d'écrire du code, lire `engineering-framework/project/project-profile.yml`,
   `engineering-framework/technology-packs/typescript/angular/README.md`, puis les guides du pack utiles à la tâche
   (table ci-dessous), en commençant par leur section « Versions ». Respecter la version réelle d'Angular et de
   TypeScript (la seconde est imposée par la première) et les motifs établis (standalone ou NgModules, signals ou
   RxJS, avec ou sans zone.js) : ne pas introduire un second motif à côté d'un motif établi sans raison
   (`MNT-CONSIST-001`). Une version inconnue est signalée comme hypothèse. Pour une tâche non triviale,
   `development-workflow` classe la tâche et choisit le workflow.
2. Organiser par fonctionnalité métier quand le projet le fait déjà. Les composants portent la présentation et
   l'interaction ; les services ou façades coordonnent le comportement applicatif. Garder des DTO et contrats d'API
   explicites ; ne jamais dupliquer dans le navigateur une décision qui appartient au backend (éligibilité, limite,
   approbation : le serveur décide, l'interface reflète).
3. Appliquer SOLID à bon escient (`ARC-DESIGN-001`) : une seule raison de changer par composant ou service (un
   composant qui récupère des données, les transforme et gère un état local complexe fait trois choses — le
   découper) ; s'appuyer sur l'injection de dépendances d'Angular plutôt que construire les collaborateurs ; garder
   des API de service étroites ; préférer la composition (injecter un service plus petit) à l'héritage entre
   composants. Ne pas créer d'abstraction injectable dont une seule implémentation n'a pas besoin.
4. Autorisation : les guards de route et l'affichage conditionnel ne sont qu'une aide à l'expérience utilisateur,
   jamais le contrôle (`NG-SEC-002`). Toute récupération de données ou action sensible doit rester sûre si le guard
   était contourné, car le backend est le vrai contrôle. Ne pas charger une donnée sensible « pour la masquer » ensuite.
5. Sécurité : éviter `innerHTML`, la manipulation directe du DOM et `bypassSecurityTrust*` ; si un cas l'exige
   vraiment, le dire explicitement et demander avant de l'utiliser (`NG-SEC-001`, `SEC-XSS-001`). Traiter comme non
   fiables les données d'API, les paramètres d'URL et de route, le stockage local et de session ; valider à la
   frontière plutôt que se fier au seul type TypeScript (`CQ-TYPE-001`).
6. Jetons et session : aucun secret durable dans le bundle ; suivre la bibliothèque d'authentification et la
   stratégie de stockage existantes plutôt qu'en inventer une ; jamais de jeton dans une URL ; jamais de jeton, de
   donnée personnelle ni de charge utile complète dans la console (`NG-SEC-003`). Intégration XSRF conforme au
   backend (`NG-SEC-004`).
7. Montants : si le projet représente les montants par des chaînes décimales (vérifier les pipes et utilitaires
   existants), ne jamais les convertir en `number` pour calculer — la virgule flottante perd silencieusement de la
   précision. Réutiliser l'utilitaire décimal existant, ne pas en ajouter un second (`NG-MONEY-001`).
8. TypeScript : garder `strict` et les options de compilation existantes. Préférer `unknown` à `any` aux frontières
   non fiables, puis valider ; ne pas ajouter `any` ou `as any` pour faire disparaître une erreur de type
   (`NG-TS-001`).
9. Chaque écran qui charge des données traite explicitement les états chargement, vide, erreur et succès
   (`NG-STATE-001`).
10. i18n : faire passer tout texte visible par le mécanisme i18n existant ; ne pas coder en dur un texte qui doit être
    traduisible (`NG-I18N-001`). Accessibilité des parcours critiques (`NG-A11Y-001`).
11. Tests : tests unitaires et de composant pour la nouvelle logique et le comportement (pas les détails
    d'implémentation), y compris les états d'erreur et vides (`TST-NEG-001`). Si le projet impose un seuil de
    couverture, ne pas faire d'exception pour le nouveau code.
12. Exécuter les vraies commandes de vérification du projet avant de déclarer le travail terminé : lint, vérification
    de types (`tsc --noEmit`), tests, formatage, build — puis
    `python3 engineering-framework/tools/engstd.py gate --only 'angular.*'` si Python est disponible. Rapporter les
    commandes exactes et leurs résultats ; ce qui n'a pas été exécuté est `NOT_RUN`. Ne jamais supprimer ni affaiblir
    un test pour obtenir un build vert.
13. Si un changement affaiblit la sécurité existante (assouplir la CSP, ajouter un `bypassSecurityTrust*`, changer le
    stockage d'un jeton), s'arrêter et demander une approbation explicite — ne pas la déduire du ticket.

## Charger à la demande
| Guide (`engineering-framework/technology-packs/typescript/angular/development/`) | Quand |
|---|---|
| `README.md` | toujours : carte des guides et règles communes |
| `typescript.md` | types, options du compilateur, données reçues, états, nombres et montants |
| `angular.md` | composants, injection, signals, gabarits, HTTP, formulaires, détection des changements |
| `angular-security.md` | rendu de contenu, URL, CSP, XSRF, jetons, dépendances, rendu serveur |
| `angular-testing.md` | écrire ou modifier des tests |

## Compte rendu
Modèle complet : `engineering-framework/core/templates/delivery-report.md`.
Ce qui a changé, les fonctionnalités et couches touchées, comment le backend reste l'autorité pour tout ce que
l'interface vérifie aussi, les commandes de vérification exécutées avec leurs résultats, les vérifications `NOT_RUN`
et les limites. Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en
français.
