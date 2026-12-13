# Workflow — Correction de sécurité

Type `security-fix` de la table de routage (taille minimale `small`). Tailles, notation des étapes et règles
communes : [README.md](README.md).

## Déclenchement
Vulnérabilité signalée ou constatée (alerte d'analyse statique ou de dépendances, signalement, constat en cours de
travail), durcissement demandé. Pour un finding d'un rapport d'audit du framework, le point d'entrée est la skill
`remediate-findings` (un finding sélectionné à la fois).

## Informations nécessaires
- Description, composants et versions affectés, conditions d'exploitation, exposition (`project/project-profile.yml`).
- Données concernées et leur sensibilité ; contrôle du catalogue concerné.
- Politique de divulgation du projet s'il en a une (ne pas publier de détail exploitable avant la correction).

## Étapes
1. `[small+]` **Qualifier** — confirmer par la lecture du code ou un test local avec des données fictives ; jamais
   d'exploitation contre un système sans autorisation. Gravité, contrôle lié, confiance.
2. `[small+]` **Écrire le test qui démontre le défaut** — il échoue avant la correction (`test-engineer`,
   `TST-REG-001`).
3. `[small+]` **Corriger la cause** — côté serveur, au bon niveau, validation positive plutôt que liste de refus,
   jamais seulement côté client (`secure-coding-guardian`, `NG-SEC-002`).
4. `[complex]` **Concevoir une correction structurelle** — mécanisme d'authentification, plusieurs composants
   (`feature-architect`).
5. `[small+]` **Chercher les variantes** — même motif ailleurs ; corriger dans le périmètre convenu, signaler le reste.
6. `[small+]` **Dépendance vulnérable** — version corrigée la plus proche, notes de version lues, pas de saut de version
   majeure sans accord (`DSO-SCA-001`, `MNT-DEPS-001`).
7. `[small+]` **Vérifier** — test, build, tests, `engstd gate` (analyses de sécurité disponibles).
8. `[small+]` **Challenger** — appliquer avec `engineering-challenge` les angles retenus par le routage, sur le
   diff ; pour `complex`, aussi sur la conception avant d'implémenter. Traiter, ou faire accepter explicitement par
   l'utilisateur, toute observation `critical` ou `high` de confiance `high` ; aucun angle retenu : étape sans
   objet.
9. `[small+]` **Clore** — compte rendu sans détail exploitable superflu (`feature-completion`) ; recommander
   `security-audit`.

## Skills sollicitées
| Taille | Skills |
|---|---|
| `small` | `secure-coding-guardian`, `test-engineer`, `feature-completion` |
| `standard` | `secure-coding-guardian`, `test-engineer`, `feature-completion` |
| `complex` | `feature-architect`, `secure-coding-guardian`, `test-engineer`, `feature-completion` |

Plus la skill technologique (guide de sécurité du pack). Audit recommandé à toutes les tailles : `security-audit`,
réalisé par quelqu'un d'autre que l'auteur de la correction.

Angles de challenge (`engineering-challenge`) : `small` : `security` ; `standard` : `security`, `tests` ; `complex` :
`security`, `tests`. S'y ajoutent ceux des signaux.

## Validations
- Le test démontre le défaut avant et son absence après.
- Variantes recherchées ; résultat consigné.
- Aucun secret, jeton ni donnée réelle dans le code, les tests ou le compte rendu (`SEC-SECRET-001`).

## Livrables
- Correction, test, compte rendu, et le cas échéant la liste des variantes hors périmètre.

## Conditions de sortie
`READY_FOR_REVIEW` si le défaut est démontré, corrigé et couvert par un test, et que l'audit de sécurité est
recommandé. Correction partielle ou palliative : `INCOMPLETE`, avec le risque résiduel.

## Intervention humaine
- Secret exposé : sa révocation et sa rotation sont faites par un humain (`SEC-SECRET-002`) ; l'agent ne les simule
  pas.
- Risque accepté temporairement : exception approuvée et datée dans `project/exceptions.yml` (`DSO-EXC-001`).
- Communication ou divulgation : décision humaine.
