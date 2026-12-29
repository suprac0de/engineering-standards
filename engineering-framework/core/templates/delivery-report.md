# Compte rendu de livraison — [titre de la tâche]

Modèle unique du compte rendu de fin de tâche de développement (skill `feature-completion`, workflows de
`core/development/workflows/`). Il ne remplace pas un rapport d'audit : il dit ce qui a été fait et prouvé, pas que le
changement est conforme. Rédiger dans `project.reporting_language` du profil s'il est renseigné, sinon en français.
Supprimer les indications entre crochets ; écrire « aucun » plutôt que supprimer une rubrique.

- **État** : `READY_FOR_REVIEW` | `INCOMPLETE` | `BLOCKED`
- **Classification** : type `[feature…]`, taille `[trivial|small|standard|complex]`, signaux `[…]` (sortie de
  `engstd route` si disponible)
- **Workflow suivi** : `[core/development/workflows/….md]` — étapes omises et pourquoi : [aucune | …]
- **Skills du routage** : invoquées : [`…` | aucune] — non invoquées et pourquoi : [aucune | `skill` — raison
  (facultative à cette taille et rule `…` appliquée, étape omise…)]

États (distincts des verdicts d'audit ; aucun ne signifie « conforme ») :
- `READY_FOR_REVIEW` : les conditions de sortie du workflow sont remplies et prouvées ; une revue indépendante peut
  commencer.
- `INCOMPLETE` : au moins une condition de sortie n'est pas remplie ; la liste des manques est ci-dessous.
- `BLOCKED` : une décision humaine ou un prérequis manque ; la question posée est ci-dessous.

## 1. Résumé
[Ce qui a changé et pourquoi, en quelques lignes ; lien vers le besoin ou le ticket.]

## 2. Implémenté
| Élément | Fichiers | Critère d'acceptation couvert |
|---|---|---|
| [comportement ajouté ou modifié] | `[chemin]` | [critère] |

Non implémenté ou reporté : [aucun | élément — raison].

## 3. Décisions de conception et de sécurité
[Option retenue et alternatives écartées ; ADR créé ou à créer ; frontières de confiance, autorisation, données
sensibles. Contrôles du catalogue pris en compte (`SEC-…`, `TST-…`) ; recommandations non référencées signalées comme
telles.]

Décisions validées par l'utilisateur (critères d'acceptation compris) :
| Date | Question | Décision |
|---|---|---|
| [AAAA-MM-JJ] | [question posée] | [réponse] |

Trace versionnée : [pull request, ADR ou journal de décisions du projet | à créer — action en section 10]. Le dossier
`audits/` est ignoré par Git par défaut : il ne suffit pas.

## 4. Vérifications exécutées
| Commande exacte | Résultat | Ce que cela prouve |
|---|---|---|
| `[commande]` | [réussite, échec, nombre de tests] | [comportement ou contrôle couvert] |

## 5. Vérifications non exécutées (`NOT_RUN`)
| Vérification | Raison | Qui peut l'exécuter et comment |
|---|---|---|
| [test d'intégration, build complet, `engstd gate`…] | [outil absent, accès manquant…] | [commande] |

Une vérification absente de la section 4 est `NOT_RUN`, jamais réussie.

## 6. Problèmes rencontrés
[Échecs, contournements, comportements inattendus et ce qui a été fait ; « aucun » sinon.]

## 7. Risques connus et limites
[Cas non couverts, hypothèses (`REPLACE_ME` du profil, version inconnue), dette introduite et son suivi
(`MNT-DEBT-001`).]

## 8. Impact
- **Base de données** : [aucun | migration `[fichier]`, réversible oui/non, volume, verrouillage, retour arrière]
- **Configuration** : [aucun | nouvelle propriété, valeur par défaut, secret requis (sans sa valeur)]
- **Déploiement** : [aucun | ordre de déploiement, compatibilité avec la version précédente, drapeau de
  fonctionnalité]
- **API et contrats** : [aucun | changement compatible ou incompatible, consommateurs à prévenir]
- **Dépendances** : [aucune | ajout, mise à jour ou retrait et sa justification (`MNT-DEPS-001`)]

## 9. Challenges et revues
- Angles de challenge passés : [aucun | angle — observations retenues et suites données]
- Audits recommandés avant fusion : [selon `engstd route` et `core/audits/change-risk-matrix.md` : `code-review`,
  `security-audit`… ; jamais réalisés par l'auteur du changement (`DSO-REVIEW-001`)]

## 10. Actions restantes
| Action | Responsable | Bloquante pour la revue |
|---|---|---|
| [action] | [personne, équipe ou « à désigner »] | oui/non |
