# Prise en main

Pour une équipe qui installe le framework dans un projet. Durée : une demi-journée pour un premier état des lieux
exploitable, dont l'essentiel passe à compléter le profil.

Pour essayer d'abord sur un projet qui n'est pas le vôtre : [boutique de démonstration et
tutoriels](../../examples/README.md).

## 1. Installer

Voir le [README](../../README.md#installation). Simuler d'abord (`--dry-run`), puis installer. Pour exécuter le
quality gate en CI plus tard, ajouter `--track-project-config`.

Depuis une installation 1.x : [migration-1.x-to-2.0.md](migration-1.x-to-2.0.md).

## 2. Préparer le moteur

```bash
python3 --version                                   # 3.9 ou plus récent
python3 -m pip install --user -r engineering-framework/tools/requirements.txt
python3 engineering-framework/tools/engstd.py version
```

Sous Windows, `python` ou `py -3` remplace `python3`. Sans Python, les skills fonctionnent en mode manuel et
marquent `NOT_RUN` ce qui exige le moteur.

## 3. Compléter le profil

`engineering-framework/project/project-profile.yml` est la source de vérité du projet. Le modèle commenté explique
chaque champ et où trouver sa valeur. L'installateur a renseigné les versions et les outils détectés ; restent à
décider, par un humain :

- `project` : description, type d'application, criticité métier, classification des données, exposition réseau,
  utilisateurs, disponibilité attendue, multi-tenant, exigences réglementaires, environnements, fonctionnalités
  (`features` : authentification, upload, paiements… liste dans `core/controls/catalog.yml`) ;
- `stack` : persistance, base de données, modèle d'authentification du backend (`auth_model`) ;
- `deployment` : environnement d'exécution, conteneurisation ;
- `architecture` : `style` (topologie) et `internal_structure` ;
- `security` : fournisseur d'identité, stratégie de session ou de jeton, gestionnaire de secrets, données sensibles,
  frontières de confiance ;
- `quality` : politique de couverture, objectifs de performance ;
- `ownership` : responsable technique, approbateurs sécurité et mise en production, responsable des risques.

`REPLACE_ME` signifie « non défini » : le moteur traite un facteur inconnu comme élevé et retient les contrôles
concernés. Remplir le profil réduit donc le bruit, jamais les exigences réelles.

```bash
python3 engineering-framework/tools/engstd.py profile check    # champs manquants ou invalides
python3 engineering-framework/tools/engstd.py detect           # technologies, versions, niveau de risque
python3 engineering-framework/tools/engstd.py controls --explain
```

## 4. Mesurer

```bash
python3 engineering-framework/tools/engstd.py gate
```

Le gate exécute les checks dont les outils sont présents (build, tests, lint, gitleaks, semgrep, trivy…) et écrit un
rapport dans `audits/<AAAA-MM-JJ-HHMM>-quality-gate/`. Au premier passage, `INSUFFICIENT_EVIDENCE` est normal : la
liste des checks `NOT_RUN` indique quoi outiller. `gate --dry-run` affiche les commandes sans les
exécuter : ni rapport, ni verdict.

## 5. Faire l'état des lieux

Dans Claude Code : `/project-assessment` (risque, contrôles applicables, preuves, maturité, plan d'amélioration) ou
`/full-audit` (audit complet backend et frontend). Lire le rapport en entier, pas seulement le verdict : les
hypothèses et les `NOT_RUN` disent ce qui reste à vérifier. Voir [audits](../audits/README.md) et
[maturité](../audits/maturity-assessment.md).

## 6. Travailler au quotidien

- Commencer une tâche par `/development-workflow <la tâche>` : il la classe, choisit les skills et s'arrête quand une
  décision vous revient ([guide](../development-framework/README.md), [exemples](../development-framework/examples.md)).
- Pour écrire du code sans workflow : `/spring-boot-baseline` ou `/angular-baseline`.
- Activer si besoin les confirmations avant une action risquée
  ([hooks et permissions](../development-framework/claude-code.md#hooks)).
- Faire relire chaque changement par `/code-review` (et `/ai-code-challenge` pour du code écrit par un agent), puis
  `/security-audit` si le changement touche l'authentification, l'autorisation ou des données sensibles.
- Corriger un finding retenu avec `/remediate-findings`.
- Avant une mise en production : `/release-readiness`.
- Enregistrer toute dérogation dans `engineering-framework/project/exceptions.yml` : motif, contrôle compensatoire,
  responsable, approbateur, date d'expiration (modèle : `core/templates/exceptions.example.yml`).

## 7. Automatiser

Brancher le quality gate en CI : [CI/CD](../ci-cd/README.md).
