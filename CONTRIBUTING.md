# Contribuer

Merci de contribuer au framework. Ce guide s'adresse aux personnes qui modifient le dépôt `engineering-standards`
lui-même ; pour utiliser le framework dans un projet, voir le [README](README.md).

## Mettre en place l'environnement

Prérequis : git avec l'historique complet (pas de clone superficiel), Python 3.9 ou plus récent, PyYAML, bash.
PowerShell (5.1 ou 7) est nécessaire pour exécuter les tests de `install.ps1`.

```bash
git clone https://github.com/suprac0de/engineering-standards.git
cd engineering-standards
python3 -m pip install --user -r engineering-framework/tools/requirements.txt
```

## Vérifier avant de proposer un changement

```bash
cd tests && python3 -m unittest discover -s . -p "test_*.py"     # tous les tests
python3 engineering-framework/tools/engstd.py validate --strict  # catalogue, packs, profils, checks, politiques
python3 scripts/dev/generate_legacy_checksums.py --check         # empreintes des fichiers 1.x
bash -n scripts/install.sh
```

- Sous Windows, les tests de `install.sh` exigent de désigner Git Bash : `ENGSTD_TEST_BASH="C:\Program Files\Git\bin\bash.exe"`
  (le `bash.exe` du PATH peut être celui de WSL). `ENGSTD_TEST_POWERSHELL` choisit l'interpréteur PowerShell testé.
- Un test ignoré faute d'outil (bash, PowerShell, liens symboliques, `jsonschema`) est `NOT_RUN`, pas réussi :
  le signaler dans la demande de fusion. La CI exécute les tests sous Linux, macOS et Windows.
- Les tests travaillent uniquement dans des dossiers temporaires et ne touchent à aucun projet réel.

## Règles du dépôt

- **Langue** : documentation, skills, messages des installateurs et du moteur en français. Les identifiants
  techniques (clés YAML, statuts, verdicts, noms de commandes) restent en anglais.
- **Catalogue** : un identifiant de contrôle n'est jamais réutilisé ni renuméroté ; un contrôle retiré passe en
  `deprecated` avec `replaced_by`. Une exigence universelle vit dans `core/`, jamais dans un pack. Chaque référence
  normative est contrôlée par `core/standards/references.yml`. Utiliser la skill interne `/standards-maintenance`
  pour ajouter ou modifier un contrôle, un check, un pack ou un profil.
- **Packs planifiés** : ne jamais présenter comme disponible un pack, un check ou une option qui ne l'est pas.
- **`NOT_RUN` n'est jamais `PASS`** : aucun chemin de code ne doit produire `PASS` sans exécution réussie et preuve.
- **Installateurs** : `scripts/install.sh` et `scripts/install.ps1` sont deux implémentations du même comportement.
  Toute modification se fait dans les deux, et le test de parité exige des arborescences installées identiques
  octet pour octet. `install.ps1` reste en ASCII avec BOM (compatibilité PowerShell 5.1) : ses textes accentués
  passent par des séquences `\uXXXX` (fonction `T`). `install.sh` reste compatible bash 3.2 (macOS).
- **Skills** : la liste des skills distribuées est déclarée dans
  `engineering-framework/integrations/claude-code/integration.yml`. Ajouter ou renommer une skill impose de mettre à
  jour, ensemble : le dossier `.claude/skills/<nom>/`, `integration.yml`, `claude-md-block.md`,
  `engineering-framework/CLAUDE.md` et le tableau du `README.md` (vérifié par `tests/test_integration_claude.py`).
  Frontmatter limité à `name`, `description` et, au besoin, `argument-hint`. Agents et rules : listes `agents` et
  `rules` du même fichier ; en-têtes, outils autorisés et cohérence vérifiés par `tests/test_claude_components.py`.
- **Routage, workflows, guides et angles de challenge** (`core/development/`) : un type, un signal ou un angle se
  déclare dans `routing.yml` ; les signaux reprennent les lignes de `core/audits/change-risk-matrix.md`, à modifier
  ensemble (`tests/test_routing.py`). Ces fichiers citent des contrôles et n'en définissent pas ; une pratique sans
  contrôle est une « recommandation non référencée ». Mettre à jour les scénarios (`tests/scenarios/`) et les
  [guides d'utilisation](docs/development-framework/README.md), dont les exemples sont comparés au moteur
  (`tests/test_development_docs.py`).
- **Hooks et réglages proposés** : un hook demande confirmation (`ask`), n'écrit aucun fichier, n'utilise pas le
  réseau et signale en erreur ce qu'il n'a pas pu contrôler ; `settings.fragment.json` ne contient que des règles
  `ask`. Tests : `tests/test_hooks.py`, `tests/test_claude_settings.py`.
- **Scénarios en session réelle** : `scripts/dev/run_scenarios.py --execute` et
  `scripts/dev/measure_skill_triggering.py --execute` consomment le quota du compte Claude utilisé, ou peuvent être
  facturés avec une clé API. Il n'est jamais nécessaire pour proposer un changement ; indiquer
  `NOT_RUN` s'il n'a pas été lancé.
- **Chemins 1.x** : ne jamais supprimer un fichier de redirection en 2.x.
- **Secrets** : aucun secret réel, même dans les tests. Les faux secrets de `tests/test_fitness_cli.py` (clé AWS
  d'exemple, en-tête de clé privée tronqué) servent à tester le masquage ; ceux de `tests/test_hooks.py`, construits
  par concaténation, à tester la détection des hooks.
- **Actions GitHub** : épinglées par SHA de commit avec la version en commentaire ; un même SHA dans
  `.github/workflows/ci.yml` et dans `engineering-framework/integrations/ci/github-actions.yml`.
- **Compatibilité** : respecter [`docs/development/versioning.md`](docs/development/versioning.md). Un changement
  incompatible attend une version majeure.

## Proposer le changement

1. Créer une branche depuis `main`.
2. Ajouter des tests pour tout comportement nouveau ou corrigé.
3. Mettre à jour `CHANGELOG.md` (section « Non publié ») et la documentation concernée.
4. Ouvrir une demande de fusion qui décrit le changement, les tests exécutés et leurs résultats, et ce qui est
   `NOT_RUN`.

Les vulnérabilités ne se signalent pas par une issue publique : voir [`SECURITY.md`](SECURITY.md). Les échanges
suivent le [code de conduite](CODE_OF_CONDUCT.md).
