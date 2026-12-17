# Politique de qualité d'ingénierie

Cette politique résume les exigences de conception, de maintenabilité, de tests et de performance, et renvoie aux
contrôles qui les définissent. Chaque exigence est définie une seule fois, dans le catalogue (`core/controls/`, packs
technologiques, profils d'architecture) ; en cas d'écart, le catalogue fait foi. La sélection pour un projet et ses
raisons : `python3 engineering-framework/tools/engstd.py controls --explain`.

## Conception
- Règles métier dans la couche domaine ou application, pas dans les contrôleurs ni dans les composants Angular
  (`ARC-LAYER-001`).
- Frontières de modules et sens des dépendances explicites (`ARC-BOUND-001`, `ARC-LAYER-001`) ; vérifiables par
  `engstd fitness` à partir de `project/architecture-rules.yml`.
- Pas de dépendance circulaire ni d'accès caché à la base de données d'un autre module (`ARC-DEP-001`,
  `ARC-DATA-001`).
- ADR pour les choix structurants : authentification, propriété des données, persistance, messagerie, cache,
  versionnage d'API, déploiement et style d'architecture (`ARC-ADR-001`).
- Préférer des conceptions simples et observables aux abstractions spéculatives (`ARC-SIMPLE-001`).
- Appliquer SOLID et la conception objet à bon escient, pas par rituel (`ARC-DESIGN-001`) :
  - responsabilité unique : une classe ou un service change pour une seule raison ; scinder une classe qui mêle
    orchestration, règles métier et entrées-sorties ;
  - ouvert/fermé : préférer ajouter une implémentation (stratégie, nouvelle classe) plutôt que multiplier les
    branchements sur un type ou une énumération dans la logique existante ;
  - substitution de Liskov : un sous-type respecte le contrat de son supertype (préconditions, invariants,
    exceptions) ; si la substitution change le comportement correct de l'appelant, la hiérarchie est fausse ;
  - ségrégation des interfaces : limiter une interface ou un port à ce dont un appelant donné a réellement besoin ;
    ne pas imposer à un client des méthodes qu'il n'utilise jamais ;
  - inversion des dépendances : dépendre d'abstractions aux frontières d'architecture (ports entre couches ou
    modules) et injecter les implémentations concrètes (injection Spring, injection Angular) ; le code du domaine ou
    de l'application n'instancie pas l'infrastructure ;
  - préférer la composition à l'héritage ; réserver l'héritage aux vraies relations « est un » au contrat stable,
    jamais pour partager du code ;
  - ce sont des outils pour le problème du moment, pas une obligation d'ajouter des interfaces ou des abstractions dont
    personne n'a encore besoin (voir la préférence pour les conceptions simples ci-dessus).
- Le profil d'architecture du projet (`architecture.style`) ajoute ses propres contrôles (`architecture-profiles/`).

## Maintenabilité
- Petites classes et fonctions cohésives, noms clairs, contrats explicites (`CQ-SIZE-001`).
- Pas de code mort, de TODO non suivi, de règle métier dupliquée ni de `catch` qui ignore l'erreur (`CQ-DEAD-001`,
  `CQ-DUP-001`, `CQ-ERR-001`).
- Éviter `Object` générique, les conversions non vérifiées et le `any` de TypeScript, hors frontières
  d'interopérabilité documentées (`CQ-TYPE-001`, `NG-TS-001`).
- Modèle d'erreur cohérent et journalisation structurée (`CQ-ERR-001`, `OBS-LOG-001`).
- Documenter les invariants métier non évidents et les hypothèses de sécurité (`DOC-SEC-001`).
- Formatage automatique, lint et compilation sans erreur (`CQ-FMT-001`, `CQ-LINT-001`, `CQ-BUILD-001`) ; montants
  représentés exactement (`CQ-MONEY-001`).
- Versions supportées, dépendances justifiées, cohérence avec les conventions existantes, dette suivie
  (`MNT-VERSION-001`, `MNT-DEPS-001`, `MNT-CONSIST-001`, `MNT-DEBT-001`).
- Commits à objet unique, message qui dit quoi et pourquoi, reformatage séparé du comportement (`MNT-COMMIT-001`).

## Tests
- Critères d'acceptation observables, chacun relié à un test ou à une vérification (`TST-ACCEPT-001`).
- Tests déterministes, isolés et porteurs d'assertions significatives (`TST-QUAL-001`).
- Tester le comportement observable et les cas d'échec, pas les détails d'implémentation privés (`TST-NEG-001`).
- Tests unitaires pour les règles du domaine ; tests d'intégration pour la persistance, la sécurité et la
  configuration ; tests d'API pour les contrats et l'autorisation ; tests de bout en bout pour les parcours
  utilisateurs critiques (`TST-UNIT-001`, `TST-INT-001`, `TST-AUTHZ-001`, `TST-E2E-001`).
- La couverture est un signal, pas une preuve : seuils définis selon le risque, chemins critiques obligatoirement
  testés (`TST-COV-001`).
- Aucun test ignoré ou instable sans ticket, responsable et échéance (`TST-QUAL-001`).
- Migrations de schéma testées ; un test de non-régression pour chaque correction (`TST-MIG-001`, `TST-REG-001`).

## Performance
- Objectifs de performance (SLO) issus du besoin métier ; ne pas inventer de seuil de latence universel
  (`PERF-SLO-001`).
- Mesurer avant d'optimiser (`PERF-MEASURE-001`).
- Examiner les plans de requête, les index, les requêtes N+1, la pagination, la taille des réponses, la justesse du
  cache, les pools de threads et de connexions et les budgets de bundle frontend (`PERF-DB-001`, `PERF-RES-001`,
  `PERF-FE-001`).
- Tests de charge sur des charges et des volumes de données réalistes pour les systèmes critiques (`PERF-LOAD-001`).
