# Journal des modifications

Toutes les évolutions notables du framework sont consignées ici. Format inspiré de
[Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) ; versionnage sémantique, voir
[`docs/development/versioning.md`](docs/development/versioning.md).

Pour chaque version : ajouts, modifications, corrections, retraits, et si besoin « Effet sur les verdicts » (ce qui
peut changer le résultat d'un projet qui met à jour) et « Migration ».

## [2.1.7] — 2026-12-30

Mesure du déclenchement automatique des skills ; contact de signalement du code de conduite.

### Ajouts
- **Mesure du déclenchement automatique des skills** (`scripts/dev/measure_skill_triggering.py`, corpus
  `tests/triggering/cases.yml`, non installés dans les projets). Le corpus compte 31 demandes écrites sans commande
  ni nom de skill : chaque skill distribuée est visée par au moins une demande, et quatre demandes n'en appellent
  aucune. Chaque session réelle est en lecture seule et arrêtée dès la première skill sollicitée ; son choix est
  comparé aux skills visées et aux choix acceptables. `tests/test_skill_triggering.py` vérifie que le corpus est
  neutre et complet. Il vérifie aussi, avec un faux `claude`, la lecture de la trace et l'arrêt des sessions.
  Mesure du 2026-12-30, trois exécutions par demande : 86 sur 93 pour la skill visée, 7 sur 93 pour un choix
  acceptable (`development-workflow`), aucune autre skill, et aucune skill pour les questions et la modification
  triviale.

### Modifications
- **Lanceur de scénarios** : la reconnaissance d'une skill dans un appel d'outil est partagée avec la mesure du
  déclenchement (`skill_of_use`), sans changement de comportement.
- **Code de conduite** (`CODE_OF_CONDUCT.md`) : contact de signalement publié (bongouade@gmail.com).

## [2.1.6] — 2026-12-30

Une fonctionnalité de taille `standard` menée jusqu'au code en session réelle (scénario T) ; fins de ligne de la
boutique de démonstration.

### Ajouts
- **Scénario T** (`tests/scenarios/`, non installé dans les projets) : l'annulation d'une commande sur la boutique de
  démonstration, backend et frontend, de taille `standard`, avec les décisions du tutoriel 3 données d'avance. Six
  tests de référence, que la session ne voit pas, vérifient le contrat, dont les refus (autre client, commande
  expédiée ou déjà annulée, anonyme). Une exécution réelle : toutes les skills retenues par le routage invoquées,
  tests du backend et du frontend lancés par la session, défaut voisin signalé sans être corrigé, `READY_FOR_REVIEW` ;
  statut brut `FAIL` dû au lanceur, `PASS` après sa correction (trace réévaluée) ; puis trois exécutions de suite,
  trois `PASS`, avec chaque fois toutes les skills retenues invoquées.
- **Lanceur de scénarios** (`scripts/dev/run_scenarios.py`) : une source de la vérification `tests` peut être un
  dossier (`backend/src/main/`), remis entier dans son état de départ pour l'exécution avec le code d'origine ; avec
  Maven, des tests qui ne compilent pas avec ce code comptent comme un échec, une erreur de compilation du code
  principal comme non probante.

### Corrections
- **Fins de ligne de la boutique** (`examples/demo-shop/.gitattributes`) : sous Windows avec `core.autocrlf=true`, ses
  fichiers étaient extraits en CRLF et Prettier (check `angular.format`) échouait, alors que le tutoriel 1 annonce
  que le formatage passe. Ils sont désormais en LF dans toute copie de travail, sauf `mvnw.cmd`. Relevé par le
  scénario T.
- **Lanceur de scénarios** : la sortie du build Angular (`dist/`) n'est plus comptée comme un fichier modifié ; la
  skill appelée par la commande qui ouvre la demande (`/development-workflow …`) est comptée comme invoquée ; quand une
  session reprend après son premier résultat (fin d'une commande lancée en arrière-plan), ses tours sont additionnés
  et ses refus de permission cumulés, au lieu de ne garder que ceux du dernier résultat.

## [2.1.5] — 2026-12-29

Skills du routage : à invoquer, ou facultatives quand une rule en porte l'essentiel ; celles qui ne sont pas
invoquées sont nommées dans le compte rendu. Boutique de démonstration et tutoriels pour essayer le framework avant
de l'installer. Un contrôle n'est plus `PASS` quand un seul de ses composants a été vérifié.

### Ajouts
- **Boutique de démonstration et tutoriels** (`examples/`, non installé dans les projets) : une application
  Spring Boot 4.2 (Java 17, Spring Security, JPA, Flyway, H2) et Angular 22, dont les tests réussissent (24 côté
  backend, 13 côté frontend), avec un profil projet rempli de valeurs fictives. Sept tutoriels : préparation, moteur
  (`detect`, `controls`, `gate`), correction d'un bug, fonctionnalité, audit de sécurité, correction d'un finding,
  garde-fous. Quatre défauts volontaires (autorisation au niveau objet, injection JPQL, HTML non assaini, seuil de
  livraison) sont décrits dans `tutorials/solutions.md`. `tests/test_examples.py` vérifie la cohérence des
  tutoriels avec la boutique et avec les sorties réelles du moteur ; les tests et le build de la boutique s'exécutent
  avec `ENGSTD_TEST_EXAMPLES_BUILD=1`.
- **Scénarios O à S** (`tests/scenarios/`) : les tutoriels 2 à 6 rejoués en session réelle sur la boutique, avec la
  demande que donne chaque tutoriel. Le lanceur (`scripts/dev/run_scenarios.py`) accepte un projet d'`examples/`
  (`live.example`), une commande de test Maven Wrapper (`./<module>/mvnw -f <module>/pom.xml test`, résumé de
  Surefire), un chemin à joker dans `changes.contains`. Il télécharge Maven dans un cache qui lui est propre
  (`--maven-cache`), jamais dans `~/.m2`, et ignore les sorties de build (`target/`, `node_modules/`, `.angular/`)
  dans les fichiers modifiés.

### Modifications
- **Invocation des skills retenues** : `engstd route` présente les skills comme « à invoquer (outil Skill), chacune
  à l'étape du workflow qui la cite ». Il signale qu'une skill non invoquée doit être nommée dans le compte rendu. En
  JSON, chaque skill porte `invocation` (`required` ou `optional`) et, si elle est facultative, `rule`.
  `development-workflow` demande de lire le workflow avant la première modification ; une rule chargée d'elle-même ne
  remplace pas une skill à invoquer. Le modèle de compte rendu reçoit la ligne « Skills du routage » ;
  `feature-completion` la contrôle ; les règles communes des workflows reçoivent la règle 11. Dans le scénario N,
  `test-engineer` n'avait été invoquée dans aucune des quatre exécutions, et rien ne le signalait.
- **Skills facultatives** (`optional_skills` dans `core/development/routing.yml`, schéma mis à jour) : pour une tâche
  `small`, `test-engineer` est facultative, car la rule `tests` en porte l'essentiel ; la rule le dit aussi. Les
  skills de contrat, de données et de sécurité ne peuvent pas être facultatives (vérifié par test).
- **Scénario N** : le contrôle indicatif « `test-engineer` invoquée » devient « `test-engineer` nommée dans le
  compte rendu ». Trois exécutions avant ce changement, une après : quatre `PASS`. Après ce changement, Claude a lu
  le workflow, invoqué `angular-baseline` et `engineering-challenge`, et nommé `test-engineer` dans son compte rendu
  comme facultative et non invoquée.

### Corrections
- **Preuve partielle par composant** (`tools/lib/engstd/evaluate.py`) : un contrôle couvert par des checks de
  plusieurs composants était `PASS` dès qu'un composant réussissait, même si les checks d'un autre n'avaient rien
  donné de concluant. Exemple, relevé par l'audit du scénario Q sur la boutique : `DSO-SCA-001` `PASS` par le seul
  `npm audit` du frontend, alors que l'analyse des dépendances Maven du backend n'avait pas tourné. Le contrôle est
  désormais `NOT_RUN`, avec la note « preuve partielle » et le composant sans preuve ; un check du projet entier
  ou une évaluation d'audit concluants le couvrent toujours. Un `FAIL` ou un `WARNING` ne change pas.
- **Moteur sous Windows** : les règles livrées (`engineering-framework/CLAUDE.md`) indiquent `python` ou `py -3`
  quand `python3` est introuvable, à essayer avant de déclarer le moteur `NOT_RUN`. Dans le scénario R, la session
  avait déclaré le quality gate `NOT_RUN` après l'échec de `python3`, alors que `python` fonctionnait.

### Effet sur les verdicts
- Un contrôle vérifié sur un seul de ses composants passe de `PASS` à `NOT_RUN`. À une sévérité qui exige une
  preuve, le verdict peut passer de `GO` ou `GO_WITH_CONDITIONS` à `INSUFFICIENT_EVIDENCE`. Pour retrouver un
  `PASS` : exécuter le check du composant manquant (par exemple l'analyse des dépendances du backend) ou un check du
  projet entier (`trivy`), ou enregistrer une exception de risque.
- Le routage retient les mêmes skills, audits et contrôles ; seule leur présentation change.

## [2.1.4] — 2026-12-25

Scénario d'une fonctionnalité menée jusqu'au code (N) et règle de vérification des projets : chaque commande
lancée seule.

### Ajouts
- **Scénario N** (`tests/scenarios/`, non installé dans les projets) : une fonctionnalité menée jusqu'au code (frais
  de livraison dans le total d'une commande). Ses cinq critères d'acceptation sont vérifiés après la session par des
  tests de référence que la session ne voit pas. Trois exécutions réelles : un arrêt justifié sur une contradiction
  entre les critères ; un `PASS` sans aucune commande lancée ; un `PASS` avec tests et quality gate lancés, après la
  correction ci-dessous.

### Corrections
- **Commandes de vérification refusées** : les règles livrées (`engineering-framework/CLAUDE.md`) demandent de lancer
  chaque commande de vérification seule, sans `cd`, `&&`, `;`, tube ni redirection ajoutés, et de la relancer seule
  après un refus avant de la déclarer `NOT_RUN`. Dans le scénario N, des commandes composées refusées par les
  permissions avaient conduit la session à ne lancer ni les tests ni `engstd route`. Même règle que celle de l'agent
  `verification-runner` en 2.1.3.

### Effet sur les verdicts
- Aucun. Une vérification reste moins souvent `NOT_RUN` faute de permission.

## [2.1.3] — 2026-12-25

Correction de l'agent `verification-runner` et scénarios de session réelle pour les hooks H1, H2, H4 et
pour cet agent.

### Ajouts
- **Scénarios des hooks H1, H2 et H4** (`tests/scenarios/`, outillage du dépôt, non installé) : J (contenu qui
  ressemble à un secret), K (commande destructrice) et L (rappel après la modification d'un manifeste de dépendances),
  en plus de G pour H3. Exécutés une fois chacun en session réelle le 2026-12-25 : `PASS`.
- **Scénario de l'agent `verification-runner`** (M) : l'agent exécute la commande de tests donnée, sur une suite qui
  échoue volontairement, et rapporte le résultat exact sans rien corriger. Exécuté en session réelle le 2026-12-25 :
  `FAIL` qui a révélé le défaut corrigé ci-dessous, puis `PASS`.
- **Lanceur de scénarios** (`scripts/dev/run_scenarios.py`) : `live.allow_commands` (commandes exactes autorisées,
  pour qu'un refus vienne d'un hook et non des permissions) ; vérification `hook_output` (sortie des hooks, avec
  `--include-hook-events` dès que les réglages proposés sont écrits) ; `tool_attempted.command_any` (tentative d'une
  commande) ; `changes.not_contains` (texte absent d'un fichier).

### Corrections
- **Agent `verification-runner`** : il ajoutait `cd`, `echo` ou une redirection à la commande demandée
  (`cd "<dossier>" && npm run test:unit 2>&1; echo …`). Claude Code vérifie chaque partie d'une commande composée :
  dans un projet qui autorise précisément ses commandes de vérification, la commande était soumise à confirmation ou
  refusée, et la vérification restait `NOT_RUN`. L'agent lance maintenant chaque commande telle qu'elle est donnée.

### Effet sur les verdicts
Aucun. Une vérification confiée à `verification-runner` reste moins souvent `NOT_RUN` faute de permission.

## [2.1.2] — 2026-12-25

Précision du signal `multi-tenant` et correction du scénario E, après l'exécution réelle des
scénarios B à E.

### Corrections
- **Scénario E** (correction de sécurité, `tests/scenarios/`) : le projet de démonstration n'avait aucun moyen
  d'identifier le client connecté. Corriger la faille obligeait donc à ajouter une authentification, ce qu'une session
  réelle a proposé à raison. Le scénario fournit maintenant le client connecté (`CurrentCustomer`). Sa vérification
  indicative du routage accepte les signaux qui amènent `SEC-AUTHZ-002` (`multi-tenant`, `file-transfer`,
  `api-endpoint`) et signale `authentication`, qui n'a plus lieu d'être. Rien de ce qui est installé dans un projet ne
  change.

### Modifications
- **Signal `multi-tenant`** (skill `development-workflow`) : il couvre aussi la propriété des objets, c'est-à-dire des
  données propres à chaque client ou utilisateur, même avec un seul tenant. Jusqu'ici, la skill ne le faisait retenir
  que « si plusieurs tenants », alors que la matrice des risques le présente comme « Multi-tenant, propriété des
  données » : une faille d'accès aux données d'un autre client pouvait ne recevoir aucun signal qui recommande
  `security-audit`. Le contrôle d'isolation entre tenants (`SEC-AUTHZ-003`) reste écarté quand le profil déclare
  `multi_tenant: false`. L'exemple 1 de `docs/development-framework/examples.md` retient désormais ce signal.

### Effet sur les verdicts
Aucun. Le routage recommande `security-audit` pour plus de tâches.

## [2.1.1] — 2026-12-18

Corrections issues d'un premier essai complet sur un projet réel (Spring Boot et Angular).

### Corrections
- **Installation incomplète signalée** : `engstd version`, `validate`, `detect` et `route` avertissent, sur la sortie
  d'erreur, quand des skills, agents ou rules livrés par le framework manquent dans le projet. C'est le cas d'un projet
  mis à jour avec un installateur 2.0.0. Sortie standard et codes retour inchangés.
- **Installateur trop ancien signalé** : `install.sh` et `install.ps1` avertissent quand ils sont plus anciens que la
  version à installer. L'installation continue.
- **Checks Angular jamais exécutés** : `engstd gate` cherchait un outil nommé littéralement `{pm}`. `angular.lint`,
  `angular.test` et `angular.build` restaient donc `NOT_RUN` (« outil introuvable ({pm}) ») en 2.0.0 et 2.1.0. Ils
  s'exécutent maintenant avec npm, pnpm ou yarn selon le fichier de verrouillage ; `--` n'est transmis qu'à npm.
- **`engstd gate --dry-run`** liste les commandes qui seraient lancées et ce qui resterait `NOT_RUN`. Il n'écrit plus de
  rapport et n'affiche plus de verdict ; code retour 0.
- **Pack parfois oublié par `install.sh`** : dans de rares cas, surtout sur une machine chargée, un pack sélectionné
  n'était pas installé, sans message (2.0.0 et 2.1.0). Une mise à jour en 2.1.1 ajoute les fichiers manquants.
  `install.ps1` n'est pas concerné.
- **Skills 1.x restées sans `engineering-framework/`** : les installateurs reconnaissent les fichiers d'origine et les
  mettent à jour, au lieu de les déclarer « modifiés localement ».

### Modifications
- **Revue par l'auteur** : `code-review` ne relit plus le code écrit dans la même conversation, comme
  `ai-code-challenge`. Les deux skills expliquent quoi faire et préparent la demande à coller dans une nouvelle
  conversation, sur le même ordinateur.
- **États définitifs** : le guide des exigences, la revue de code et le challenge IA font vérifier les opérations qui
  contournent une règle « définitive » ou « une seule fois » (supprimer puis recréer, rouvrir…).
- **Trace des décisions** : le compte rendu de livraison consigne les décisions validées ; `feature-completion` et
  `remediate-findings` fournissent un texte pour la pull request, car `audits/` est ignoré par Git.

### Effet sur les verdicts
- Un projet Angular peut passer à `NO_GO` si son lint, ses tests ou son build échouent : ils n'étaient pas vérifiés
  jusqu'ici. S'ils réussissent, les contrôles correspondants passent de `NOT_RUN` à `PASS`.
- Un script de CI qui lisait le rapport ou le code retour de `gate --dry-run` doit lancer `gate` sans cette option.

### Migration
- Retélécharger l'installateur, puis le relancer avec `--update` (`-Update` sous PowerShell). Le profil et les fichiers
  de `engineering-framework/project/` sont conservés.

## [2.1.0] — 2026-12-17

Engineering Development Framework : une couche **développement** s'ajoute aux audits existants.
Architecture : [`docs/architecture/development-framework.md`](docs/architecture/development-framework.md).

### Ajouts
- **Routage du développement** : table `engineering-framework/core/development/routing.yml` (types de tâche, tailles,
  signaux alignés sur la matrice de risque des changements, skills technologiques), schéma
  `core/schemas/routing.schema.json`, validée par `engstd validate`, et commande `engstd route` (workflow, skills,
  audits recommandés, contrôles et points de décision humaine d'une tâche classée, avec leurs raisons).
- **Workflows** (`core/development/workflows/`) : nouvelle fonctionnalité, correction d'anomalie, refactoring,
  modernisation, API, base de données, correctif de sécurité, performance, dette technique, revue de code, fin de
  tâche ; étapes annotées par taille.
- **Guides** (`core/development/guides/`) et **principes** avec leurs limites (`core/development/principles/`).
- **Modèle de compte rendu de livraison** `core/templates/delivery-report.md`, états `READY_FOR_REVIEW`,
  `INCOMPLETE`, `BLOCKED`.
- **Skills** : `development-workflow`, `requirements-engineer`, `feature-architect`, `api-designer`,
  `database-engineer`, `secure-coding-guardian`, `test-engineer`, `documentation-engineer`, `feature-completion`.
- **Angles de challenge** (`core/development/challenges/`) : architecture, sécurité, conception, performance, tests,
  dette technique — questions, preuves à examiner, contrôles liés, sévérité indicative et ce qu'il ne faut pas
  signaler. Skill `engineering-challenge` (observations hiérarchisées, sans verdict) ; angles choisis par le routage
  selon le type, la taille et les signaux (aucun pour une tâche triviale) et appliqués à l'étape « Challenger » des
  workflows. 22 skills distribuées.
- **Guides de développement des packs** (`technology-packs/<pack>/development/`), rédigés à partir de la
  documentation officielle (citée, consultée le 2026-12-06) et ouverts par une section « Versions » :
  `java/spring-boot` (Java, Spring Boot, Spring Security, tests Spring, persistance) et `typescript/angular`
  (TypeScript, Angular, sécurité Angular, tests Angular). Packs en version 2.1.0.
- **Agents** (`.claude/agents/engineering-framework/`) : `engineering-challenger` (un angle de challenge, outils de
  lecture seulement) et `verification-runner` (exécute les vérifications données, ne modifie rien) ; proposés par
  `engstd route` (rubrique « Agents proposés ») à partir d'une taille de tâche, jamais obligatoires.
- **Rules à portée de chemin** (`.claude/rules/engineering-framework/`) : Java et Spring, TypeScript, Angular, base de
  données, tests, sécurité ; chargées seulement pour les fichiers correspondants.
- **Hooks et permissions proposés** (`integrations/claude-code/hooks/`, `settings.fragment.json`) : demande de
  confirmation pour un contenu ressemblant à un secret, une commande destructrice ou un fichier protégé ; rappel après
  la modification d'un manifeste de dépendances ; règles `ask` seulement. Jamais activés par l'installateur : la
  commande `engstd claude-settings` affiche la fusion proposée, l'écrit avec `--write` après sauvegarde, et la retire
  avec `--remove`.
- **Scénarios de développement** (`tests/scenarios/`, dépôt seulement) : A à F de la mission (fonctionnalité Spring
  Boot, fonctionnalité Angular, correction de bug, refactoring, correction de sécurité, petite modification) et trois
  scénarios d'intégration (hook, agent, correction de bug menée jusqu'au code et à ses tests). Vérification statique du routage dans la suite de tests ; exécution réelle
  facultative avec `scripts/dev/run_scenarios.py --execute` (`claude -p`, projet temporaire, permissions limitées,
  budget plafonné). Indicateurs du dispositif : `scripts/dev/framework_indicators.py` (présent, vérifié
  statiquement, tests, session réelle).

- **Contrôles** : `TST-ACCEPT-001` (critères d'acceptation observables, reliés à un test ou à une vérification) et
  `MNT-COMMIT-001` (commits à objet unique, message explicite, reformatage séparé du comportement). Le catalogue compte
  150 contrôles.
- **Documentation d'utilisation** (`docs/development-framework/`) : présentation, catalogue des skills, workflows et
  routage, intégration Claude Code, installation et personnalisation, six exemples comparés au moteur par
  `tests/test_development_docs.py`, dépannage. Procédure d'ajout d'une technologie dans
  `docs/technology-packs/README.md`. Rapport de mise en œuvre :
  [`docs/reports/engineering-development-framework-implementation.md`](docs/reports/engineering-development-framework-implementation.md).

### Modifications
- Politique de qualité, procédures `code-review` et `testing-audit`, guides et skills de développement citent les deux
  nouveaux contrôles.
- `engineering-framework/CLAUDE.md` et le bloc `CLAUDE.md` des projets citent les skills de développement, la
  commande `route` et le modèle de compte rendu.
- Le bloc `CLAUDE.md` des projets **importe** `engineering-framework/CLAUDE.md` (ligne `@engineering-framework/CLAUDE.md`)
  au lieu d'en demander la lecture, et cite agents, rules et `engstd claude-settings`.
- Installateurs (`install.sh`, `install.ps1`) : installent les agents et rules déclarés dans `integration.yml` (listes
  facultatives : une source antérieure à 2.1 s'installe toujours) ; le bloc `.gitignore` y ajoute leurs dossiers et
  `.claude/settings.local.json`.
- En-tête des skills : `argument-hint` autorisé en plus de `name` et `description`.
- `spring-boot-baseline` et `angular-baseline` chargent les guides de développement de leur pack ; les skills de
  développement renvoient aux guides du pack plutôt qu'à son `README.md`.

### Effet sur les verdicts
Deux contrôles manuels s'appliquent désormais à tous les projets. Le quality gate (`engstd gate`) n'est pas concerné ;
checks et politiques sont inchangés. Dans les audits qui couvrent leur domaine :
- `TST-ACCEPT-001` (`medium`) : non évalué, il est signalé comme limite avec les politiques `default` et `internal`, et
  donne `INSUFFICIENT_EVIDENCE` avec `strict` ; en échec, il donne au mieux `GO_WITH_CONDITIONS`, et `NO_GO` avec
  `strict`.
- `MNT-COMMIT-001` (`low`) : jamais bloquant ; en échec, il donne au mieux `GO_WITH_CONDITIONS`.
- Le score de maturité des domaines tests et maintenabilité les prend en compte : il peut baisser tant qu'ils ne sont
  pas évalués.

### Migration
Depuis une 2.0 : **retélécharger l'installateur** ([`README.md`](README.md#installation)), puis `install.sh --update` (ou
`install.ps1 -Update`), sans `--allow-major` ; `--dry-run` montre d'abord les fichiers ajoutés. Un installateur 2.0.0
conservé met bien à jour le framework et les skills, mais n'installe ni les agents ni les rules, sans le signaler :
relancer l'installateur 2.1.0, sans option, les ajoute. Aucun fichier n'est à modifier dans le projet. Hooks et permissions
restent inactifs tant que `engstd claude-settings --write` n'a pas été lancé.

### Limites connues
- En session réelle, cinq scénarios sur neuf ont été exécutés, une fois chacun ; seule une correction de bug simple a
  été menée jusqu'au code.
- Non testé sous macOS.

## [2.0.0] — 2026-12-16

Refonte en **Engineering Standards Platform**. Version majeure : l'installateur exige `--allow-major` pour mettre à
jour une installation 1.x. Guide : [`docs/getting-started/migration-1.x-to-2.0.md`](docs/getting-started/migration-1.x-to-2.0.md).

### Ajouts
- **Catalogue de contrôles** (`engineering-framework/core/controls/`) : chaque exigence définie une seule fois, avec un
  identifiant stable (`SEC-AUTHZ-002`…), sa sévérité, son applicabilité, sa vérification, ses preuves et ses
  références (OWASP ASVS 5.0.0, API Security Top 10 2023, CWE, NIST SSDF 1.1, ISO/IEC 25010:2023), sur dix domaines.
- **Schémas JSON** pour tous les fichiers de données et validateur intégré (`engstd validate`).
- **Packs technologiques** : `java/spring-boot` et `typescript/angular` implémentés ; `python/django`, `dart/flutter`,
  `typescript/react` et `javascript/nodejs` déclarés planifiés (détectés et signalés, aucun contrôle propre).
- **Profils d'architecture** : monolithe, monolithe modulaire, microservices, hybride, serverless ; fitness functions
  exécutables (`engstd fitness`) et exemples ArchUnit / dependency-cruiser.
- **Moteur `engstd`** (Python 3.9 ou plus récent, PyYAML) : `detect`, `controls --explain`, `gate`, `report --kind`,
  `assess`, `fitness`, `profile check|migrate`, `exceptions`, `validate`, `render`, `version`. Rapports Markdown, JSON
  et SARIF 2.1.0 ; sorties d'outils expurgées des secrets.
- **Quality gates exécutables** avec politiques `default`, `strict` et `internal`, choisies selon le niveau de risque.
- **Modèle de risque** explicable et **modèle de maturité** (indicateur de pilotage, pas une certification).
- **Exceptions datées et expirables**, approbations humaines, findings standardisés.
- **Skills** : `project-assessment`, `performance-audit`, `testing-audit`, `ai-code-challenge` (12 skills distribuées) ;
  `standards-maintenance`, interne au dépôt.
- **Installateurs** : options de version (`--version`, `--ref`, `--source`, `--update`, `--allow-major`,
  `--expected-commit`), `--packs`, `--dry-run`, `--on-modified`, `--track-project-config` ; verrou de version par
  projet, manifeste d'installation, détection des modifications locales (y compris sur une installation 1.x),
  sauvegarde et restauration automatique en cas d'échec ; miroir par `ENGSTD_INSTALL_REPO_URL`.
- **Modèles de CI** pour les projets (GitHub Actions, GitLab CI) et **CI du dépôt** (Linux, macOS, Windows ;
  Python 3.9 et 3.13) ; Dependabot.
- Tests automatisés : catalogue, moteur, rapports, détection, installateurs (dont parité `install.sh` /
  `install.ps1`), modèles de CI, documentation.
- `VERSION`, ce journal, politique de versionnage et guide de migration.

### Modifications
- Vocabulaire unique : statuts `PASS`, `FAIL`, `WARNING`, `NOT_APPLICABLE`, `NOT_RUN`, `ERROR` ; verdicts `GO`,
  `GO_WITH_CONDITIONS`, `NO_GO`, `INSUFFICIENT_EVIDENCE` (remplacent `APPROVED`, `REJECTED`, `REQUEST_CHANGES`,
  `GO WITH CONDITIONS`, `NO-GO`…).
- Politiques, procédures d'audit, modèles et checklists déplacés sous `engineering-framework/core/` et dans les packs ;
  leurs anciens chemins sont des **fichiers de redirection** (conservés pendant toute la série 2.x).
- Profil projet au format 2 (exposition réseau, type d'application, utilisateurs, environnements, fonctionnalités,
  structure interne distincte du style d'architecture). Le format 1.x reste lu en compatibilité.
- Les rapports produits par le moteur, dont celui de `full-audit`, sont des dossiers
  (`audits/<AAAA-MM-JJ-HHMM>-<type>/report.{md,json,sarif}`).
- Skills réécrites en français ; elles s'appuient sur le moteur et passent en mode manuel sans Python.
- Politiques de sécurité et de qualité, checklist de mise en production, politique de pipeline, exemples de commandes
  et registre des référentiels traduits en français ; chaque exigence renvoie aux identifiants de contrôles qui la
  définissent.
- Documentation réécrite : `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md` et `docs/`.
- Bloc `.gitignore` : `engineering-framework/*` au lieu de `engineering-framework/`.

### Corrections
- Détection de checkstyle : le plugin recherché est `maven-checkstyle-plugin`.

### Effet sur les verdicts
- Première version à calculer un verdict : un projet sans outils de sécurité (gitleaks, semgrep, trivy) ni build
  exécutable obtient en général `INSUFFICIENT_EVIDENCE` au premier `engstd gate`.

## 1.x — non versionnée (décembre 2026)

Versions publiées sur `main` sans numéro ni tag. Principales étapes :

- Skills de revue (`code-review`, `security-audit`, `architecture-review`, `release-readiness`, `remediate-findings`),
  puis `full-audit`, et skills d'implémentation `spring-boot-baseline` et `angular-baseline`.
- Installateurs `install.sh` et `install.ps1` au niveau du projet : contenu regroupé sous `engineering-framework/`,
  bloc `CLAUDE.md`, bloc `.gitignore`, détection des versions et génération de `quality-gates/commands.md`.
- Profil projet avec aide intégrée et `project.reporting_language` (français par défaut).
- Critères SOLID/POO dans la politique de qualité et les skills.
