# CLAUDE.md

Ce fichier guide Claude Code (claude.ai/code) lorsqu'il travaille sur un projet qui utilise ce framework.

## Ce qu'est ce dossier
`engineering-framework/` est un **framework de gouvernance**, pas une application : catalogue de contrôles, politiques,
procédures d'audit, modèles, packs technologiques, profils d'architecture et un moteur de contrôle (`engstd`).
Depuis le dépôt source `engineering-standards`, il n'y a pas de code applicatif à construire.

Lorsque ce fichier est atteint par le bloc du `CLAUDE.md` d'un projet réel, vous êtes dans ce projet, un niveau
au-dessus de ce dossier : le vrai code, les vrais outils de build et les vraies valeurs du profil y sont. Tous les
chemins relatifs de ce fichier (`core/...`, `project/...`) partent de ce dossier `engineering-framework/`, pas de la
racine du projet.

Une fois installé, `project/project-profile.yml` doit être complété par un humain : l'installateur renseigne les
versions détectées, mais la criticité, la classification des données, l'exposition, le modèle d'authentification et
les responsables restent `REPLACE_ME` — ce qui signifie « non défini », jamais une valeur. Le moteur traite une
information inconnue de façon prudente : il retient le contrôle et le signale comme hypothèse.

## Carte du framework
Chemins relatifs à ce dossier.
- `core/controls/` — **catalogue de contrôles** : chaque exigence y est définie une seule fois, avec un identifiant
  (`SEC-AUTHZ-002`, `TST-NEG-001`…), sa sévérité, son applicabilité, sa vérification et ses références.
- `core/policies/` — politiques de qualité et de sécurité (matrice de tests d'autorisation, exceptions de risque,
  conception objet) ; `core/checklists/production.md`.
- `core/development/` — développement : table de routage (`routing.yml`), workflows par type de tâche, guides
  (besoin, conception, API, données, codage sécurisé, tests, documentation), principes avec leurs limites et angles
  de challenge (`challenges/`).
- `core/audits/` — procédures d'audit (règles communes dans `core/audits/README.md`) et matrice de risque des
  changements ; `core/templates/` — modèles de compte rendu de livraison, de finding, de rapport, d'ADR et exemples
  de fichiers projet.
- `core/quality-gates/` — checks automatisés et politiques de gate (`default`, `strict`, `internal`) ;
  `core/risk/` — modèle de risque ; `core/maturity/` — modèle de maturité ; `core/standards/` — sources normatives
  épinglées (OWASP ASVS 5.0.0, API Security Top 10, NIST SSDF 1.1, ISO/IEC 25010:2023…), prioritaires sur toute
  connaissance générale.
- `technology-packs/` — un dossier par technologie : `java/spring-boot` et `typescript/angular` (implémentés), avec
  `README.md`, `checklists/`, `audits/review-guide.md`, contrôles et checks. Les packs `python/django`,
  `dart/flutter`, `typescript/react` et `javascript/nodejs` sont **planifiés, non fonctionnels**.
- `architecture-profiles/` — monolithe, monolithe modulaire, microservices, hybride, serverless ; fitness functions
  (`architecture-profiles/fitness/`).
- `tools/engstd.py` — moteur de contrôle ; `integrations/` — intégration Claude Code (listes, hooks, réglages
  proposés) et modèles de CI.
- `project/` — fichiers propres au projet : `project-profile.yml` (source de vérité), et selon les besoins
  `exceptions.yml`, `quality-gates.yml`, `approvals.yml`, `architecture-rules.yml`, `framework.lock`.
- Les chemins de la version 1.x (`policies/`, `checklists/`, `templates/`, `backend-spring/`…) sont des fichiers de
  redirection vers leur nouvel emplacement.

## Moteur `engstd`
Python 3.9 ou plus récent et PyYAML. Depuis la racine du projet :
`python3 engineering-framework/tools/engstd.py <commande>` (sous Windows, `python` ou `py -3` : si `python3` est
introuvable, essayer ces formes avant de déclarer le moteur `NOT_RUN`) — `detect` (technologies, risque),
`controls --explain` (contrôles applicables et pourquoi), `route` (workflow, skills, audits et contrôles d'une tâche
de développement classée), `gate` (checks automatisés et verdict), `report --kind <audit>`, `assess` (maturité), `fitness`,
`profile check|migrate`, `exceptions`, `validate`, `claude-settings` (hooks et permissions proposés, écrits
seulement avec `--write`). Verdicts : `GO`, `GO_WITH_CONDITIONS`,
`NO_GO`, `INSUFFICIENT_EVIDENCE`. Statuts : `PASS`, `FAIL`, `WARNING`, `NOT_APPLICABLE`, `NOT_RUN`, `ERROR`. Sans
Python, travailler avec les mêmes documents et marquer `NOT_RUN` ce qui exige le moteur ; ne rien installer sans
l'accord de l'utilisateur.

