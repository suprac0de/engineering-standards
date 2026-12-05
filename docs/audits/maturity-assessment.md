# Évaluation de maturité

`engstd assess` (et `engstd report --kind project-assessment --maturity`, utilisé par la skill
`/project-assessment`) calcule un score de maturité global et par domaine à partir des preuves disponibles.

> Le score est un **indicateur de pilotage interne**. Il ne constitue ni une certification, ni une attestation de
> conformité, ni une garantie d'absence de vulnérabilité. Il mesure les preuves fournies, pas la qualité réelle du
> projet : un domaine peu outillé obtient un score bas, ou aucun niveau, même s'il est bien fait.

Paramètres : [`core/maturity/maturity-model.yml`](../../engineering-framework/core/maturity/maturity-model.yml).
Calcul : `engineering-framework/tools/lib/engstd/maturity.py`.

## Calcul

Seuls les contrôles **applicables** et **dans le périmètre** comptent ; `NOT_APPLICABLE` est exclu.

1. **Poids** d'un contrôle selon sa sévérité : critical 10, high 6, medium 3, low 1, info 0 (exclu).
2. **Crédit** = poids × crédit du statut × facteur de qualité de la preuve :
   - statut : `PASS` 1,0 ; `WARNING` 0,5 ; `FAIL`, `NOT_RUN`, `ERROR` 0 ;
   - qualité de la preuve : `strong` 1,0 ; `moderate` 0,8 ; `weak` 0,4.
3. **Score brut** du domaine = 100 × Σ crédits / Σ poids.
4. **Couverture** = Σ poids des contrôles évalués (statut autre que `NOT_RUN` ou `ERROR`) / Σ poids.
5. **Plafonds**, appliqués quel que soit le nombre de contrôles réussis :

   | Cas | Plafond du domaine | Plafond global |
   |---|---|---|
   | contrôle **critique** en `FAIL` | 30 | 40 |
   | contrôle **critique** `NOT_RUN` ou `ERROR` | 50 | 60 |
   | contrôle **élevé** en `FAIL` | 60 | 75 |

6. **Niveau** : 5 Optimisé (≥ 90), 4 Maîtrisé (≥ 75), 3 Défini (≥ 60), 2 Géré (≥ 40), 1 Initial. Sous une
   couverture de **60 %**, aucun niveau n'est attribué : « preuves insuffisantes ».

Le score global applique le même calcul à l'ensemble des contrôles, avec les plafonds globaux.

### Qualité de la preuve

| Source | Qualité retenue |
|---|---|
| check automatisé, contrôle en mode `automated` | `strong` |
| check automatisé, contrôle en mode `automated_and_manual` sans évaluation du volet manuel | `moderate` |
| évaluation d'audit | la valeur déclarée (`evidence_quality`) ; à défaut `moderate` si des preuves sont jointes, `weak` sinon |
| finding (hors outil) | `moderate` |

## Domaines

Sécurité, Architecture, Qualité du code, Tests, Performance, Fiabilité et observabilité (les domaines `reliability`
et `observability` du catalogue sont agrégés), Documentation, DevSecOps, Maintenabilité.

## Lire le résultat

- Un **plafond** appliqué est toujours expliqué dans le rapport, avec le contrôle qui le déclenche. Traiter ce
  contrôle avant tout le reste : c'est lui qui limite le score.
- « **Preuves insuffisantes** » ne veut pas dire « mauvais » : les preuves manquent. Le plan d'amélioration indique
  les contrôles à évaluer ou à outiller.
- Comparer deux scores n'a de sens qu'à périmètre, profil et version du framework identiques. Une montée de version
  mineure peut ajouter des contrôles et faire baisser la couverture.
- Ne jamais présenter le score à l'extérieur comme une conformité.

## Exemple

Un domaine Sécurité avec 20 contrôles `high` en `PASS` (preuve forte) et un contrôle `critical` non vérifié :
score brut = 100 × 120 / 130 ≈ 92, **plafonné à 50** ; couverture = 120 / 130 ≈ 0,92 ; niveau 2 (Géré). Le score
global est plafonné à 60. C'est le comportement attendu : un contrôle critique non vérifié ne se compense pas.
