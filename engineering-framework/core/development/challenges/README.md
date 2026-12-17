# Angles de challenge

Couche B du framework : questionner les décisions **pendant** le développement, avant de considérer une tâche finie.
Un angle ne refait pas le travail de l'implémenteur et ne remplace pas un audit : il cherche les mauvaises décisions,
les risques et les raccourcis techniques, et les rend visibles avec des observations argumentées et hiérarchisées.
Skill : `engineering-challenge`.

| Angle | Questionne | Fichier |
|---|---|---|
| `architecture` | respect de l'architecture, complexité, responsabilités, dépendances, évolutivité, solution plus simple | [architecture.md](architecture.md) |
| `security` | surfaces d'attaque, permissions, validations, données sensibles, secrets, dépendances, erreurs et journaux, systèmes externes | [security.md](security.md) |
| `design` | complexité, abstractions, duplication, couplage, lisibilité, maintenabilité | [design.md](design.md) |
| `performance` | requêtes coûteuses, accès répétés, traitements inutiles, concurrence, mémoire, latence, rendu frontend | [performance.md](performance.md) |
| `tests` | comportements non testés, cas négatifs et limites, tests manquants, assertions, tests redondants | [tests.md](tests.md) |
| `technical-debt` | raccourcis, duplications, dépendances vieillissantes, TODO et FIXME, composants trop complexes, incohérences | [technical-debt.md](technical-debt.md) |

## Quand
- Les angles d'une tâche viennent du routage (`engstd route`, rubrique « Angles de challenge ») : ceux du type de
  tâche à sa taille, plus ceux des signaux. Aucun angle pour une tâche `trivial`. L'utilisateur peut en demander
  d'autres ; l'implémenteur peut en ajouter s'il doute d'une décision.
- Sur une **conception** (avant d'implémenter, surtout pour `complex`) ou sur un **diff** (après les tests, avant la
  clôture). L'étape « Challenger » des workflows précise le moment.
- Dans la conversation, ou, pour une tâche `complex`, par l'agent `engineering-challenger` (un par angle, en
  parallèle, en lecture seule) quand il est installé ; la conversation principale consolide leurs observations.

## Challenge et audit
| | Challenge (couche B) | Audit (couche C) |
|---|---|---|
| Moment | pendant le développement | après, sur un changement ou un état terminé |
| Sortie | observations dans la conversation, reprises dans le compte rendu | évaluations, findings, rapport, verdict calculé |
| Moteur | non requis | `engstd report` |
| Blocage | seulement une observation `critical` ou `high` de confiance `high` | verdict `NO_GO` |
| Indépendance | regard neuf sur une décision, sans prétention d'indépendance | revue indépendante, jamais par l'auteur (`DSO-REVIEW-001`) |

Un challenge peut recommander un audit ; il ne le remplace jamais.

## Format d'une observation
| Champ | Contenu |
|---|---|
| Emplacement | fichier et ligne, composant, ou élément de la conception |
| Constat | ce qui est observé, factuellement |
| Conséquence | ce qui peut arriver, et pour qui |
| Sévérité | `critical`, `high`, `medium`, `low` : même échelle que le catalogue ; voir la section « Sévérité indicative » de l'angle |
| Confiance | `high` (constaté et reproductible), `medium` (constaté, impact à confirmer), `low` (hypothèse) |
| Action suggérée | ce qu'il faudrait changer ou vérifier, dans le périmètre de la tâche |
| Contrôle | identifiant du catalogue, ou « non référencé » pour une recommandation sans contrôle |

## Règles
1. **Argumenter.** Chaque observation repose sur ce qui a été lu (fichier, ligne, diff, conception) ; une supposition
   a une confiance `low` et est présentée comme telle. Aucune observation inventée.
2. **Hiérarchiser.** Par sévérité, puis par confiance. Au plus une dizaine d'observations détaillées ; les remarques
   mineures sont regroupées en une ligne et ne bloquent rien.
3. **Ne pas bloquer arbitrairement.** Seule une observation `critical` ou `high` de confiance `high` empêche l'état
   `READY_FOR_REVIEW`, tant qu'elle n'est ni traitée ni acceptée explicitement par l'utilisateur. L'acceptation est
   tracée dans le compte rendu ; si elle affaiblit un contrôle de sécurité, elle passe par une exception de risque
   (`DSO-EXC-001`).
4. **Rester dans l'angle.** Ne pas signaler ce que la section « Ne pas signaler » de l'angle exclut, ni des
   préférences de style.
5. **Ne rien modifier.** Le challenge produit des observations ; l'implémenteur décide et corrige dans le périmètre
   de la tâche, ou inscrit une action restante.
6. **Ni verdict, ni fichier.** Pas de `PASS`, `FAIL` ni `GO` ; pas d'évaluations ni de findings. L'absence
   d'observation n'est pas une conformité : dire « aucune observation significative dans le périmètre examiné » et
   lister ce qui n'a pas été examiné.
7. **Pas d'indépendance revendiquée.** Un challenge mené dans la session de l'auteur réduit les erreurs mais ne
   remplace pas la revue indépendante (`DSO-REVIEW-001`) ; recommander l'audit correspondant quand le changement est
   sensible.
8. **Rendre compte.** Angles passés, observations retenues et suites données : rubrique « Challenges et revues » de
   `core/templates/delivery-report.md`.