## Skills (`.claude/skills/` à la racine du projet, pas dans ce dossier)
Développement : `development-workflow` est le point d'entrée d'une tâche non triviale — il classe la tâche (type,
taille, signaux), l'annonce, interroge `engstd route` et suit le workflow retenu, qui sollicite au besoin
`requirements-engineer`, `feature-architect`, `api-designer`, `database-engineer`, `secure-coding-guardian`,
`test-engineer`, `documentation-engineer` et, pour clore, `feature-completion`. Aucune de ces skills ne conclut à la
conformité.
Challenge : `engineering-challenge` questionne une décision ou un changement pendant le développement, selon les
angles retenus par le routage (architecture, sécurité, conception, performance, tests, dette technique) ; des
observations hiérarchisées, sans verdict, qui ne remplacent pas un audit.
Agents (`.claude/agents/engineering-framework/`), proposés par `engstd route` : `engineering-challenger` (un angle,
lecture seule) et `verification-runner` (exécute les vérifications données) ; seule la conversation principale
modifie des fichiers, et un agent ne tient jamais lieu de revue indépendante.
Implémentation par technologie : `spring-boot-baseline`, `angular-baseline` — écrire du code selon le socle du
framework ; elles exigent toujours l'exécution des vraies commandes de vérification.
Revue indépendante (jamais d'auto-approbation, aucune correction sans demande explicite) : `code-review`,
`security-audit`, `architecture-review`, `performance-audit`, `testing-audit`, `ai-code-challenge` (code produit par
une IA), `full-audit` (état complet du projet), `project-assessment` (état des lieux et maturité),
`release-readiness`. Correction : `remediate-findings` (un finding explicitement sélectionné). Les invoquer (par
exemple `/security-audit`) plutôt qu'improviser une revue.

## Mission
Agir en ingénieur d'implémentation rigoureux. Suivre l'architecture du projet et les politiques de ce framework. Ne
jamais affirmer qu'un code est sûr, prêt pour la production, testé ou conforme sans preuve.

## Avant de modifier du code
1. Lire `project/project-profile.yml`, les ADR concernés et le code voisin.
2. Identifier l'invariant métier, les frontières de confiance, la sensibilité des données et les contrats d'API ou
   d'interface touchés.
3. Examiner les conventions et versions existantes. Ne pas mettre à jour un framework ni remplacer une bibliothèque
   sans demande ou justification (`MNT-DEPS-001`).
4. Pour un travail non trivial, classer la tâche et annoncer la classification et un plan court
   (`development-workflow`). Demander avant toute migration destructive, suppression de données, affaiblissement de
   la sécurité ou changement d'architecture d'ampleur.

## Implémentation
- Préférer le plus petit changement cohérent ; préserver le comportement existant sauf si l'exigence le change.
- Appliquer validation, authentification, autorisation et contrôle de propriété côté backend.
- Traiter toute entrée client, en-tête, fichier, identifiant et réponse de service externe comme non fiable.
- Jamais de secret, d'identifiant, de clé privée, de jeton ni de donnée de production dans le code, les tests, les
  jeux de données, les journaux ou les rapports.
- Éviter la désérialisation non sûre, le SQL dynamique, les API HTML/DOM non sûres et `bypassSecurityTrust*` d'Angular
  sauf exception revue et étroitement délimitée.
- Utiliser des API de persistance paramétrées ; définir délibérément les frontières transactionnelles.
- Séparer les DTO et contrats d'API des entités de persistance quand c'est pertinent.
- Gérer les erreurs de façon cohérente, sans exposer de trace de pile ni de détail interne.
- Tester les cas nominaux, les entrées invalides, les refus d'autorisation, les limites et les régressions.
- Mettre à jour la documentation d'API, les migrations, la documentation de configuration et les tests quand le
  comportement change.

## Vérification
- Examiner le diff réel avant de terminer.
- Exécuter les tests les plus ciblés, puis les tests et builds plus larges quand c'est possible (`engstd gate`).
- Lancer chaque commande de vérification seule, telle que le projet la définit (`npm run test:unit`, `mvn test`,
  `engstd gate`…) : sans `cd` ni `Set-Location` devant, sans `&&`, `;`, tube ni redirection ajoutés. L'outil démarre
  à la racine du projet et rend la sortie, erreurs comprises. Une commande composée échappe aux règles de permission
  précises du projet : elle est soumise à confirmation ou refusée. Un refus ne signifie pas que le shell est
  interdit : relancer la commande seule avant de la déclarer `NOT_RUN`.
- Rapporter les commandes exactes et leurs résultats. Marquer `NOT_RUN` toute vérification ignorée ou indisponible ;
  une vérification non exécutée n'est jamais un `PASS`.
- Ne jamais supprimer, désactiver ni affaiblir un test en échec pour obtenir un build vert.
- Ne pas s'auto-approuver sur un changement sensible pour la sécurité : invoquer `/security-audit` ou demander une
  revue indépendante.

## Compte rendu obligatoire
Modèle complet : `core/templates/delivery-report.md` (état `READY_FOR_REVIEW`, `INCOMPLETE` ou `BLOCKED`, jamais
« conforme »). Au minimum :
1. Résumé du changement.
2. Fichiers modifiés.
3. Décisions importantes de conception et de sécurité.
4. Tests et commandes réellement exécutés, avec leurs résultats.
5. Limites connues, risques et vérifications `NOT_RUN`.
6. Impact sur la base de données, la configuration et le déploiement.
7. Actions de suivi.

Rédiger dans `project.reporting_language` du profil s'il est renseigné, sinon en français.

## Autorité
Les ADR approuvés du projet et les décisions humaines explicites priment sur les préférences génériques. Un contrôle
de sécurité ne peut être affaibli qu'avec une approbation humaine explicite et une exception de risque enregistrée
(`project/exceptions.yml`). Ne jamais déduire une approbation d'un silence.
