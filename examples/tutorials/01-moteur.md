# Tutoriel 1 — Le moteur seul

**Objectif** : voir ce que le moteur `engstd` sait du projet, sans Claude Code : technologies, risque, contrôles
applicables, quality gate. **Durée** : 10 minutes. **Prérequis** : [tutoriel 0](00-preparer.md).

Dans `~/demo-shop` (`python` ou `py -3` sous Windows) :

## 1. Détecter

```bash
python3 engineering-framework/tools/engstd.py detect
```

**À constater** : deux composants, chacun avec sa version et le statut de prise en charge du pack.

```text
  - backend [backend, pack implemented] : java 17 (supported), spring_boot 4.2.1 (supported)
  - frontend [frontend, pack implemented] : angular 22.3.0 (supported), typescript 6.0.2 (supported) — npm
Niveau de risque : high — politique default (niveau de risque high)
```

Le niveau de risque vient du profil : application exposée sur Internet, données confidentielles (commandes de
clients), données personnelles.

## 2. Vérifier le profil

```bash
python3 engineering-framework/tools/engstd.py profile check
```

**À constater** : `0 erreur(s), 0 champ(s) non renseigné(s)`. Sur votre projet, le profil installé contient des
`REPLACE_ME` : des décisions (criticité, données, exposition) que seule votre équipe peut prendre. Ouvrez
`engineering-framework/project/project-profile.yml` : chaque champ y est commenté.

## 3. Lister les contrôles applicables

```bash
python3 engineering-framework/tools/engstd.py controls
python3 engineering-framework/tools/engstd.py controls --explain
```

**À constater** : `115 contrôle(s) applicable(s) sur 150` (le nombre peut changer d'une version du framework à
l'autre). Avec `--explain`, chaque contrôle donne sa raison, par exemple :

```text
[APPLICABLE] SEC-AUTHZ-002 (critical, manual) — Autorisation au niveau objet (propriété de la ressource)
    pourquoi : composant backend
```

Essayez : remplacez `network_exposure: "internet"` par `"internal"` dans le profil, relancez `controls`, puis
annulez la modification (`git checkout -- engineering-framework/project/project-profile.yml`). Le profil décide de ce qui est exigé.

## 4. Simuler le quality gate

```bash
python3 engineering-framework/tools/engstd.py gate --dry-run
```

**À constater** : les commandes que le gate lancerait (`backend/mvnw -B verify`, `npm audit`…), les vérifications
internes, et la liste des checks qui resteraient `NOT_RUN` avec leur raison : outil absent (`gitleaks`, `semgrep`,
`trivy`), plugin absent du `pom.xml` (Checkstyle, SpotBugs), script npm absent (`lint`). Rien n'est exécuté, aucun
verdict n'est rendu.

## 5. Lancer le quality gate

```bash
python3 engineering-framework/tools/engstd.py gate
```

Il compile et teste le backend, construit et teste le frontend si `node_modules` existe (tutoriel 0), puis écrit un
rapport dans `audits/<date>-quality-gate/` (`report.md`, `report.json`, `report.sarif`).

**À constater** :
- un verdict parmi `GO`, `GO_WITH_CONDITIONS`, `NO_GO` et `INSUFFICIENT_EVIDENCE` ; sur la boutique : `NO_GO`,
  parce que le projet n'a pas de CI (contrôle bloquant `DSO-CI-001`). Les tests, la compilation et le formatage
  passent ;
- chaque check `NOT_RUN` est listé avec sa raison : un check non exécuté n'est jamais compté comme réussi ;
- le gate ne lit pas le code comme le ferait un relecteur : les défauts volontaires de la boutique ne le font pas
  échouer. Les trouver est le travail des audits (tutoriel 4).

Ouvrez `report.md` : c'est ce que lirait un relecteur avant une fusion.

Suite : [tutoriel 2, corriger un bug](02-corriger-un-bug.md).
