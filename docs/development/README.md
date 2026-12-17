# Développement du framework

Pour les personnes qui modifient le dépôt `engineering-standards` lui-même.

| Document | Contenu |
|---|---|
| [CONTRIBUTING.md](../../CONTRIBUTING.md) | environnement, vérifications avant une demande de fusion, règles du dépôt |
| [versioning.md](versioning.md) | versions sémantiques, engagements de compatibilité, verrou par projet, procédure de publication |
| [Architecture cible](../architecture/target-architecture.md) | organisation du Core, des packs, des profils et du moteur ; décisions D1 à D8 |
| [Architecture du Development Framework](../architecture/development-framework.md) | couches développement, challenge et audit, routage, agents, rules, hooks ; décisions DF1 à DF12 |
| [Scénarios de développement](../../tests/scenarios/README.md) | vérification statique du routage, exécution facultative en session réelle |
| [Ajouter un contrôle](../controls/adding-a-control.md) | champs, préfixes, applicabilité, vérification, références |
| [Packs technologiques](../technology-packs/README.md) | état des packs, détection, passage d'un pack planifié à « implémenté » |
| [CI/CD](../ci-cd/README.md) | CI du dépôt et modèles de CI pour les projets |

Dans Claude Code, la skill interne `/standards-maintenance` guide l'ajout ou la modification d'un contrôle, d'un
check, d'un pack ou d'un profil, la mise à jour d'une source normative et la préparation d'une version. Le fichier
`CLAUDE.md` à la racine du dépôt résume les règles à respecter.

## Vérifications

```bash
python3 engineering-framework/tools/engstd.py validate --strict
python3 scripts/dev/generate_legacy_checksums.py --check
bash -n scripts/install.sh
cd tests && python3 -m unittest discover -s . -p "test_*.py"
```

Sous Windows, désigner Git Bash pour les tests de `install.sh` :
`ENGSTD_TEST_BASH="C:\Program Files\Git\bin\bash.exe"`. Un test ignoré faute d'outil est `NOT_RUN`, pas réussi.
