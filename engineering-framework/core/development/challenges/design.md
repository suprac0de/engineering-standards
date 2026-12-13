# Angle — Conception du code

Questionne la forme du code produit : est-il simple à comprendre, à modifier et à tester ? Règles communes et format
des observations : [README.md](README.md). Principes et leurs limites : `core/development/principles/design.md`.

## Questions
1. **Complexité** — méthodes longues, imbrications profondes, conditions difficiles à suivre, classes ou composants
   qui font plusieurs choses.
2. **Abstractions** — interface, fabrique ou couche ajoutée sans second usage ni frontière réelle ; à l'inverse,
   abstraction manquante qui force à dupliquer un même comportement.
3. **Duplication** — une règle métier écrite à deux endroits, qui finira par diverger.
4. **Couplage** — dépendance à une classe concrète, à un état global ou à un ordre d'appel implicite ; un changement
   local qui oblige à modifier beaucoup d'autres fichiers.
5. **Lisibilité** — noms qui disent l'intention, flux d'erreurs explicite, commentaires qui expliquent le pourquoi et
   pas le comment.
6. **Maintenabilité** — gestion d'erreur cohérente, types qui portent les invariants, code mort ou commenté, écarts
   avec les conventions du code voisin.

## Preuves à examiner
- Le diff, lu fichier par fichier, et le code voisin qu'il imite ou dont il s'écarte.
- Les résultats du lint et du formateur du projet s'ils ont été exécutés (`engstd gate`), sinon `NOT_RUN`.
- Les tests : un code difficile à tester signale souvent un couplage.

## Contrôles liés
| Question | Contrôles |
|---|---|
| 1 | `CQ-SIZE-001` |
| 2, 4 | `ARC-DESIGN-001` |
| 3 | `CQ-DUP-001` |
| 5, 6 | `CQ-ERR-001`, `CQ-TYPE-001`, `CQ-DEAD-001`, `MNT-CONSIST-001` |

## Sévérité indicative
- `critical` : rare pour cet angle ; réservé à une erreur de conception qui produit des résultats faux sur un flux
  critique (montant calculé en flottant, par exemple, `CQ-MONEY-001`).
- `high` : règle métier sensible (droits, montants, éligibilité) dupliquée avec un risque de divergence ; erreur
  avalée silencieusement sur un chemin important.
- `medium` : unité trop longue ou mêlant plusieurs responsabilités ; abstraction sans besoin ; couplage qui rend le
  code difficile à tester.
- `low` : nom peu clair, commentaire obsolète, écart mineur avec les conventions.

## Ne pas signaler
- Ce que le formateur et le linter du projet tranchent déjà (`CQ-FMT-001`, `CQ-LINT-001`).
- Une conception différente mais équivalente : une préférence n'est pas une observation.
- Le code non touché par la tâche, sauf s'il rend le changement fragile.
