# Principes de conception du code

Référence pour `feature-architect`, les skills technologiques et les challenges. Un principe est un outil pour un
problème présent, pas une règle à appliquer partout : chaque section dit quand s'en abstenir. Les exigences restent
celles du catalogue (contrôles cités) ; la politique de qualité (`core/policies/quality-policy.md`) détaille SOLID.

## Code lisible (« Clean Code »)
- **Objet** : un code que le prochain lecteur comprend vite — noms qui disent l'intention, fonctions courtes et
  cohésives, un niveau d'abstraction par fonction, erreurs explicites.
- **Quand l'appliquer** : à tout code écrit ou modifié dans la tâche.
- **Quand s'en abstenir** : réécrire du code voisin qui fonctionne, hors périmètre, pour le « nettoyer ».
- **Risques d'une application mécanique** : fragmenter en micro-fonctions qui dispersent la logique ; renommer en
  masse et rendre le diff illisible ; imposer un style différent des conventions du projet.
- **Contrôles liés** : `CQ-SIZE-001`, `CQ-ERR-001`, `MNT-CONSIST-001`, `CQ-FMT-001`.

## SOLID
- **Objet** : responsabilité unique, extension sans modification, sous-types substituables, interfaces étroites,
  dépendance envers des abstractions aux frontières.
- **Quand l'appliquer** : une classe change pour plusieurs raisons ; des branchements sur un type se multiplient ;
  une couche dépend d'un détail d'infrastructure ; un test exige un environnement complet faute de point d'injection.
- **Quand s'en abstenir** : une seule implémentation sans variation prévisible ; un script ou un adaptateur trivial.
- **Risques d'une application mécanique** : une interface par classe, des fabriques et des stratégies sans second cas,
  des hiérarchies d'héritage pour partager du code.
- **Contrôles liés** : `ARC-DESIGN-001`, `ARC-LAYER-001`.

## DRY (ne pas dupliquer la connaissance)
- **Objet** : une règle métier, une validation ou une constante de domaine définie à un seul endroit.
- **Quand l'appliquer** : la même règle apparaît à plusieurs endroits et doit évoluer ensemble.
- **Quand s'en abstenir** : deux codes se ressemblent mais changent pour des raisons différentes ; mutualiser créerait
  un couplage entre modules indépendants. Une validation de confort côté client ne remplace pas celle du serveur : les
  deux coexistent.
- **Risques d'une application mécanique** : abstractions génériques à paramètres multiples, couplage entre contextes
  métier, utilitaires « communs » qui deviennent un point de dépendance central.
- **Contrôles liés** : `CQ-DUP-001`, `ARC-BOUND-001`.

## KISS et YAGNI
- **Objet** : la solution la plus simple qui répond au besoin présent et à ses contraintes connues.
- **Quand l'appliquer** : toujours comme point de départ ; toute complexité ajoutée se justifie par un besoin ou un
  risque identifié.
- **Quand s'en abstenir** : une contrainte connue et proche rend la solution simple coûteuse à faire évoluer (contrat
  public, format de données persistées, sécurité) ; la décider tôt coûte moins cher.
- **Risques d'une application mécanique** : ignorer une contrainte de sécurité ou de volume « pour faire simple » ;
  repousser une décision de contrat public qui sera ensuite incompatible.
- **Contrôles liés** : `ARC-SIMPLE-001`.

## Séparation des responsabilités
- **Objet** : séparer règles métier, orchestration, présentation et entrées-sorties.
- **Quand l'appliquer** : logique métier dans un contrôleur, un composant d'interface ou une entité de persistance ;
  appels réseau ou base de données mêlés aux règles.
- **Quand s'en abstenir** : découper un traitement simple en couches qui ne font que déléguer.
- **Risques d'une application mécanique** : couches « passe-plat », mappings répétés sans valeur.
- **Contrôles liés** : `ARC-LAYER-001`, `ARC-CONTRACT-001`.

## Patrons de conception
- **Objet** : solutions connues à des problèmes récurrents (stratégie, adaptateur, fabrique, observateur…), qui donnent
  un vocabulaire commun.
- **Quand l'appliquer** : le problème du patron est présent (plusieurs algorithmes interchangeables, interface
  externe à adapter) et le projet n'a pas déjà une solution établie.
- **Quand s'en abstenir** : pour « préparer l'avenir » ; quand le framework fournit déjà le mécanisme (injection de
  dépendances, événements).
- **Risques d'une application mécanique** : indirections multiples, code plus long que le problème.
- **Contrôles liés** : `ARC-DESIGN-001`, `ARC-SIMPLE-001`, `MNT-CONSIST-001`.
