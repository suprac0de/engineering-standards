# Angle — Dette technique

Questionne ce que le changement laisse derrière lui. Règles communes et format des observations :
[README.md](README.md). Distinguer la dette **introduite** par le changement (à traiter ou à tracer), la dette
**existante** dans la zone touchée (à signaler) et celle du reste du code (hors périmètre).

## Questions
1. **Raccourcis techniques** — valeur codée en dur, contournement « provisoire », vérification désactivée,
   copier-coller, gestion d'erreur reportée.
2. **Duplications** — logique ou configuration copiée au lieu d'être réutilisée.
3. **Dépendances vieillissantes** — version de plateforme ou de framework hors support, bibliothèque non maintenue,
   nouvelle dépendance qui double une dépendance existante.
4. **TODO et FIXME significatifs** — ajoutés par le changement, ou existants dans la zone touchée, sans suivi.
5. **Composants trop complexes** — classe, service ou composant qui grossit encore avec le changement.
6. **Incohérences architecturales** — second motif à côté d'un motif établi (second format d'erreur, second client
   HTTP, seconde façon de gérer l'état), exception de risque expirée sur la zone touchée.

## Preuves à examiner
- Le diff (TODO, FIXME, code commenté, annotations de désactivation) et la zone touchée.
- Les fichiers de dépendances, `engstd detect` (versions hors plage) et les versions supportées des frameworks.
- `project/exceptions.yml` s'il existe ; le suivi de dette du projet.

## Contrôles liés
| Question | Contrôles |
|---|---|
| 1, 4 | `MNT-DEBT-001`, `CQ-DEAD-001` |
| 2 | `CQ-DUP-001` |
| 3 | `MNT-VERSION-001`, `MNT-DEPS-001`, `DSO-SCA-001` |
| 5 | `CQ-SIZE-001` |
| 6 | `MNT-CONSIST-001`, `DSO-EXC-001` |

## Sévérité indicative
- `critical` : rare pour cet angle ; réservé à une dette introduite qui désactive un contrôle de sécurité.
- `high` : dette introduite qui crée un comportement incohérent pour les utilisateurs ou les consommateurs (second
  format d'erreur, par exemple) ; vérification désactivée sans exception de risque.
- `medium` : duplication introduite ; TODO ajouté sans suivi ; composant touché qui dépasse nettement les seuils du
  projet ; version hors support sur le composant touché (dette existante, signalée sans bloquer).
- `low` : incohérence mineure, dette existante isolée.

## Ne pas signaler
- La dette existante sans lien avec le changement, comme motif de blocage : au plus une action de suivi.
- Une réécriture complète comme action suggérée : proposer la prochaine étape réaliste.
- Une montée de version sans raison de support, de sécurité ou de besoin fonctionnel.
