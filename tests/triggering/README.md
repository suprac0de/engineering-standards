# Déclenchement automatique des skills

Claude Code choisit une skill d'après sa description (frontmatter de `SKILL.md`) et les consignes du `CLAUDE.md` du
projet ; ce choix n'est pas garanti. Ce dossier mesure ce que fait Claude Code quand la demande est écrite en
langage naturel, sans commande `/` ni nom de skill : quelle skill il sollicite en premier, s'il en sollicite une.
Non installé dans les projets.

## Ce qui est mesuré, et ce qui ne l'est pas

| Mesuré | Non mesuré |
|---|---|
| la **première** skill sollicitée (outil Skill, ou lecture d'un `SKILL.md`) dans une session réelle, sur la boutique de démonstration (`examples/demo-shop`) avec le framework installé | les skills sollicitées ensuite (une fois `development-workflow` lancé, le routage décide : voir les scénarios de `tests/scenarios/`) |
| l'absence de skill quand la demande n'en demande pas (question, explication, modification triviale) | la qualité de ce que produit la skill choisie |
| la répartition des choix sur plusieurs exécutions (`--repeat`) | le comportement sur un projet réel, dans une autre langue, ou avec les réglages et instructions personnelles de l'utilisateur, qui ne sont pas chargés |

## Corpus (`cases.yml`)
- `example` : projet de démonstration de `examples/`.
- `cases` : une demande par entrée, avec :
  - `id` en majuscules et `request` : la demande, telle qu'un utilisateur l'écrirait, sans commande `/` ni nom
    d'une skill distribuée ;
  - `expected` : skill(s) visée(s), ou `aucune` ;
  - `acceptable` : choix corrects mais indirects. Exemple : `development-workflow`, point d'entrée qui route ensuite
    vers la skill visée ;
  - `files` (facultatif) : fichiers ajoutés au projet. Exemple : les findings d'un audit pour `remediate-findings`.

Le corpus est vérifié par `tests/test_skill_triggering.py` :
- forme du corpus et identifiants uniques ;
- demandes neutres : aucune commande `/`, aucun nom de skill ;
- chaque skill distribuée (`integration.yml`) visée par au moins une demande ;
- au moins une demande où aucune skill n'est attendue.

Une nouvelle skill distribuée exige donc une demande qui la vise.

## Exécution
```bash
python3 scripts/dev/measure_skill_triggering.py                     # aperçu : rien n'est exécuté (NOT_RUN)
python3 scripts/dev/measure_skill_triggering.py --execute --repeat 3 --output <dossier>
```
Chaque session consomme du quota ou du crédit du compte Claude utilisé : demander avant de lancer `--execute`.

Préparation et lancement :
1. Le projet de base est préparé une fois : copie de la démonstration, dépôt git, framework installé depuis la copie
   de travail. La préparation est la même que pour `scripts/dev/run_scenarios.py`.
2. Chaque session part d'une copie de ce projet. Elle est lancée avec `claude -p` :
   - en lecture seule : Edit, Write et NotebookEdit refusés ;
   - en mode de permission `dontAsk`, réglages utilisateur non chargés ;
   - budget plafonné par `--budget-usd`, 0,5 par défaut ;
   - avec la demande seule, sans consigne ajoutée.

La session est lue au fil de l'eau et arrêtée dès que le choix est connu :
- **première skill sollicitée** : par l'outil Skill, ou par la lecture d'un `SKILL.md` ;
- **aucune** : `--max-tools` appels d'outils sans skill (8 par défaut), ou session terminée sans skill ;
- **sans décision** : session arrêtée par son budget ou par son délai (`--timeout`), qui reste `NOT_RUN` ;
- **ERROR** : session qui ne démarre pas.

Résultat de chaque exécution :

| Résultat | Statut | Signification |
|---|---|---|
| `ATTENDUE` | `PASS` | la skill visée, ou `aucune` quand aucune skill n'est attendue |
| `ACCEPTABLE` | `PASS` | un choix de `acceptable` |
| `AUTRE` | `FAIL` | une autre skill, y compris une skill de Claude Code étrangère au framework |
| `AUCUNE` | `FAIL` | aucune skill alors qu'une était visée |

Sorties dans le dossier choisi :
- `results.json` : chaque exécution et les comptes ;
- `results.md` : taux global, puis par skill visée et par demande ;
- un dossier par exécution, avec la trace `transcript.jsonl` et `stderr.txt`.

La session étant arrêtée tôt, Claude Code ne rend pas son estimation de coût : les jetons relevés dans la trace sont
rapportés à la place. Codes retour :
- 0 : mesure faite, quels que soient les choix relevés ;
- 1 : au moins une exécution en `ERROR` ;
- 2 : usage, corpus invalide ou prérequis manquant.

## Limites
- Le modèle n'est pas déterministe : un taux vaut pour les exécutions relevées, avec la version de Claude Code et le
  modèle notés dans les résultats.
- Chaque demande est rédigée pour une skill. Elle ne représente pas toutes les formulations possibles.
- Les skills intégrées à Claude Code sont présentes dans la session, comme chez l'utilisateur. Elles peuvent être
  choisies à la place d'une skill du framework (résultat `AUTRE`).
- Le seuil `--max-tools` peut classer `aucune` une skill sollicitée plus tard dans la session.
