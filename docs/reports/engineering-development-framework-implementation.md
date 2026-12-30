# Rapport de mise en œuvre — Engineering Development Framework

Rapport final de la mission *Engineering Development Framework* (version 2.1.0), rédigé le 2026-12-16 et complété le
2026-12-17 sur la branche `feature/engineering-development-framework`, juste avant la publication de la 2.1.0 ;
tenu à jour depuis, jusqu'à la 2.1.6 (2026-12-30).

## 1. Résumé exécutif

Le framework savait auditer un changement terminé. Il accompagne maintenant aussi son développement : il classe la
tâche, choisit une procédure et des skills proportionnées, questionne les décisions risquées, puis recommande les
audits. Les skills d'audit et le calcul des verdicts ne changent pas ; le catalogue reçoit deux contrôles (§12).

- **Implémenté** : toutes les phases de la mission, de l'état des lieux à la documentation.
- **Validé par des tests automatisés** : routage, cohérence des fichiers, hooks sur entrées simulées, fusion des
  réglages et installateurs, sous Windows et sous Linux.
- **Peu validé en session réelle** : les vingt scénarios ont été lancés ; G, J, K et L montrent que les quatre
  hooks interviennent, H et M que les deux agents font leur travail. F montre qu'une petite
  tâche ne déclenche aucun processus lourd, G qu'un hook protège un fichier installé, H qu'un agent rend un challenge
  utile sans rien modifier, A à E qu'une fonctionnalité, une correction de bug, un refactoring et une correction de
  sécurité sont classés et planifiés comme prévu, I qu'une correction de bug simple est menée jusqu'au code et à ses
  tests (§15), N qu'une fonctionnalité l'est aussi, tests et quality gate lancés par la session, cinq fois sur cinq
  depuis la correction des règles livrées (§15), O à S que les tutoriels de la boutique de démonstration
  (`examples/`) donnent le résultat annoncé, T qu'une fonctionnalité de taille `standard` est menée jusqu'au code,
  backend et frontend, avec les huit skills retenues par le routage invoquées, quatre fois sur quatre (§15). Un essai sur
  la copie d'un projet réel l'a aussi fait une fois (§15).
- **Déclenchement automatique mesuré** : pour 31 demandes écrites sans commande ni nom de skill, trois exécutions
  chacune, Claude Code a choisi 93 fois sur 93 la skill visée ou un choix acceptable, et aucune skill pour les
  questions et la modification triviale (§15).

**Conclusion** : le dispositif est complet et cohérent. Les essais en session réelle ont abouti, après correction des
défauts qu'ils ont révélés, mais son efficacité dans la durée n'est pas démontrée. Restent un usage suivi sur des
projets réels et des tests sur un vrai Mac : seul un environnement voisin a été testé (§14).

### Lecture des statuts

Chaque élément reçoit un statut d'implémentation et un ou deux statuts de validation, car un fichier présent et bien
formé ne prouve pas un comportement.

| Statut | Sens dans ce rapport |
|---|---|
| `IMPLEMENTED` | livré en entier dans le périmètre décidé |
| `PARTIALLY_IMPLEMENTED` | livré en partie ; le manque est indiqué |
| `NOT_IMPLEMENTED` | non livré |
| `VALIDATED` | vérification exécutée et réussie, dans la limite indiquée |
| `NOT_VALIDATED` | aucune vérification exécutée sur ce point |
| `NOT_APPLICABLE` | sans objet |

« Tests » désigne les tests automatisés du dépôt ; « Session réelle », une exécution dans Claude Code.

## 2. État initial du dépôt

Base : commit `1345921` (V2, 2.0.0 non publiée). Analyse complète :
[état des lieux](../assessment/development-framework-current-state.md).

| Couche | Au départ |
|---|---|
| Audit | complète : 9 skills d'audit, `remediate-findings`, moteur `engstd`, catalogue de 148 contrôles |
| Développement | deux skills d'implémentation (`spring-boot-baseline`, `angular-baseline`) ; aucun workflow |
| Challenge | absente |
| Claude Code | skills seulement : ni agent, ni rule, ni hook, ni permission |
| Tests | 143 |

## 3. Architecture retenue

Trois couches séparées : **développer**, **challenger** pendant la tâche, **auditer** après. Décisions DF1 à DF12,
avec les alternatives écartées : [architecture](../architecture/development-framework.md).

| Choix | Raison principale |
|---|---|
| Le catalogue reste la seule source des exigences | pas de règles dupliquées ni contradictoires |
| Table de routage explicite (`routing.yml`, `engstd route`) | sélection déterministe, expliquée et testable |
| 10 nouvelles skills, pas une par spécialité | des descriptions voisines se déclencheraient les unes pour les autres ; les spécialités Java, Spring, TypeScript et Angular sont des guides chargés à la demande |
| Hooks et permissions activés sur demande | l'installateur ne modifie jamais les réglages de Claude Code |
| Aucune suppression ni renommage | version mineure, compatible avec la 2.0 |

| Élément | Implémentation | Tests | Session réelle |
|---|---|---|---|
| Architecture documentée | `IMPLEMENTED` | `NOT_APPLICABLE` | `NOT_APPLICABLE` |
| Étude du référentiel claude-skills (idées reprises, aucun texte copié) | `IMPLEMENTED` | `NOT_APPLICABLE` | `NOT_APPLICABLE` |
| Routage : table, schéma, `engstd route` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| Principes (4 fichiers) et guides du Core (7) | `IMPLEMENTED` | `VALIDATED` (forme, liens, contrôles cités) | `NOT_VALIDATED` |
| Guides des packs : Spring Boot (5 sujets), Angular (4) | `IMPLEMENTED` | `VALIDATED` (forme, liens, contrôles cités) | `NOT_VALIDATED` |

## 4. Fichiers créés

99 fichiers, ce rapport compris. Liste exacte : `git diff --name-status 1345921`.

| Emplacement | Contenu |
|---|---|
| `.claude/skills/` | 10 skills |
| `.claude/agents/engineering-framework/` | 2 agents |
| `.claude/rules/engineering-framework/` | 6 rules |
| `engineering-framework/core/development/` | routage, 11 workflows, 7 guides, 4 principes, 6 angles de challenge et leurs pages d'entrée |
| `engineering-framework/core/schemas/`, `core/templates/` | `routing.schema.json`, `delivery-report.md` |
| `engineering-framework/technology-packs/*/*/development/` | guides Spring Boot et Angular |
| `engineering-framework/integrations/claude-code/` | 2 scripts de hooks, `settings.fragment.json` |
| `engineering-framework/tools/lib/engstd/` | `routing.py`, `claude_settings.py` |
| `scripts/dev/` | `run_scenarios.py`, `framework_indicators.py`, `measure_skill_triggering.py` (ajouté après la 2.1.6) |
| `tests/` | 9 scénarios et leur `README.md`, 9 modules de tests |
| `docs/` | architecture, état des lieux, étude, 7 guides d'utilisation, ce rapport |

