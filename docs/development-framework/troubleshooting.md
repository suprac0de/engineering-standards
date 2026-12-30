# Dépannage

## Skills et routage

| Symptôme | Cause probable | Solution |
|---|---|---|
| `/development-workflow` n'est pas proposé | version installée antérieure à 2.1, ou session ouverte avant l'installation | vérifier que le dossier `.claude/skills/development-workflow/` existe, puis ouvrir une nouvelle session |
| Claude code directement, sans classer la tâche | le déclenchement automatique d'une skill n'est pas garanti (choisie dans toutes les exécutions mesurées, mais sur un corpus réduit : `tests/triggering/README.md`) | écrire `/development-workflow` au début de la demande |
| Une skill retenue n'est pas invoquée | une rule chargée d'elle-même a paru suffire, ou le workflow n'a pas été lu | `engstd route` distingue les skills à invoquer des facultatives ; le compte rendu nomme celles qui ne l'ont pas été ; demander de l'invoquer (`/test-engineer`) |
| Trop d'étapes pour une petite tâche | taille ou signal surestimé | corriger la classification (« c'est `small`, sans signal »), ou demander le changement directement |
| La taille affichée dépasse celle demandée | le type ou un signal impose une taille minimale | voir la raison avec `--explain` ; retirer le signal s'il ne s'applique pas |
| Aucune skill technologique proposée | technologie sans pack implémenté, ou composant non détecté | vérifier avec `engstd detect` ; indiquer `--component` |
| Les contrôles semblent trop nombreux | profil incomplet : une valeur inconnue est traitée avec prudence | compléter le profil, puis `engstd profile check` |

## Moteur `engstd`

| Message ou symptôme | Solution |
|---|---|
| `python3` introuvable sous Windows | utiliser `python` ou `py -3` |
| PyYAML absent | `python3 -m pip install --user -r engineering-framework/tools/requirements.txt` |
| `--type et --size sont obligatoires` | les indiquer, ou lister les valeurs avec `route --list` |
| `type de tâche inconnu`, `signal inconnu`, `composant inconnu` | le message liste les valeurs admises |
| `catalogue invalide` | lancer `engstd validate` : un fichier installé a sans doute été modifié |

Sans Python, les skills appliquent la table de routage à la main et marquent `NOT_RUN` ce qui exige le moteur.

## Hooks et permissions

| Symptôme | Cause probable | Solution |
|---|---|---|
| Aucune demande de confirmation | hooks jamais activés | `engstd claude-settings` montre ce qui manque, `--write` l'ajoute ; contrôler ensuite avec `/hooks` dans Claude Code |
| `Python 3.9 ou plus récent introuvable : contrôle non exécuté (NOT_RUN)` | Python absent du `PATH` de Claude Code | l'ajouter au `PATH`, puis relancer Claude Code |
| Erreur `sh` introuvable sous Windows | Git Bash absent | installer Git pour Windows |
| `JSON invalide … aucune modification` | fichier de réglages mal formé | corriger le fichier indiqué, puis relancer la commande |
| Confirmation demandée pour un `.env.example` | la règle vise `.env.*` | confirmer, ou retirer `Read(.env.*)` de vos réglages |
| Confirmation pour un faux secret de test | la valeur a le format d'un vrai secret | confirmer si elle est fictive ; préférer une valeur reconnaissable |
| Un mot de passe n'a pas été détecté | seuls des formats précis sont reconnus | ajouter un outil d'analyse de secrets, par exemple Gitleaks avec `engstd gate` |

## Agents et rules

| Symptôme | Solution |
|---|---|
| Aucun agent lancé | normal en dessous de `standard`, et facultatif ensuite ; le demander par son nom |
| Un agent manque d'informations | il ne voit pas la conversation : lui donner l'objectif, les fichiers et les critères |
| Une rule ne semble pas appliquée | vérifier avec `/memory` qu'elle est chargée, et que le chemin du fichier correspond à ses `paths` |

## Installation et mise à jour

| Symptôme | Solution |
|---|---|
| L'installateur s'arrête avec le code 3 | des fichiers du framework ont été modifiés localement : choisir `--on-modified keep` ou `overwrite` ([détails](customization.md#modifier-un-fichier-installé)) |
| La mise à jour ne change rien | sans `--update`, la version verrouillée est réinstallée |
| Skills présentes, mais `.claude/agents/engineering-framework/` absent | version installée antérieure à 2.1 : mettre à jour avec `--update` ; ou mise à jour faite avec un ancien installateur 2.0.0 : retélécharger l'installateur et le relancer sans option |
| `engstd` affiche « installation incomplète » | des skills, agents ou rules livrés manquent dans `.claude/`, souvent après une mise à jour avec un ancien installateur : même solution |
| L'installateur se dit « plus ancien que la version à installer » | il peut ignorer des fichiers de cette version : le retélécharger, puis relancer |

## Signaler un problème

Ouvrir une issue avec la sortie d'`engstd version`, la commande ou la demande exacte, et la classification annoncée.
Retirer les secrets et les données du projet. Une vulnérabilité se signale autrement : [SECURITY.md](../../SECURITY.md).
