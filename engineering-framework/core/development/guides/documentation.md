# Guide — Documentation

Méthode de la skill `documentation-engineer`. Objectif : une documentation utile, exacte et à jour, qui dit ce que le
code ne dit pas — sans redondance.

## Quoi documenter selon le changement
| Changement | Documentation | Contrôles |
|---|---|---|
| Contrat d'API ou d'événement | spécification (OpenAPI ou équivalent), exemples, erreurs, règles d'accès | `DOC-API-001` |
| Configuration, déploiement, migration | propriétés (sens, valeur par défaut, secret requis sans sa valeur), ordre de déploiement, retour arrière | `DOC-OPS-001` |
| Décision structurante | ADR (`core/templates/adr.md`) | `ARC-ADR-001` |
| Invariant métier non évident, hypothèse de sécurité | commentaire au plus près du code ou document du domaine | `DOC-SEC-001` |
| Construction, lancement, tests | README du projet | `DOC-README-001` |
| Exploitation d'un parcours critique | procédure d'exploitation | `OBS-RUNBOOK-001` |

## Démarche
1. **Trouver la documentation existante** — README, dossier de documentation, spécifications d'API, ADR, wiki référencé
   par le dépôt ; suivre sa structure et son ton.
2. **Mettre à jour plutôt qu'ajouter** — corriger la section existante ; renvoyer vers une source unique au lieu de
   recopier.
3. **Écrire pour le lecteur visé** — utilisateur de l'API, exploitant, développeur suivant ; une page répond à une
   question.
4. **Vérifier l'exactitude** — chaque commande, chemin, propriété et exemple correspond au code livré ; les exemples
   sont exécutables ou clairement marqués comme illustratifs.
5. **Supprimer l'obsolète** — une documentation fausse est pire que son absence ; signaler ce qui ne peut pas être
   corrigé dans la tâche.

## Règles
- Pas de commentaire qui paraphrase le code ; commenter le pourquoi, pas le comment.
- Aucun secret, jeton, URL interne sensible ni donnée réelle dans la documentation ou les exemples.
- Ne pas documenter une fonctionnalité non livrée comme disponible.
- La langue de la documentation est celle du projet, pas celle du compte rendu.

## Contrôles liés
`DOC-API-001`, `DOC-OPS-001`, `DOC-SEC-001`, `DOC-README-001`, `ARC-ADR-001`, `OBS-RUNBOOK-001`.