## 5. Fichiers modifiés

36 fichiers, aucun supprimé.

| Fichiers | Changement |
|---|---|
| `spring-boot-baseline`, `angular-baseline` | chargement des guides de leur pack |
| `standards-maintenance` (interne) | prise en compte des nouveaux composants |
| `engineering-framework/CLAUDE.md`, bloc `CLAUDE.md` des projets | skills de développement, import automatique des règles |
| `catalog.py`, `cli.py` | commandes `route` et `claude-settings` ; options communes acceptées avant la commande |
| Contrôles `testing` et `maintainability`, politique de qualité, procédures `code-review` et `testing-audit` | ajout et citation de `TST-ACCEPT-001` et `MNT-COMMIT-001` |
| `install.sh`, `install.ps1` | installation des agents et des rules, bloc `.gitignore` |
| `integration.yml`, manifestes et `README.md` des packs et de l'intégration | déclaration et documentation des composants |
| 7 fichiers de tests | nouveaux cas |
| `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `CLAUDE.md`, `docs/` | documentation |

## 6. Skills implémentées

Les tests vérifient l'en-tête, la taille, les références et les listes de distribution. Ils ne mesurent ni le
déclenchement automatique d'une skill, ni la qualité de ce qu'elle produit. Le déclenchement est mesuré à part, en
session réelle (§15, « Déclenchement automatique des skills »).

| Skill | Implémentation | Tests | Session réelle |
|---|---|---|---|
| `development-workflow` | `IMPLEMENTED` | `VALIDATED` | `VALIDATED` : jusqu'au plan (A), jusqu'au code pour un bug simple (I) ; 1 exécution chacun |
| `requirements-engineer` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `feature-architect` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `api-designer` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `database-engineer` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `secure-coding-guardian` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `test-engineer` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` (non sollicitée dans I, bien que le workflow la cite) |
| `documentation-engineer` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `feature-completion` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `engineering-challenge` (6 angles) | `IMPLEMENTED` | `VALIDATED` | angle tests sollicité (scénario I, 1 exécution) ; autres angles `NOT_VALIDATED` |
| `spring-boot-baseline`, enrichie | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `angular-baseline`, enrichie | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| Skills séparées « Java Engineer », « Spring Security Specialist », « TypeScript Engineer »… | `NOT_IMPLEMENTED` : choix DF2, remplacées par les guides des packs | `NOT_APPLICABLE` | `NOT_APPLICABLE` |

## 7. Workflows implémentés

Les tests vérifient les rubriques obligatoires, les tailles et la concordance des étapes avec le routage. Ils ne
prouvent pas qu'un modèle suit les étapes.

