# Versionnage et compatibilité

Ce document fixe la façon dont le framework est versionné, ce qu'une version garantit aux projets qui l'utilisent, et
la procédure de publication. Il concerne les mainteneurs du dépôt et les équipes qui adoptent le framework.

## 1. Numéro de version

Le framework suit le [versionnage sémantique](https://semver.org/lang/fr/) : `MAJEURE.MINEURE.CORRECTIF`.

- Source de vérité : le fichier `VERSION` à la racine du dépôt. Il est installé dans les projets sous
  `engineering-framework/VERSION`.
- Le même numéro figure dans `ENGINE_VERSION` (`engineering-framework/tools/lib/engstd/__init__.py`) et dans la
  version des installateurs (`INSTALLER_VERSION` dans `scripts/install.sh`, `$InstallerVersion` dans
  `scripts/install.ps1`). `tests/test_versioning.py` vérifie que les quatre valeurs sont identiques et que
  `CHANGELOG.md` contient une section pour cette version.
- Une version publiée est un tag git `vX.Y.Z` posé sur un commit dont le fichier `VERSION` contient `X.Y.Z`.
  L'installateur refuse un tag dont le contenu ne correspond pas.
- **Un tag publié n'est jamais déplacé ni supprimé.** Les projets verrouillent le commit du tag : un tag déplacé est
  détecté et l'installation refusée, par l'installateur comme par les modèles de CI.

## 2. Ce que chaque niveau de version peut changer

| Niveau | Exemples | Effet attendu sur un projet qui met à jour |
|---|---|---|
| **Correctif** | correction de documentation, de libellé, de référence normative ; correction d'un bug du moteur ou d'un installateur sans changement de sémantique | aucun changement de verdict, sauf correction d'un résultat faux (signalée dans `CHANGELOG.md`) |
| **Mineure** | nouveaux contrôles, checks, packs, profils d'architecture, commandes ou options ; nouvelle skill ; passage d'un pack de `planned` à `implemented` | les verdicts peuvent changer (un nouveau contrôle peut exiger une preuve) : la section « Effet sur les verdicts » du `CHANGELOG.md` l'indique |
| **Majeure** | tout changement incompatible listé au §3 | migration documentée dans `docs/getting-started/` ; l'installateur exige `--allow-major` |

## 3. Engagements de compatibilité au sein d'une version majeure

Pendant toute la série 2.x :

- **Identifiants de contrôle** : jamais supprimés, réutilisés ni renumérotés. Un contrôle retiré passe au statut
  `deprecated` avec `replaced_by`.
- **Chemins 1.x** : les fichiers de redirection restent en place (décision D3 de l'architecture cible).
- **Moteur** : commandes, options, codes retour (`0`, `1`, `2`, `3`) et vocabulaire (statuts, verdicts, sévérités)
  restent valables. Une option peut être ajoutée, pas retirée.
- **Fichiers du projet** : un profil au format 2, `exceptions.yml`, `approvals.yml`, `quality-gates.yml`,
  `architecture-rules.yml`, les fichiers d'évaluations et de findings valides restent valides. Les schémas peuvent
  accepter de nouveaux champs facultatifs, jamais en exiger de nouveaux.
- **Rapports** : `report.json` garde ses champs ; de nouveaux champs peuvent apparaître. `schema_version` change si
  la structure change de façon incompatible, ce qui n'arrive qu'en version majeure.
- **Installateurs** : options et codes retour conservés ; `install.sh` et `install.ps1` restent équivalents.
- **Python** : la version minimale du moteur (3.9 en 2.x) n'est relevée qu'en version majeure.

Est donc incompatible, et réservé à une version majeure : supprimer un chemin 1.x, retirer une commande, une option ou
un code retour, changer le sens d'un verdict ou d'un statut, exiger un nouveau champ dans un fichier du projet,
retirer une skill distribuée, relever la version minimale de Python.

## 4. Verrou par projet

L'installateur enregistre la version installée dans `engineering-framework/project/framework.lock` (version, tag,
commit, source, packs, choix `--track-project-config`). Ce fichier est géré par l'installateur : ne pas le modifier à
la main.

| Situation | Commande | Résultat |
|---|---|---|
| Première installation | `install.sh <projet>` | dernière version publiée ; sans tag publié, la branche `main`, signalée comme non reproductible |
| Réinstallation | `install.sh <projet>` | **la version du verrou**, même si une version plus récente existe ; un retour arrière n'est jamais implicite |
| Mise à jour | `install.sh --update <projet>` | dernière version publiée ; si elle appartient à une version majeure supérieure, refus (code `4`) : ajouter `--allow-major`, ou viser une version de la même série avec `--version X.Y.Z` |
| Changement de version majeure | `install.sh --update --allow-major <projet>` | dernière version publiée |
| Version précise | `install.sh --version X.Y.Z <projet>` | cette version, y compris en arrière ou d'une autre version majeure (choix explicite) |
| Référence non publiée | `install.sh --ref <branche\|tag> <projet>` | préversion ou test ; non reproductible si c'est une branche |
| Copie locale | `install.sh --source <dossier> <projet>` | hors ligne ou tests ; le verrou indique `ref: local` et les modèles de CI le refusent |
| Contrôle d'intégrité | `--expected-commit <sha>` | refus si le commit obtenu diffère |

Équivalents PowerShell : `-Update`, `-AllowMajor`, `-Version`, `-Ref`, `-Source`, `-ExpectedCommit`.

Un tag dont le commit ne correspond plus à celui du verrou est refusé. Versionner `engineering-framework/project/`
(option `--track-project-config`) permet à toute l'équipe et à la CI d'utiliser exactement la même version.

## 5. Publier une version

1. Vérifier que la CI est verte sur le commit à publier (Linux, macOS, Windows, Python 3.9 et 3.13).
2. Mettre à jour `VERSION`, `ENGINE_VERSION` et les deux versions d'installateur.
3. Dans `CHANGELOG.md`, renommer la section « Non publié » en `## [X.Y.Z] — AAAA-MM-JJ`, avec, si besoin, la section
   « Effet sur les verdicts » et les étapes de migration. Exception : la 2.0.0, préparée avec `VERSION` déjà à
   `2.0.0`, a directement sa section `## [2.0.0] — non publiée (en préparation)` ; remplacer cette mention par la
   date de publication.
4. Si des fichiers distribués ont été ajoutés ou retirés, vérifier la liste des redirections et les tests
   d'installateurs.
5. Relancer les tests ; fusionner dans `main`.
6. Poser le tag annoté `vX.Y.Z` sur le commit fusionné et le pousser. Ne jamais le déplacer ensuite : une correction
   devient la version suivante.

Une version majeure demande en plus un guide de migration dans `docs/getting-started/` et l'annonce des retraits.
