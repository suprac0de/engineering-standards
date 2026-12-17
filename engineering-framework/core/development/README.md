# Core Development

Contenu de la couche **développement** du framework : comment concevoir, écrire et livrer un changement. Il complète
les procédures d'audit (`core/audits/`), qui examinent un changement terminé, sans les remplacer.

| Couche | Rôle | Où |
|---|---|---|
| A — développement | comprendre, concevoir, implémenter, tester, documenter, rendre compte | ce dossier, skills de développement |
| B — challenge | questionner une solution pendant le développement | skill `engineering-challenge` |
| C — audit | revue indépendante après coup, verdict calculé | `core/audits/`, skills d'audit |

Une skill de développement ne conclut jamais à la conformité : elle produit un compte rendu et un état
(`READY_FOR_REVIEW`, `INCOMPLETE`, `BLOCKED`), puis recommande les audits. L'auteur d'un changement ne l'approuve pas
(`DSO-REVIEW-001`).

## Contenu

| Élément | Rôle | Chargé |
|---|---|---|
| [routing.yml](routing.yml) | table de routage : type et taille de tâche, signaux → workflow, skills, angles de challenge, agents proposés, audits, contrôles | par `engstd route` ou la skill `development-workflow` |
| [workflows/](workflows/README.md) | une procédure par type de tâche, étapes annotées par taille | au début d'une tâche non triviale |
| [guides/](guides/) | une méthode par activité : besoin, conception, API, données, sécurité, tests, documentation | par la skill de l'activité, à la demande |
| [principles/](principles/) | principes de conception, d'architecture, d'exploitation et d'évolution, avec leurs limites | pendant la conception ou un challenge |
| [challenges/](challenges/README.md) | six angles de challenge : questions, preuves, contrôles liés, sévérité, ce qu'il ne faut pas signaler | par la skill `engineering-challenge`, à l'étape « Challenger » des workflows |
| `core/templates/delivery-report.md` | modèle du compte rendu de fin de tâche | à la fin de la tâche |

Guides :
[requirements.md](guides/requirements.md) ·
[feature-design.md](guides/feature-design.md) ·
[api-design.md](guides/api-design.md) ·
[database.md](guides/database.md) ·
[secure-coding.md](guides/secure-coding.md) ·
[testing.md](guides/testing.md) ·
[documentation.md](guides/documentation.md).

Principes :
[design.md](principles/design.md) ·
[architecture.md](principles/architecture.md) ·
[operability.md](principles/operability.md) ·
[evolution.md](principles/evolution.md).

Les précisions propres à une technologie sont dans les guides de développement des packs
(`technology-packs/<langage>/<framework>/development/`), chacun ouvert par une section « Versions » : chargés par
les skills technologiques (`spring-boot-baseline`, `angular-baseline`) et, pour leur partie, par les skills de
développement du Core.

## Règles de rédaction

1. **Le catalogue fait foi.** Ces fichiers citent des contrôles par identifiant (`SEC-AUTHZ-002`) ; ils n'en
   définissent pas. Une pratique sans contrôle correspondant est marquée « recommandation non référencée ».
2. **Proportionné.** Chaque guide dit quoi faire selon la taille de la tâche ; un principe dit quand **ne pas**
   l'appliquer.
3. **Indépendant de la technologie.** Rien ici ne suppose Java, TypeScript ou un framework précis.
4. **Chargement progressif.** Une skill lit le guide de son activité quand elle en a besoin, pas tout le dossier.
5. **Aucune référence normative non vérifiée** : seules les sources épinglées de `core/standards/` sont citées.
