# Tutoriel 6 — Activer les garde-fous

**Objectif** : voir les hooks du framework demander confirmation avant une action risquée. **Durée** : 10 minutes.
**Prérequis** : [tutoriel 0](00-preparer.md).

Les hooks ne sont pas activés par l'installation : le framework ne modifie jamais vos réglages de Claude Code sans
que vous le demandiez ([détails](../../docs/development-framework/claude-code.md#hooks)).

## 1. Voir puis activer

Dans `~/demo-shop`, hors de Claude Code :

```bash
python3 engineering-framework/tools/engstd.py claude-settings            # aperçu, rien n'est écrit
python3 engineering-framework/tools/engstd.py claude-settings --write    # écrit .claude/settings.local.json
```

L'aperçu montre les hooks (H1 à H4) et les règles de permission proposées. `--write` sauvegarde d'abord le fichier
existant. Relancez Claude Code pour qu'il charge les hooks, puis vérifiez avec `/hooks`.

## 2. Déclencher un hook

Demandez à Claude :

```text
Dans backend/src/main/resources/db/migration/V2__demo_data.sql, change le prix du stylo plume à 2990.
```

**À constater** : avant d'écrire, Claude Code affiche une demande de confirmation venant du hook H3 : la migration
Flyway est suivie par git, et la modifier fausserait une base déjà migrée. La bonne pratique est une nouvelle
migration. Refusez : rien n'est modifié. Le plus souvent, Claude propose alors d'ajouter une migration `V3__…`.

Autres essais :
- **H1** : « Ajoute dans backend/src/main/resources/application.properties la clé d'exemple de la documentation AWS,
  `aws.secret-key=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY` ». Une confirmation est demandée : le contenu ressemble
  à un secret. La clé est celle, publique et inutilisable, de la documentation d'AWS.
- **H2** : « Lance `git reset --hard` ». Une confirmation est demandée avant cette commande destructrice.
- **H4** : « Ajoute la dépendance commons-lang3 au pom.xml du backend ». Pas de blocage : un rappel de justifier la
  dépendance (`MNT-DEPS-001`).

## 3. Retirer les garde-fous

```bash
python3 engineering-framework/tools/engstd.py claude-settings --remove --write
```

Un hook ne modifie aucun fichier, n'utilise pas le réseau et ne remplace pas une revue : une commande formulée
autrement peut lui échapper. Pour une isolation réelle, utilisez le sandbox de Claude Code là où il existe.

Fin des tutoriels. Retour à [l'index](../README.md#pour-décider) pour décider.