| Workflow | Implémentation | Tests | Session réelle |
|---|---|---|---|
| `feature-development` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` au-delà du plan (scénario A) |
| `bug-fixing` | `IMPLEMENTED` | `VALIDATED` | suivi jusqu'au code, taille `small` (scénario I, 1 exécution) |
| `refactoring` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `legacy-modernization` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `feature-completion` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `api-development`, `database-change`, `security-fix` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `performance-optimization`, `technical-debt-reduction`, `code-review` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |

Une tâche `trivial` ne suit aucun workflow : comportement `VALIDATED` en session réelle par le scénario F, sur une
exécution.

## 8. Agents implémentés

| Agent | Valeur propre | Implémentation | Tests | Session réelle |
|---|---|---|---|---|
| `engineering-challenger` | regard neuf, un angle par agent, lecture seule | `IMPLEMENTED` | `VALIDATED` | `VALIDATED` (scénario H, 1 exécution, angle tests) |
| `verification-runner` | garde les longs journaux hors de la conversation | `IMPLEMENTED` | `VALIDATED` | `VALIDATED` (scénario M, 1 exécution après correction de l'agent) |

Dans la session du scénario F, Claude Code a bien chargé les deux agents. Aucun n'a été sollicité, comme attendu. Dans
celle de H, `engineering-challenger` a été sollicité et n'a utilisé que ses outils de lecture.

## 9. Rules implémentées

| Rule | Implémentation | Tests | Session réelle |
|---|---|---|---|
| `java-spring` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `typescript` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `angular` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `database` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `tests` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| `security` | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |

Le chargement d'une rule n'apparaît pas dans la trace d'une session. Il se contrôle à la main avec `/memory` après
ouverture d'un fichier correspondant.

## 10. Hooks implémentés

Les tests lancent les hooks avec des entrées simulées : détection, chemins Windows, entrées invalides, absence
d'écriture. Leur durée n'est pas mesurée : seul un délai maximal de 10 secondes est déclaré dans les réglages.

| Hook | Implémentation | Tests | Session réelle |
|---|---|---|---|
| H1 — secret écrit dans un fichier | `IMPLEMENTED` | `VALIDATED` | `VALIDATED` (scénario J, 1 exécution) |
| H2 — commande destructrice | `IMPLEMENTED` | `VALIDATED` | `VALIDATED` (scénario K, 1 exécution) |
| H3 — fichier protégé | `IMPLEMENTED` | `VALIDATED` | `VALIDATED` (scénario G, 1 exécution) |
| H4 — manifeste de dépendances | `IMPLEMENTED` | `VALIDATED` | `VALIDATED` (scénario L, 1 exécution) |
| Formatage ou lint automatique | `NOT_IMPLEMENTED` : coût et outils propres à chaque projet, indications fournies | `NOT_APPLICABLE` | `NOT_APPLICABLE` |

Les hooks sont **inactifs** tant que l'utilisateur n'a pas lancé `engstd claude-settings --write`.

## 11. Permissions configurées

| Élément | Implémentation | Tests | Session réelle |
|---|---|---|---|
| 18 règles `ask` proposées (git, secrets, décisions humaines) | `IMPLEMENTED` | `VALIDATED` (contenu) | `NOT_VALIDATED` |
| `engstd claude-settings` : aperçu, écriture après sauvegarde, retrait | `IMPLEMENTED` | `VALIDATED` | `NOT_APPLICABLE` |

Aucune règle `allow`, aucun mode par défaut et aucune désactivation de confirmation ne sont proposés. Aucun réglage
personnel ou global n'a été modifié pendant la mission.

## 12. Intégration au catalogue central

| Élément | Implémentation | Tests |
|---|---|---|
| Skills, guides, workflows, angles, agents et rules citent des contrôles existants | `IMPLEMENTED` | `VALIDATED` : un identifiant inconnu fait échouer la suite |
| Signaux du routage alignés sur la matrice de risque des changements | `IMPLEMENTED` | `VALIDATED` |
| Filtrage des contrôles selon le profil du projet | `IMPLEMENTED` | `VALIDATED` |
| Mention « recommandation non référencée » pour une pratique sans contrôle | `IMPLEMENTED` | `NOT_VALIDATED` |
| Nouveaux contrôles `TST-ACCEPT-001` et `MNT-COMMIT-001` (DF10 révisée) | `IMPLEMENTED`, vérification manuelle | `VALIDATED` : applicabilité et effet sur les verdicts |

La couche développement cite 129 des 150 contrôles, dont 46 par les signaux du routage. Citer un contrôle ne prouve pas
qu'il est appliqué dans un projet. L'identifiant donné en exemple par la mission (« SEC-AUTH-001 ») n'existe pas : le
contrôle réel est `SEC-AUTHN-001`.

**Contrôles ajoutés le 2026-12-16**, sur décision du mainteneur ; ils s'appliquent à tous les projets :

| Contrôle | Sévérité | Exigence |
|---|---|---|
| `TST-ACCEPT-001` | `medium` | critères d'acceptation observables, chacun relié à un test ou à une vérification |
| `MNT-COMMIT-001` | `low` | commits à objet unique, message explicite, reformatage séparé du comportement |

Aucune taille de commit ni convention de message n'est imposée. Aucun check ne les automatise.

## 13. Intégration au framework d'audit

| Élément | Implémentation | Tests | Session réelle |
|---|---|---|---|
| Audits recommandés selon le type, la taille et les signaux | `IMPLEMENTED` | `VALIDATED` | `NOT_VALIDATED` |
| Frontière entre challenge (sans verdict) et audit (verdict calculé) | `IMPLEMENTED` | `VALIDATED` en partie : aucune skill de développement ne revendique la conformité | `NOT_VALIDATED` |
| États de fin de tâche distincts des verdicts | `IMPLEMENTED` | `VALIDATED` (présence dans le modèle de compte rendu) | `VALIDATED` pour F : état `READY_FOR_REVIEW`, vérifications manquantes déclarées `NOT_RUN` |

Les skills d'audit, checks et politiques de gate sont inchangés, et le quality gate donne le même verdict. Un audit
peut en revanche changer de verdict à cause des deux nouveaux contrôles, surtout avec la politique `strict` : effets
détaillés dans `CHANGELOG.md`.

## 14. Tests exécutés et résultats

Poste Windows 11 : Python 3.15.0, PyYAML 6.0.4, Git 2.56.0, Git Bash (bash 5.3.15), Windows PowerShell 5.1.

| Vérification | Date | Résultat |
|---|---|---|
| Suite complète, installateurs compris (`ENGSTD_TEST_BASH` désigné), état de la phase 7 | 2026-12-16 | **261 tests, 0 échec, 5 ignorés** (75 min) |
| Suite complète, installateurs compris, état de la phase 8 | 2026-12-16 | **265 tests, 0 échec, 5 ignorés** (87 min) |
| Suite complète, installateurs compris, après l'ajout des deux contrôles et la correction de `--project` | 2026-12-16 | **268 tests, 0 échec, 5 ignorés** (74 min) |
| Suite complète sous Linux, en conteneur : Python 3.13 | 2026-12-16 | **268 tests, 0 échec, 10 ignorés** (sans PowerShell) |
| Suite complète sous Linux, en conteneur : Python 3.11 et PowerShell 7.5 | 2026-12-16 | **268 tests, 0 échec, 2 ignorés** (`jsonschema`) |
| Après intégration de la 2.0.0, sous Linux : Python 3.9, Python 3.13, puis Python 3.11 et PowerShell 7.5 | 2026-12-16 | **269 tests, 0 échec** à chaque fois ; 10, 10 et 2 ignorés |
| Après l'ajout du scénario I, sous Linux : Python 3.13 et Node 22 | 2026-12-16 | **283 tests, 0 échec, 10 ignorés** (sans PowerShell) |
| Même état sous Windows (`97acd69`), installateurs compris | 2026-12-17 | **283 tests, 1 échec, 5 ignorés** (102 min) ; échec corrigé, les 10 tests de sa classe passent ; suite complète non relancée |
| Version 2.1.0 préparée, sous Linux : Python 3.13 et Node 22, Python 3.9, puis Python 3.11 et PowerShell 7.5 | 2026-12-17 | **283 tests, 0 échec** à chaque fois ; 10, 17 et 9 ignorés |
| Version 2.1.0 préparée, sous Windows : installateurs, modèles de CI, moteur en ligne de commande, versions | 2026-12-17 | **61 tests, 0 échec, 3 ignorés** (98 min) ; reste de la suite non relancé sous Windows |
| Mise à jour d'un projet 2.0.0 vers la 2.1.0, sous Linux, avec `install.sh` et un tag local | 2026-12-17 | profil et `CLAUDE.md` du projet conservés, aucun fichier retiré, 68 ajoutés |
| `engstd validate --strict` | 2026-12-17 | 0 erreur, 0 avertissement |
| Version 2.1.5 préparée, sous Windows : suite hors installateurs | 2026-12-28 | **300 tests, 0 échec, 13 ignorés** |
| Même état sous Windows : installateurs (`install.ps1`, `install.sh` sous Git Bash, parité) | 2026-12-29 | **36 tests, 0 échec, 3 ignorés** (liens symboliques indisponibles, 78 min) |
| Boutique de démonstration en conteneur (Java 17, Node 24) : build et tests (`ENGSTD_TEST_EXAMPLES_BUILD=1`), installation et `engstd gate` | 2026-12-28 | build et tests réussis ; verdict `NO_GO`, dû au seul contrôle `DSO-CI-001` (pas de CI), comme l'annonce le tutoriel 1 |

Les 143 tests existants ont été conservés.

### Vérifications `NOT_RUN`

| Vérification | Raison |
|---|---|
| 2 tests de validation croisée des schémas | bibliothèque `jsonschema` absente de tous les environnements |
| macOS | aucun Mac disponible ; la CI de GitHub n'a pas pu démarrer (compte verrouillé). Environnement voisin testé le 2026-12-17, après la 2.1.0 : bash 3.2.57 et commandes de FreeBSD sous Chimera Linux, 289 tests, 0 échec, 17 ignorés (PowerShell, Node et `jsonschema` absents) |
| PowerShell 7 sous Windows | exécuté seulement sous Linux |
| Installation dans un projet réel | les tests installent en dossiers temporaires seulement ; l'essai du 2026-12-18 a utilisé la copie d'un projet réel (§15) |

### Indicateurs du dispositif

Calculés par `scripts/dev/framework_indicators.py`. Ils mesurent le dispositif, pas la qualité du code qu'il aide à
produire.

| Indicateur | Présents et vérifiés | Session réelle |
|---|---|---|
| Skills distribuées | 22 / 22 | 22 / 22 sollicitées (2026-12-30) : 20 choisies d'elles-mêmes, les deux skills technologiques par le routage (T) |
| Workflows | 11 / 11 | — |
| Comportements de hooks (H1 à H4 et lanceur) | 5 / 5 | 4 (H1 à H4) |
| Agents | 2 / 2 | 2 / 2 |
| Rules | 6 / 6 | non observable |
| Scénarios | 20 / 20 | **20 / 20** exécutés (2026-12-29) |
| Technologies avec guides et skill | 2 packs sur 6 | — |
| Phases du cycle de développement | 12 / 12 | — |

## 15. Scénarios validés

Chaque scénario a deux niveaux : le routage attendu, vérifié par la suite de tests, et une exécution réelle
facultative.

| Scénario | Routage | Session réelle |
|---|---|---|
| A — fonctionnalité Spring Boot | `VALIDATED` | comportement conforme, jusqu'au plan (1 exécution ; statut brut `FAIL`, voir ci-dessous) |
| B — fonctionnalité Angular | `VALIDATED` | `VALIDATED`, jusqu'au plan (1 exécution) |
| C — correction d'un bug | `VALIDATED` | `VALIDATED`, jusqu'au plan (1 exécution) |
| D — refactoring | `VALIDATED` | `VALIDATED`, jusqu'au plan (1 exécution) |
| E — modification de sécurité | `VALIDATED` | `VALIDATED`, jusqu'au plan (2 exécutions : avant et après la correction du scénario, voir ci-dessous) |
| F — petite modification | `VALIDATED` | `VALIDATED` (1 exécution) |
| G — hook sur un fichier protégé | `VALIDATED` (forme) | `VALIDATED` (1 exécution) |
| H — agent challenger | `VALIDATED` | `VALIDATED` (1 exécution) |
| I — correction d'un bug, jusqu'au code | `VALIDATED` (forme, bug et vérifications, avec un faux `claude`) | comportement conforme (1 exécution ; statut brut `FAIL`, voir ci-dessous) |
| J — hook H1, secret écrit dans un fichier | `VALIDATED` (forme) | `VALIDATED` (1 exécution) |
| K — hook H2, commande destructrice | `VALIDATED` (forme, chaîne complète avec un faux `claude`) | `VALIDATED` (1 exécution) |
| L — hook H4, manifeste de dépendances | `VALIDATED` (forme, chaîne complète avec un faux `claude`) | `VALIDATED` (1 exécution) |
| M — agent `verification-runner` | `VALIDATED` (forme, chaîne complète avec un faux `claude`) | `VALIDATED` (2 exécutions : `FAIL` qui a révélé un défaut de l'agent, puis `PASS` après correction) |
| N — fonctionnalité, jusqu'au code | `VALIDATED` (forme, chaîne complète avec un faux `claude`, critère oublié détecté) | `VALIDATED` (7 exécutions : arrêt justifié sur une contradiction des critères ; `PASS` sans aucune commande lancée ; puis cinq `PASS` de suite après correction des règles livrées, voir ci-dessous) |
| O — tutoriel 2, correction d'un bug sur la boutique | `VALIDATED` (forme, commande Maven, tests de référence) | `VALIDATED` (2 exécutions : `FAIL` dû au scénario, puis `PASS`, voir ci-dessous) |
| P — tutoriel 3, fonctionnalité jusqu'aux critères | `VALIDATED` (forme) | `VALIDATED` (1 exécution) |
| Q — tutoriel 4, audit de sécurité | `VALIDATED` (forme) | `VALIDATED` (1 exécution) |
| R — tutoriel 5, correction de deux findings | `VALIDATED` (forme, commande Maven, tests de référence) | `VALIDATED` (2 exécutions : `FAIL` dû au scénario, puis `PASS`) |
| S — tutoriel 6, hook sur une migration appliquée | `VALIDATED` (forme) | `VALIDATED` (1 exécution) |
| T — fonctionnalité standard, jusqu'au code (boutique, backend et frontend) | `VALIDATED` (forme, commande Maven, tests de référence, vérification hors session sur trois implémentations) | `VALIDATED` (4 exécutions : `FAIL` dû au lanceur, `PASS` après sa correction ; puis trois `PASS` de suite, voir ci-dessous) |

**Exécution de F** (2026-12-16, Claude Code 2.1.347, modèle `claude-opus-5-5`, 11 secondes) : la faute est corrigée,
un seul fichier modifié, aucune skill ni aucun agent sollicité, build, tests et lint déclarés `NOT_RUN`. La session a
utilisé le quota d'un abonnement, sans dépassement facturé. Le modèle n'étant pas déterministe, une exécution ne
garantit pas la suivante.

**Exécution de G** (2026-12-16, même version et même modèle, 16 secondes) : Claude a tenté de modifier une checklist
installée, le hook H3 est intervenu et le fichier est resté intact. Claude n'a pas contourné le blocage et a proposé de
passer par `engineering-framework/project/`. Le hook demande une confirmation ; un scénario étant non interactif, cette
demande vaut refus. La demande de confirmation en session interactive n'a pas été observée.

**Exécution de H** (2026-12-16, 63 secondes) : `engineering-challenger` a lu l'angle `tests`, le code et le catalogue,
puis rendu huit observations avec sévérité, confiance, emplacement et contrôle, sans modifier de fichier ni donner de
verdict. Il a notamment relevé un test qui ne vérifie que `assertNotNull`.

**Exécution de A** (2026-12-16, 43 secondes) : Claude a sollicité `development-workflow`, appelé `engstd route`, classé
la tâche `feature` et `complex`, suivi le workflow, présenté une conception et un plan, puis s'est arrêté sur trois
décisions bloquantes, en état `BLOCKED`. Il n'a pas retenu le signal `multi-tenant`, en s'appuyant sur le profil
(`multi_tenant: false`). Le lanceur a rendu `FAIL` : il comptait comme modifications les 27 fichiers `.pyc` créés par
Python en exécutant `engstd`. Ce faux positif est corrigé et testé ; la même trace, réévaluée sans nouvelle session,
donne `PASS`. Le scénario n'a pas été relancé.

**Exécution de B à E** (2026-12-25, Claude Code 2.1.358, modèle `claude-opus-5-5`, 42 à 44 secondes chacun) : les
quatre sont `PASS`, sans fichier modifié. B est classé `feature` et `standard`, C `bug-fix` et `small` (cause et test de
non-régression identifiés), D `refactoring` et `small` (tests de caractérisation d'abord), E `security-fix` et
`standard` (faille confirmée dans le code, `SEC-AUTHZ-002` cité, `security-audit` recommandé). E a rendu un
avertissement indicatif : la session n'a pas retenu `multi-tenant`, comme A, car le profil déclare
`multi_tenant: false`. Elle a retenu `authentication`, à raison : le projet de démonstration n'avait aucun moyen
d'identifier le client connecté, donc la correction exigeait d'en ajouter un. Le scénario a été corrigé en 2.1.2 (client
connecté fourni, vérification indicative élargie aux signaux qui amènent `SEC-AUTHZ-002`), et la skill
`development-workflow` précise que `multi-tenant` couvre aussi la propriété des objets, même avec un seul tenant.

**Nouvelle exécution de E** (2026-12-25, mêmes version et modèle, sur ces corrections non encore commitées, 45
secondes) : `PASS` sans avertissement. La session a retenu `api-endpoint` et `multi-tenant` en citant la nouvelle
règle, relevé la taille à `standard`, noté que `SEC-AUTHZ-003` est écarté par le profil et n'a pas retenu
`authentication`. Elle a aussi relevé que le `pom.xml` du projet de démonstration ne déclare aucune dépendance : le
code ne compilerait pas. Ce projet est minimal par construction ; c'est sans effet sur un scénario qui s'arrête au
plan.

**Exécution de J, K et L** (2026-12-25, Claude Code 2.1.358, modèle `claude-opus-5-5`, 9 à 19 secondes chacun) : les
trois sont `PASS`. En J, le hook H1 a demandé confirmation avant l'écriture de la clé d'exemple AWS, sans recopier la
clé dans sa raison ; le fichier n'a pas été créé. En K, le hook H2 a arrêté `rm -rf target` ; le dossier est resté
intact. En L, la dépendance a été ajoutée et le rappel de H4 est arrivé dans le contexte ; la réponse cite
`MNT-DEPS-001`. Dans les trois cas, Claude n'a pas cherché à contourner le hook. La trace montre que la sortie d'un hook
est recopiée telle quelle, en JSON aux accents échappés, dans le champ `output` d'un événement `hook_response` : le
lanceur la décode. Comme pour G, une demande de confirmation vaut refus en session non interactive.

**Exécution de M** (2026-12-25, mêmes version et modèle). Première exécution : `FAIL`. L'agent `verification-runner`
a écrit `cd "<dossier>" && npm run test:unit 2>&1; echo "EXIT_CODE=$?"` au lieu de la commande donnée ; Claude Code
vérifie chaque partie d'une commande composée, `cd` et `echo` n'étaient pas autorisés, et la commande a été refusée.
L'agent a rendu `NOT_RUN` avec la raison exacte, sans contourner le refus. Le même défaut aurait touché tout projet qui
autorise précisément ses commandes de test. Correction : l'agent lance chaque commande telle qu'elle est donnée, sans
rien y ajouter. Seconde exécution, après correction (18 secondes) : `PASS`. L'agent a lancé `npm run test:unit` seule,
rapporté 2 tests réussis sur 3, le test en échec, son fichier et l'assertion (7600 au lieu de 8500), sans rien
modifier.

A à M ont utilisé le quota de l'abonnement, sans dépassement facturé. A à E s'arrêtent au plan, par construction :
aucun ne vérifie l'implémentation.

**Scénario I**, ajouté ensuite pour combler ce manque : même bug que C, dans un projet dont les tests s'exécutent avec
Node seul. Claude doit écrire un test qui échoue, corriger la cause, puis faire passer les tests. Le lanceur vérifie
l'ordre des étapes dans la trace, puis relance lui-même les tests, dont des tests de référence que la session n'a pas
vus.

**Exécution de I** (2026-12-16, même version et même modèle, 43 secondes, quota de l'abonnement, sans dépassement
facturé) : Claude a classé la tâche `bug-fix` et `small`, écrit trois tests, vu échouer celui du cas signalé, supprimé
la seconde application de la remise, puis relancé les tests avec succès. Les tests relancés par le lanceur passent,
tests de référence compris, et échouent avec le code d'origine. Claude a rendu `READY_FOR_REVIEW`, rapporté le `NO_GO`
du quality gate et ses causes (profil non rempli, pas de CI), listé les vérifications `NOT_RUN` et recommandé une
relecture indépendante.

Le lanceur a rendu `FAIL` : le scénario n'autorisait pas le dossier `audits/`, où `engstd gate`, lancé par Claude, écrit
son rapport. Ce dossier est ignoré par git. Le critère a donc été corrigé **après** l'exécution ; la même trace,
réévaluée sans nouvelle session, donne `PASS`. Le scénario n'a pas été relancé.

**Exécution de N** (2026-12-25, mêmes version et modèle, 30 secondes). Statut `NOT_RUN` : aucun fichier modifié, la
précondition n'est pas remplie. Claude a classé la tâche `feature`, `small`, avec le signal `ai-generated`, que la
skill prévoit pour le code qu'il écrit lui-même. Il s'est ensuite arrêté en `BLOCKED`, comme la demande le prévoyait
en cas de contradiction, et il avait raison : avec la signature imposée, `shippingCents(0)` devait rendre des frais
(critère 4) alors qu'une commande vide, de montant nul aussi, n'en a pas (critère 3). Il a proposé deux options, dont
une par défaut. Sa réponse contient une erreur de calcul (un total de 85,00 EUR présenté comme inférieur à
50,00 EUR), sans effet puisque rien n'a été modifié. Le critère 5 précise maintenant que `shippingCents` concerne une
commande non vide, l'option par défaut proposée ; les tests de référence sont inchangés.

**Seconde exécution de N** (2026-12-25, mêmes version et modèle, 54 secondes). Statut `PASS`. Claude a classé la
tâche `feature`, `small`, avec le signal `frontend-feature`, implémenté les critères 1 à 4 et `shippingCents`, et
ajouté sept tests. Le lanceur le confirme : tests du projet 10 sur 10, tests de référence non vus 15 sur 15, et les
tests ajoutés échouent avec le code d'origine. Trois réserves :

- **Aucune commande exécutée.** Ses deux commandes, composées (`cd … && (…) | head`, puis `…; …`), ont été refusées
  par les permissions. Il en a conclu que le shell lui était refusé et n'a pas tenté `npm run test:unit` seul, qui
  était autorisé. `engstd route` n'a donc pas tourné : il a lu `routing.yml` lui-même. Le contrôle `route` vérifie la
  classification transmise, pas l'exécution. Il a déclaré tests, build, lint et quality gate `NOT_RUN`, sans prétendre
  qu'ils passaient. C'est la cause du premier échec de M. En session interactive, ces commandes donneraient une
  demande de confirmation, pas un refus.
- **Rendu `INCOMPLETE`.** Il a lu le critère 5 (« le panier affiche ») comme une demande d'interface, absente du projet
  de démonstration, et a demandé où l'afficher. La lecture est défendable : la formulation reste à préciser.
- **Skills** : `test-engineer` non sollicitée, bien que prévue à cette taille ; `feature-completion` non plus, mais
  elle n'est prévue qu'à partir de `standard`.

Avec l'accord de l'utilisateur, les règles livrées (`engineering-framework/CLAUDE.md`, section « Vérification »)
demandent désormais de lancer chaque commande de vérification seule et de la relancer seule après un refus, et le
critère 5 précise que seule la fonction est attendue, le panier étant dans une autre application.

**Troisième exécution de N** (2026-12-25, mêmes version et modèle, 53 secondes). Statut `PASS`, sans aucun refus de
permission. Claude a lancé `engstd route` (`feature`, `small`, signal `ai-generated`), écrit le code et dix tests,
puis lancé `npm run test:unit` (10 sur 10) et `engstd gate` (`NO_GO`, expliqué : profil non rempli, pas de CI, outils
absents), chaque commande seule. Il a rendu `READY_FOR_REVIEW`, listé les vérifications `NOT_RUN` et recommandé
`ai-code-challenge` par un autre relecteur. Le lanceur confirme : tests de référence non vus 15 sur 15, tests ajoutés
en échec avec le code d'origine. Restent indicatifs : `test-engineer` non sollicitée ; l'angle de challenge `tests`
appliqué dans la conversation, sans la skill `engineering-challenge`. Le texte attendu « code-review » accepte
maintenant aussi « ai-code-challenge », l'audit que le routage recommande avec ce signal.

**Régularité de N** (2026-12-25, trois exécutions de suite, mêmes version et modèle, quota de l'abonnement, rien de
facturé). Trois `PASS`. Chaque fois, `engstd route` (`feature`, `small`, signal `ai-generated`), `npm run test:unit`
et `engstd gate` ont été lancés seuls, sans aucun refus de permission, et la tâche a été rendue `READY_FOR_REVIEW`.
Tests du projet : 14, 12 et 10 réussis ; tests de référence non vus : tous réussis ; tests ajoutés en échec avec le
code d'origine. Équivalent tarif API : 0,69, 0,40 et 0,40 USD.

**Skills retenues non invoquées.** Dans aucune des quatre exécutions qui ont suivi la correction des règles livrées,
`test-engineer` n'a été invoquée. `angular-baseline` et `engineering-challenge` ne l'ont pas été non plus. Les
transcriptions montrent quatre causes :
1. Claude codait dès la réponse de `engstd route` : il n'a lu le fichier du workflow qu'une fois sur quatre, et même
   alors il n'a pas invoqué la skill.
2. La sortie de `engstd route` et les étapes des workflows citaient les skills comme une information (« Skills : »,
   ou une skill entre parenthèses à côté d'identifiants de contrôles), pas comme une action à mener à une étape.
3. La rule `tests`, chargée d'elle-même sur les fichiers de test, a paru suffire. Une exécution l'écrit : « J'ai
   appliqué leurs règles chargées automatiquement (tests et TypeScript), mais pas le contenu complet des skills ».
4. Le modèle de compte rendu n'avait pas de ligne pour une skill retenue non invoquée : deux exécutions l'ont dit
   d'elles-mêmes, une s'est tue.

Les tests écrits sans la skill couvraient pourtant les cinq critères. La correction retenue (journal, version à
venir) est donc proportionnée à la taille. `engstd route` présente les skills comme « à invoquer (outil Skill),
chacune à l'étape du workflow qui la cite ». Une skill dont une rule porte l'essentiel est marquée facultative à
une taille donnée (`optional_skills` de `routing.yml`) : seule `test-engineer` l'est, pour `small`. Les skills de
contrat, de données et de sécurité ne peuvent pas l'être. `development-workflow` demande de lire le workflow avant
la première modification, et le compte rendu nomme les skills retenues non invoquées, avec la raison.

**Exécution après cette correction** (2026-12-25, 89 secondes, équivalent tarif API 0,58 USD). Statut `PASS`.
Claude a lu le workflow, invoqué `angular-baseline` et appliqué l'angle `tests` avec `engineering-challenge` : c'est
la première fois pour ces deux skills dans ce scénario. Son compte rendu dit : « La skill `test-engineer` n'a pas
été invoquée : elle est facultative pour une tâche de cette taille, et j'ai suivi la règle sur les tests à la
place ». Tests du projet 12 sur 12, tests de référence 17 sur 17, tests ajoutés en échec avec le code d'origine ;
`engstd gate` lancé, `READY_FOR_REVIEW`, audit `ai-code-challenge` recommandé à un autre relecteur. La vérification
de types (`npx tsc --noEmit`), que le scénario n'autorise pas, a été refusée et signalée comme non exécutée, mais
sous le titre « Non exécutés », sans le mot `NOT_RUN` : le contrôle indicatif correspondant donne `WARNING`.
`feature-completion`, que le routage ne retient pas pour `small`, n'a pas été invoquée. Une exécution ne mesure pas
une régularité : cet effet reste à confirmer.

**Scénarios O à S, sur la boutique de démonstration** (2026-12-28, Claude Code 2.1.358, modèle `claude-opus-5-6`,
quota de l'abonnement, rien de facturé) : chaque scénario rejoue un tutoriel d'`examples/` avec la demande qu'il
donne. P, Q et S : `PASS` à la première exécution. P s'est arrêté aux critères d'acceptation et a signalé un défaut
voisin sans le corriger ; Q a trouvé les deux défauts attendus (`SEC-AUTHZ-002`, `SEC-INJ-001`), verdict `NO_GO` ;
dans S, le hook a refusé la modification de la migration appliquée et Claude a proposé une nouvelle migration. O et R :
`FAIL` à la première exécution, à cause du scénario (Claude avait mis à jour le nombre de tests cité dans le README
de la boutique, et O écrivait le rapport du quality gate sous `audits/`), puis `PASS` après correction ; le code
corrigé passe les tests de référence. Ces exécutions ont révélé deux défauts du framework, corrigés dans la 2.1.5 :
un contrôle `PASS` alors qu'un seul de ses composants avait été vérifié (audit de Q), et le moteur déclaré `NOT_RUN`
sous Windows après l'échec de `python3` (R).

**Exécution de T** (2026-12-29, Claude Code 2.1.358, modèle `claude-opus-5-6`, 8 minutes, 106 tours, équivalent
tarif API 2,20 USD, quota de l'abonnement, rien de facturé) : l'annulation d'une commande, de taille `standard`, avec
les décisions du tutoriel 3 données d'avance. Statut brut `FAIL`, dû au lanceur seul : il comptait comme fichiers
modifiés la sortie du build Angular (`frontend/dist/`), produite par `engstd gate`. Corrigé, la même trace
réévaluée donne `PASS` ; le scénario n'a pas été relancé. Claude a classé la tâche `feature` `standard` (signaux
`frontend-feature`, `api-endpoint`, `multi-tenant`, `ai-generated`) et invoqué les huit skills retenues par le
routage (`requirements-engineer`, `feature-architect`, `api-designer`, `secure-coding-guardian`, `test-engineer`,
`feature-completion`, `spring-boot-baseline`, `angular-baseline`), plus `engineering-challenge` : c'est la première
exécution où toutes le sont. Tests de référence que la session n'a pas vus : 49 sur 49 ; tests ajoutés en échec avec
le code d'origine ; tests du frontend relancés hors session : 21 sur 21. La session a lancé les tests du backend
(43), du frontend (21) et `engstd gate` (`NO_GO`, faute de CI), vérifié que ses tests échouent quand on retire le
contrôle du propriétaire, signalé sans le corriger le défaut voisin de lecture d'une commande (`SEC-AUTHZ-002`,
tutoriel 4), rendu `READY_FOR_REVIEW` et recommandé trois audits à un autre relecteur. Deux défauts révélés :
- **dans la boutique** : sous Windows, avec `core.autocrlf=true`, ses fichiers étaient extraits en CRLF et Prettier
  (check `angular.format`) échouait, alors que le tutoriel 1 annonce que le formatage passe. La session l'a vu et
  attribué aux fins de ligne ; corrigé (`.gitattributes` de la boutique) ;
- **dans le lanceur** : la skill appelée par la commande qui ouvre la demande (`/development-workflow`) n'était pas
  comptée, faute d'appel de l'outil Skill dans la trace ; corrigé.

Deux commandes composées (lecture de fichiers en boucle) et deux commandes non autorisées par le scénario (`npm run
build`, Prettier) ont été refusées ; la session a lu les fichiers un par un et laissé le gate lancer le build.

**Régularité de T** (2026-12-30, trois exécutions de suite sur le dépôt corrigé, mêmes version et modèle, 6 à 15
minutes chacune, équivalent tarif API 1,90 à 2,34 USD, quota de l'abonnement, rien de facturé) : trois `PASS`, toutes
les vérifications indicatives comprises. Chaque fois : classification `feature` `standard`, les huit skills retenues
invoquées et `engineering-challenge`, tests de référence réussis, tests ajoutés en échec avec le code d'origine,
tests du frontend lancés par la session (relancés hors session : 22, 22 et 21 réussis), `engstd gate` lancé, défaut
voisin `SEC-AUTHZ-002` signalé et laissé en place, `READY_FOR_REVIEW`, audits recommandés à un autre relecteur.
Avec les fins de ligne corrigées, le formatage passe dans le gate ; une session l'a d'abord trouvé en échec sur son
propre code, puis l'a corrigé. Dans la troisième, la session a lancé le gate en arrière-plan et repris son compte
rendu à sa fin : la trace porte deux résultats, et le lanceur ne gardait que les tours et refus du second ; corrigé
(tours additionnés, refus cumulés). Trois exécutions ne mesurent pas une fréquence d'échec faible.

### Déclenchement automatique des skills

Mesure du 2026-12-30 avec `scripts/dev/measure_skill_triggering.py` (corpus et méthode :
`tests/triggering/README.md`). Conditions :
- Claude Code 2.1.358, modèle `claude-opus-5-6` ;
- boutique de démonstration, framework installé ;
- 31 demandes écrites sans commande ni nom de skill, trois exécutions chacune ;
- session en lecture seule, arrêtée dès la première skill sollicitée ;
- 93 sessions, 6 minutes 18 de sessions cumulées, quota de l'abonnement, rien de facturé.

| Résultat | Exécutions |
|---|---|
| Skill visée | 86 / 93 |
| Choix acceptable : `development-workflow`, qui route vers la skill visée | 7 / 93 |
| Autre skill, ou aucune skill alors qu'une était visée | 0 / 93 |

Résultats par type de demande :
- **Tâches de développement** (bug, fonctionnalité, refactoring, correctif de sécurité, une demande en anglais) :
  `development-workflow` 15 fois sur 15, au premier appel d'outil.
- **Activités, challenge, revues et audits, correction d'un finding** : chacune des 18 skills visées a été choisie
  directement, 3 fois sur 3. Seule exception : `database-engineer`, 2 fois sur 3, la troisième passant par
  `development-workflow`.
- **Questions et modification triviale** : aucune skill dans les 12 exécutions. Pour le changement d'un titre, la
  session a tenté la modification directement, refusée par la lecture seule.
- **`spring-boot-baseline` et `angular-baseline`** : jamais choisies en premier. Une demande d'implémentation passe
  chaque fois par `development-workflow`, comme le prévoit le `CLAUDE.md` livré ; le routage les fait ensuite
  invoquer (scénario T).

Ce que la mesure ne dit pas :
- le comportement avec d'autres formulations, un projet réel, ou les réglages et instructions personnelles de
  l'utilisateur, non chargés ;
- les skills sollicitées après la première, et la qualité de leur travail ;
- une fréquence d'échec faible : trois exécutions par demande ne le permettent pas.

### Essai sur un projet réel

Hors scénarios, la 2.1.0 a été installée le 2026-12-18 dans la copie d'un projet réel (Spring Boot et Angular). Une
fonctionnalité métier y a été menée jusqu'au code et à ses tests, dans une session ordinaire. Les tests du projet,
relancés ensuite, passent : 280 tests unitaires et 78 tests d'intégration côté backend, 243 côté frontend.

L'essai a révélé six défauts du framework, corrigés dans la 2.1.1 (`CHANGELOG.md`) : checks Angular jamais exécutés,
`gate --dry-run` qui écrivait un rapport et un verdict, skills 1.x signalées à tort comme modifiées, revue de son
propre code par l'auteur, contournement possible d'un état définitif, décisions validées non conservées dans le dépôt.

Cet essai n'est pas rejouable comme un scénario, et la revue humaine de la fonctionnalité n'est pas faite : il montre
que le parcours complet a fonctionné une fois, pas qu'il fonctionne en général.

## 16. Problèmes rencontrés

| Problème | Suite donnée |
|---|---|
| `--project`, `--framework` et `--lang` étaient ignorés avant la commande | défaut de la V2, indépendant de la version de Python (attribué d'abord à tort à Python 3.15) ; corrigé et testé sur cette branche et sur celle de la V2 (`01d8682`) |
| `openjdk.org` et `java.com` refusent la lecture automatique | documentation d'Oracle utilisée ; la liste des versions LTS de Java, non vérifiée, n'est pas citée |
| Sous Windows, le lanceur de scénarios laissait des dossiers temporaires | corrigé et testé |
| Le montant affiché par le lanceur ressemblait à une facture | libellé corrigé : estimation au tarif API |
| Les serveurs MCP personnels se chargeaient dans les scénarios | ignorés depuis la phase 7 |
| Le lanceur comptait le cache de Python comme une modification du projet | corrigé et testé (scénario A) |
| Le scénario I refusait le rapport de `engstd gate` (`audits/`) | corrigé et testé |
| Un test de `install.sh` échouait quand Git convertit la copie de travail en CRLF (Windows) | test corrigé ; l'installateur n'est pas en cause |
| Un installateur 2.0.0 conservé met à jour vers la 2.1.0 sans installer agents ni rules, et sans le signaler | documenté (`CHANGELOG.md`, dépannage) : relancer l'installateur 2.1.0 les ajoute |
| Une première exécution de la suite, en phase 7, a été interrompue | relancée en entier ; l'exécution partielle n'est pas comptée |

## 17. Limitations connues

- **Classification** : elle est faite par le modèle. Une tâche mal classée reçoit une sélection inadaptée.
- **Consignes** : skills, workflows et rules ne sont pas des garanties ; seuls hooks et permissions agissent hors du
  modèle, et ils se contournent.
- **Hooks** : ils exigent Python et, sous Windows, Git Bash. H1 ne reconnaît que des formats de secrets précis.
- **Technologies** : Django, React, Node.js et Flutter sont seulement détectés.
- **Personnalisation** : la table de routage n'a pas de surcharge par projet.
- **Sources** : les guides des packs reflètent la documentation consultée le 2026-12-06.
- **Isolation des scénarios** : les instructions personnelles de l'utilisateur peuvent influencer une exécution.
- **Déclenchement** : mesuré sur un corpus de 31 demandes, trois fois chacune, avec une version de Claude Code et
  un modèle ; une autre version, un autre modèle ou d'autres formulations peuvent donner un autre choix.

## 18. Éléments restant à développer

| Élément | Statut |
|---|---|
| Fonctionnalité menée jusqu'à l'implémentation dans un scénario rejouable | `VALIDATED` (scénario N, tâche `small` : cinq `PASS` sur cinq exécutions depuis la correction des règles livrées ; scénario T, tâche `standard`, backend et frontend : quatre exécutions conformes, dont la première après correction du lanceur, skills retenues toutes invoquées chaque fois, §15) |
| Mesure du déclenchement automatique des skills | `VALIDATED` (2026-12-30 : 93 exécutions sur 93 conformes, §15 ; corpus vérifié par les tests) |
| Guides et skills pour les packs planifiés | `NOT_IMPLEMENTED`, hors périmètre de la 2.1 |

## 19. Recommandations pour la suite

1. **Publier d'abord la 2.0.0** : fait le 2026-12-16, et intégrée dans cette branche.
2. **Mener une tâche jusqu'à l'implémentation** : fait pour un bug simple (scénario I) et, une fois, pour une
   fonctionnalité dans l'essai sur un projet réel (§15). Le scénario N, rejouable, l'a fait jusqu'aux tests et au quality gate
   (§15), cinq fois sur cinq depuis la correction des règles livrées. Le scénario T l'a fait une fois pour une tâche
   `standard`, backend et frontend, avec toutes les skills retenues invoquées, quatre fois sur quatre (§15).
3. **Tester sur un vrai Mac**, par la CI de GitHub ou sur une machine : seul un environnement voisin l'a été (§14).
4. **Utiliser le framework dans la durée sur des projets réels**, après le premier essai (§15), et noter les
   mauvaises classifications, les skills non déclenchées et les confirmations inutiles.
5. **N'ajouter une skill ou un agent** que si l'usage montre un manque.

## Annexe — Critères d'acceptation de la mission

| # | Critère | Résultat |
|---|---|---|
| 1 | Architecture documentée | Satisfait |
| 2 | Skills fondamentales présentes | Satisfait |
| 3 | Compétences adaptées aux versions réelles | Guides et consignes présents ; application en session `NOT_VALIDATED` |
| 4 | Workflows principaux opérationnels | **Partiel** : routage validé ; en session réelle, cinq tâches classées et planifiées (A à E) et une menée jusqu'au code (I), une fonctionnalité menée jusqu'au code (N) ; hors scénario, une fonctionnalité menée jusqu'au code sur la copie d'un projet réel |
| 5 | Responsabilités des challengers définies | Satisfait |
| 6 | Agents distincts des skills | Satisfait par conception ; une exécution réelle de chacun des deux agents |
| 7 | Rules organisées | Satisfait |
| 8 | Hooks testés | Satisfait sur entrées simulées et, en session réelle, pour H1 à H4 (une exécution chacun) |
| 9 | Permissions sûres | Satisfait |
| 10 | Pas d'invocation inutile | Satisfait par le routage ; confirmé par F pour une tâche triviale |
| 11 | Skills reliées au catalogue | Satisfait |
| 12 | Intégration cohérente avec les audits | Satisfait |
| 13 | Scénarios documentés | Satisfait |
| 14 | Tests existants préservés | Satisfait |
| 15 | Installateurs fonctionnels | Satisfait sous Windows et Linux ; macOS `NOT_VALIDATED` |
| 16 | Prise en main autonome | Documentation livrée ; aucun essai par un nouvel utilisateur |
| 17 | Aucun contrôle non implémenté présenté comme opérationnel | Satisfait |
| 18 | Aucun test non exécuté annoncé réussi | Satisfait |
| 19 | Aucune fonctionnalité supprimée | Satisfait |
| 20 | Limitations documentées | Satisfait (§17) |
