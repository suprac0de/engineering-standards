---
name: standards-maintenance
description: Maintenir le framework engineering-standards lui-même (skill interne, non installé dans les projets) — ajouter ou modifier un contrôle, un check, un pack, un profil d'architecture, mettre à jour une source normative épinglée, préparer une version. À utiliser uniquement dans le dépôt engineering-standards.
---

# Maintenance du framework (interne)

Ce skill ne s'applique que dans le dépôt `engineering-standards` (présence de `VERSION` et de `tests/` à la racine).
Il n'est pas installé dans les projets. Lire `CLAUDE.md` à la racine du dépôt et `CONTRIBUTING.md`.

## Principes
- Une exigence est définie **une seule fois**, dans le catalogue (`engineering-framework/core/controls/`, packs,
  profils). Les politiques, procédures, checklists et skills citent des identifiants de contrôles ; ils n'en
  redéfinissent pas.
- Aucune référence normative sans vérification dans la source officielle épinglée
  (`engineering-framework/core/standards/references.yml`). Ne jamais deviner un identifiant ASVS, CWE ou une fiche
  OWASP ; ne jamais ajouter une fonctionnalité planifiée comme si elle était disponible.
- Un contrôle `status: implemented` doit être vérifiable : un mode de vérification réaliste et, s'il est automatisé,
  un check qui le couvre.
- Compatibilité : ne jamais renommer ni supprimer un identifiant de contrôle publié ; le passer en
  `status: deprecated` avec `replaced_by`. Toute suppression de composant est justifiée dans `CHANGELOG.md`.
- Contenu en français.

## Ajouter ou modifier un contrôle
1. Suivre `docs/controls/adding-a-control.md` (champs, préfixes, applicabilité, vérification, références).
2. Choisir le fichier : Core (`core/controls/<domaine>/`), pack (`technology-packs/<pack>/controls/`) ou profil
   (`architecture-profiles/<profil>/controls/`) ; préfixe d'identifiant réservé à ce propriétaire.
3. Si le contrôle est automatisé : ajouter ou compléter le check (`quality-gates/checks.yml` du Core ou du pack)
   avec `controls: [...]`, la commande sans shell, les codes de sortie et, si besoin, un parser.
4. Valider : `python3 engineering-framework/tools/engstd.py validate --strict`.

## Mettre à jour une source normative
1. Vérifier la nouvelle version dans la source officielle (URL de `references.yml`), jamais de mémoire.
2. Mettre à jour `references.yml` et, s'il existe, le fichier d'identifiants sous `core/standards/data/`
   (extrait de la source officielle, avec la commande ou la procédure d'extraction en commentaire).
3. `engstd validate --strict` signale les références devenues invalides ; corriger chaque contrôle concerné.
4. Une nouvelle édition majeure d'un référentiel est une évolution MINEURE ou MAJEURE du framework selon l'impact sur
   les identifiants (voir `docs/development/versioning.md`).

## Avant de proposer un changement
```bash
python3 engineering-framework/tools/engstd.py validate --strict
cd tests && python3 -m unittest discover -s . -p "test_*.py"
bash -n scripts/install.sh
```
Sous Windows, désigner Git Bash pour les tests de `install.sh` : `ENGSTD_TEST_BASH="C:\Program Files\Git\bin\bash.exe"`.

Puis : entrée dans `CHANGELOG.md` (section de la version en préparation), documentation à jour (`README.md`,
`docs/`), liste des skills synchronisée si un skill change (`.claude/skills/<nom>/`,
`engineering-framework/integrations/claude-code/integration.yml` et `claude-md-block.md`,
`engineering-framework/CLAUDE.md`, `README.md` ; les installateurs lisent la liste dans `integration.yml` ; de même
pour les agents et les rules). Les deux
installateurs évoluent ensemble : une modification de `scripts/install.sh` se reporte dans `scripts/install.ps1`, et
inversement (test de parité).

Rapporter les commandes exécutées et leurs résultats ; ce qui n'a pas été exécuté (par exemple PowerShell, macOS ou
Windows indisponibles localement) est `NOT_RUN`. Ne commiter ni ne publier sans demande explicite.
