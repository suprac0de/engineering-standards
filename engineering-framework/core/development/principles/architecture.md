# Principes d'architecture interne

Structure **à l'intérieur** d'une application ou d'un service. Le style de déploiement (monolithe, monolithe
modulaire, microservices, hybride, serverless) relève des profils d'architecture (`architecture-profiles/`) et de
`architecture.style` du profil projet. Le premier principe : suivre la structure déjà en place, et ne la changer que
par une décision explicite (ADR).

## Architecture en couches
- **Objet** : présentation ou API → application (cas d'usage, transactions) → domaine (règles) → infrastructure
  (persistance, messagerie, services externes), dépendances orientées vers l'intérieur.
- **Quand l'appliquer** : application métier classique ; c'est la structure par défaut des packs Spring Boot et
  Angular.
- **Quand s'en abstenir** : outil ou service très simple (quelques opérations sans règle métier), où les couches ne
  feraient que déléguer.
- **Risques d'une application mécanique** : couches passe-plat ; domaine anémique pendant que la logique migre dans
  les services techniques ; contournement des couches « pour aller vite ».
- **Contrôles liés** : `ARC-LAYER-001`, `ARC-DEP-001`, `ARC-NAME-001`.

## Architecture hexagonale (ports et adaptateurs) et Clean Architecture
- **Objet** : le cœur métier ne dépend d'aucun détail technique ; il expose et consomme des ports, implémentés par des
  adaptateurs (web, base de données, messagerie).
- **Quand l'appliquer** : règles métier riches et durables ; plusieurs canaux d'entrée ou fournisseurs
  interchangeables ; besoin de tester le domaine sans infrastructure.
- **Quand s'en abstenir** : application surtout CRUD ; équipe ou projet qui suit déjà une autre structure cohérente ;
  l'introduire sur une partie seulement d'un module crée deux styles concurrents.
- **Risques d'une application mécanique** : multiplication des interfaces et des mappings, entités dupliquées à chaque
  couche, structure de dossiers imposante pour peu de logique.
- **Contrôles liés** : `ARC-LAYER-001`, `ARC-BOUND-001`, `ARC-SIMPLE-001`.

## Conception pilotée par le domaine (DDD)
- **Objet** : stratégique — contextes délimités, langage commun, propriété claire des données ; tactique — agrégats,
  invariants, objets valeur, événements de domaine.
- **Quand l'appliquer** : domaine complexe avec des règles qui évoluent ; plusieurs équipes ou modules à délimiter ; le
  découpage stratégique sert aussi à décider des frontières de modules ou de services.
- **Quand s'en abstenir** : domaine simple ou purement technique ; la tactique DDD (agrégats, dépôts par agrégat) n'est
  pas utile sans invariants à protéger.
- **Risques d'une application mécanique** : vocabulaire DDD sans modélisation réelle ; agrégats trop larges qui
  sérialisent les écritures ; événements de domaine utilisés comme mécanisme d'intégration sans contrat.
- **Contrôles liés** : `ARC-BOUND-001`, `ARC-DATA-001`, `ARC-CONTRACT-001`, `REL-IDEMP-001`.

## Modularité et frontières
- **Objet** : modules à responsabilité claire, n'exposant qu'une API publique, propriétaires de leurs données, sans
  dépendance circulaire.
- **Quand l'appliquer** : dès qu'un code est partagé par plusieurs fonctionnalités ou équipes ; vérifiable par
  `engstd fitness` avec `project/architecture-rules.yml`.
- **Quand s'en abstenir** : découper un petit code en modules dont les frontières ne protègent rien.
- **Risques d'une application mécanique** : frontières arbitraires qui forcent des appels croisés constants ; accès
  direct aux tables d'un autre module « en attendant ».
- **Contrôles liés** : `ARC-BOUND-001`, `ARC-DEP-001`, `ARC-DATA-001`, `MODMONO-BOUND-001`, `MODMONO-DATA-001`.

## Décisions d'architecture
- **Objet** : une décision structurante (authentification, propriété des données, persistance, messagerie, cache,
  versionnement d'API, déploiement, style d'architecture) est consignée dans un ADR (`core/templates/adr.md`) avec ses
  options et ses conséquences.
- **Quand l'appliquer** : la décision est coûteuse à défaire ou concerne d'autres équipes.
- **Quand s'en abstenir** : choix local et réversible (nom, découpage interne d'une classe).
- **Risques d'une application mécanique** : ADR rédigés après coup pour justifier un choix déjà fait, sans options
  réelles.
- **Contrôles liés** : `ARC-ADR-001`, `ARC-SIMPLE-001`.
