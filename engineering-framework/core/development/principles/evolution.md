# Principes d'évolution

Un code vit plus longtemps que la tâche qui l'a créé. Ces principes protègent la capacité à le modifier sans risque.

## Gestion des dépendances
- **Objet** : chaque dépendance est justifiée, maintenue, dans une version prise en charge et sans vulnérabilité connue
  non traitée ; les versions sont épinglées par le mécanisme du projet (fichier de verrouillage).
- **Quand l'appliquer** : à tout ajout, mise à jour ou retrait de dépendance.
- **Quand s'en abstenir** : ajouter une bibliothèque pour quelques lignes que la plateforme ou une dépendance déjà
  présente couvre ; mettre à jour des dépendances sans rapport avec la tâche.
- **Risques d'une application mécanique** : mises à jour massives non testées ; dépendance abandonnée ou de provenance
  douteuse (nom proche d'un paquet connu) ; mise à jour automatique sans revue.
- **Contrôles liés** : `MNT-DEPS-001`, `MNT-VERSION-001`, `DSO-SCA-001`, `DSO-SBOM-001`.

## Testabilité
- **Objet** : un code dont le comportement se vérifie par des tests rapides et déterministes : dépendances injectées,
  effets de bord isolés, temps et aléa contrôlables.
- **Quand l'appliquer** : toute règle métier et toute frontière (API, persistance, sécurité).
- **Quand s'en abstenir** : rendre public ou injectable un détail interne seulement pour le tester ; tester
  l'implémentation plutôt que le comportement.
- **Risques d'une application mécanique** : simulacres qui reproduisent l'implémentation, tests fragiles à chaque
  refactoring, couverture élevée sans assertion utile.
- **Contrôles liés** : `TST-QUAL-001`, `TST-UNIT-001`, `TST-INT-001`, `TST-COV-001`.

## Documentation
- **Objet** : documenter ce que le code ne dit pas : pourquoi (ADR), comment l'utiliser (API), comment l'exploiter
  (configuration, déploiement, migrations), les invariants et hypothèses de sécurité.
- **Quand l'appliquer** : changement de comportement visible, de contrat, de configuration ou de procédure.
- **Quand s'en abstenir** : paraphraser le code dans des commentaires ; dupliquer une information qui existe déjà
  (renvoyer plutôt).
- **Risques d'une application mécanique** : documentation obsolète, plus dangereuse que son absence.
- **Contrôles liés** : `DOC-API-001`, `DOC-OPS-001`, `DOC-SEC-001`, `DOC-README-001`, `ARC-ADR-001`.

## Gestion de version
- **Objet** : changements petits et cohérents, messages qui disent pourquoi, contrats versionnés, compatibilité
  préservée ou rupture annoncée.
- **Quand l'appliquer** : à chaque changement ; versionnement explicite pour toute API consommée par d'autres.
- **Quand s'en abstenir** : versionner une API interne à un seul déploiement dont tous les consommateurs changent
  ensemble.
- **Risques d'une application mécanique** : commits mêlant reformatage et changement de comportement, ruptures de
  contrat déguisées en évolutions mineures.
- **Contrôles liés** : `ARC-CONTRACT-001`, `MSVC-CONTRACT-001`. L'hygiène des commits (taille, message) est une
  recommandation non référencée.

## Dette technique
- **Objet** : la dette est un choix visible : consignée, chiffrée par son impact, avec un responsable et une échéance.
- **Quand l'appliquer** : un compromis est fait pour livrer (contournement, test manquant, duplication temporaire).
- **Quand s'en abstenir** : appeler « dette » une préférence de style ; rembourser une dette sans impact au détriment du
  besoin.
- **Risques d'une application mécanique** : TODO sans suivi, registre de dette jamais relu.
- **Contrôles liés** : `MNT-DEBT-001`, `CQ-DEAD-001`, `DSO-EXC-001`.
