# Intégration Claude Code

Le Core, les packs et les profils d'architecture ne dépendent d'aucun agent. Ce dossier décrit uniquement comment le
framework s'intègre à Claude Code :

| Fichier | Rôle |
|---|---|
| `integration.yml` | skills distribuées dans les projets, skills internes au dépôt source |
| `claude-md-block.md` | bloc inséré ou remplacé dans le `CLAUDE.md` du projet, entre les marqueurs `engineering-framework:start/end` |

Les skills elles-mêmes sont au format natif de Claude Code (`.claude/skills/<id>/SKILL.md`, en-tête `name` et
`description`) et s'invoquent par `/<id>`. Elles s'appuient sur le moteur `engstd` quand Python est disponible et
basculent sinon sur un rapport rédigé à la main, en le signalant dans les limites.

## Ajouter ou renommer une skill
1. Créer ou renommer `.claude/skills/<id>/SKILL.md` dans le dépôt source.
2. L'ajouter à `skills` (ou `internal_skills`) dans `integration.yml`.
3. Mettre à jour `claude-md-block.md`, la liste de `engineering-framework/CLAUDE.md` et le tableau du `README.md`.
4. Lancer les tests : `tests/test_integration_claude.py` vérifie la cohérence de ces listes.

Renommer une skill distribuée est un changement incompatible (les utilisateurs l'invoquent par son nom) : réservé à une
version MAJEURE. Les installateurs ne retirent une skill d'un projet que si ses fichiers n'ont pas été modifiés.

## Autres agents
Une intégration pour un autre agent ajouterait un dossier `integrations/<agent>/` sans modifier le Core. Aucune autre
intégration n'est fournie en 2.0.
