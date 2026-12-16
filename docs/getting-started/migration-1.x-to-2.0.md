# Migrer un projet de la 1.x vers la 2.0

La 2.0 est une version majeure : nouvelle organisation du framework (catalogue de contrôles, packs technologiques,
profils d'architecture, moteur `engstd`), nouveau vocabulaire de verdicts, nouveau format de profil projet. Les
chemins 1.x restent disponibles en 2.x sous forme de fichiers de redirection : rien de ce que vos outils ou vos
documents référencent ne disparaît.

Durée typique : quelques minutes pour l'installation, plus le temps de compléter le profil projet au format 2.

## 1. Avant de commencer

- Partir d'une copie de travail git propre : la migration se relit et se défait plus facilement avec `git diff`.
- Une installation 1.x n'a ni verrou (`engineering-framework/project/framework.lock`) ni manifeste. L'installateur la
  reconnaît à ses dossiers (`engineering-framework/policies/`, `checklists/`…) et compare chaque fichier à
  **toutes** les versions 1.x publiées (`scripts/legacy-checksums.txt`, fins de ligne normalisées) : un fichier
  converti en CRLF par git sous Windows n'est pas pris pour une personnalisation.
- Les toutes premières installations 1.x, copiées à plat à la racine du projet (`ENGINEERING-FRAMEWORK.md`,
  `policies/`, `checklists/`… sans dossier `engineering-framework/`), sont seulement **signalées** : l'installateur
  n'y touche pas. Les retirer à la main après avoir vérifié qu'elles ne contiennent rien de propre au projet.

## 2. Simuler

```bash
bash install.sh --dry-run --allow-major /chemin/du/projet
```

```powershell
.\install.ps1 -TargetPath C:\chemin\du\projet -DryRun -AllowMajor
```

La simulation n'écrit rien. Elle affiche la transition (`mise à jour 1.x -> 2.0.0`), les fichiers ajoutés, mis à
jour et supprimés, et surtout la liste des **fichiers du framework modifiés localement**.

Sans `--allow-major`, l'installateur refuse de franchir la version majeure (code retour `4`) : c'est volontaire.

## 3. Installer

Sans personnalisation signalée :

```bash
bash install.sh --allow-major /chemin/du/projet
```

Si des fichiers du framework ont été personnalisés, l'installateur s'arrête sans rien modifier (code retour `3`).
Choisir explicitement :

| Option | Effet |
|---|---|
| `--on-modified abort` (défaut) | rien n'est modifié ; la liste des fichiers concernés est affichée |
| `--on-modified keep` | vos versions sont conservées telles quelles ; elles restent signalées aux installations suivantes |
| `--on-modified overwrite` | vos versions sont remplacées, après sauvegarde dans `engineering-framework/.backups/<horodatage>/` |

Équivalents PowerShell : `-AllowMajor`, `-OnModified keep|overwrite`. Pour reporter une personnalisation dans la
2.0, la méthode la plus sûre est `overwrite`, puis la comparaison avec la sauvegarde : les fichiers 1.x déplacés ne
sont plus que des redirections, et la règle personnalisée doit en général rejoindre le nouvel emplacement (ou devenir
une exception, un contrôle forcé ou un ADR du projet).

Ce que l'installation conserve et modifie :

- **`engineering-framework/project/project-profile.yml` n'est jamais modifié** : le profil 1.x est lu en
  compatibilité par le moteur (voir étape 4).
- **Skills** : les 8 skills 1.x sont remplacées par leur version 2.0 ; 4 skills s'ajoutent (`project-assessment`,
  `performance-audit`, `testing-audit`, `ai-code-challenge`). Les autres skills du projet ne sont pas touchées.
- **Chemins 1.x** (`policies/`, `checklists/`, `templates/`, `standards/`, `architecture/`, `quality-gates/`,
  `backend-spring/`, `frontend-angular/`, `audits/`) : chaque fichier devient une redirection vers son nouvel
  emplacement. Aucun n'est supprimé en 2.x (retrait éventuel annoncé pour une 3.0).
- **`CLAUDE.md` et `.gitignore`** : seul le bloc balisé du framework est remplacé. Le bloc `.gitignore` passe de
  `engineering-framework/` à `engineering-framework/*`, ce qui permet de versionner `engineering-framework/project/`
  avec `--track-project-config` (nécessaire pour exécuter le quality gate en CI).
- **`engineering-framework/project/framework.lock`** est créé : les installations suivantes reprennent cette version
  tant que `--update` ou `--version` n'est pas demandé.
- En cas d'échec pendant l'écriture, tout est restauré automatiquement (code retour `5`).

## 4. Migrer le profil projet

Le moteur lit un profil 1.x (sans `profile_version`) et le signale. Pour obtenir le format 2 :

```bash
python3 engineering-framework/tools/engstd.py profile migrate                       # affiche le résultat
python3 engineering-framework/tools/engstd.py profile migrate --output profil-v2.yml  # l'écrit dans un nouveau fichier
```

`profile migrate` ne modifie jamais le profil d'origine : `--output` refuse un fichier existant sans `--force`. Le
résultat est un profil complet au format 2, **sans les commentaires d'aide** (ils restent dans
`engineering-framework/core/templates/project-profile.yml`), précédé de la liste des points à confirmer. Le relire,
puis remplacer le profil d'origine par un commit dédié.

Correspondances appliquées :

| Profil 1.x | Profil 2 |
|---|---|
| `project.internet_exposed: true` | `project.network_exposure: internet` (à confirmer : c'était la valeur par défaut du modèle 1.x) |
| `project.internet_exposed: false` | `project.network_exposure: internal` (à préciser : `isolated`, `internal` ou `partner`) |
| `architecture.style: layered` ou `hexagonal` | `architecture.internal_structure` reçoit cette valeur ; `architecture.style` reste `REPLACE_ME` (topologie à renseigner : `monolith`, `modular-monolith`, `microservices`, `hybrid`, `serverless`) |
| `stack.deployment` | `deployment` |
| autres champs `project`, `stack`, `security`, `quality`, `ownership` | repris à l'identique |

Nouveaux champs à renseigner : `description`, `application_type`, `users`, `availability_target`,
`environments`, `features`, `ownership.risk_owner`. Tant qu'un champ vaut `REPLACE_ME`, il est **inconnu** et le
moteur le traite de façon prudente (niveau de risque élevé pour ce facteur) : une information manquante ne réduit
jamais les exigences. Vérifier ensuite :

```bash
python3 engineering-framework/tools/engstd.py profile check
python3 engineering-framework/tools/engstd.py controls --explain
```

## 5. Nouveau vocabulaire

La 1.x utilisait trois vocabulaires de verdict selon le document. La 2.0 n'en a plus qu'un, calculé par le moteur :

| Verdict 1.x | Où | Verdict 2.0 |
|---|---|---|
| `APPROVED` | `security-audit`, `full-audit`, modèle de rapport | `GO` |
| `APPROVED WITH CONDITIONS` | idem | `GO_WITH_CONDITIONS` |
| `REJECTED` | idem | `NO_GO` |
| `APPROVE` | procédure de revue de code | `GO` |
| `APPROVE_WITH_COMMENTS` | idem | `GO` si les remarques sont de simples suggestions, `GO_WITH_CONDITIONS` si une suite est attendue |
| `REQUEST_CHANGES` | idem | `NO_GO` |
| `GO` | `release-readiness` | `GO` |
| `GO WITH CONDITIONS` | idem | `GO_WITH_CONDITIONS` (tiret bas) |
| `NO-GO` | idem | `NO_GO` (tiret bas) |
| — | — | `INSUFFICIENT_EVIDENCE` (nouveau) : une preuve exigée manque (check non exécuté, outil absent) |

Précédence : `NO_GO` > `INSUFFICIENT_EVIDENCE` > `GO_WITH_CONDITIONS` > `GO`. Codes retour de `engstd gate` et
`engstd report` : `0` (`GO`, `GO_WITH_CONDITIONS`), `1` (`NO_GO`), `3` (`INSUFFICIENT_EVIDENCE`), `2` (erreur).

Statuts : `PASS` et `FAIL` sont inchangés ; `NOT RUN` devient `NOT_RUN` ; `PARTIAL` disparaît (chaque contrôle a son
propre statut : `FAIL` ou `WARNING` pour la partie en défaut, `NOT_RUN` pour la partie non vérifiée) ; s'ajoutent
`WARNING`, `NOT_APPLICABLE` et `ERROR`. Statuts de finding : `OPEN` (couvre l'ancien « In progress »), `FIXED`,
`ACCEPTED` (sans exception active dans `project/exceptions.yml`, il est traité comme ouvert), `FALSE_POSITIVE`
(justification obligatoire).

Les rapports 1.x existants ne sont pas convertis ; ils restent lisibles tels quels.

## 6. Rapports d'audit

- `full-audit` écrivait un fichier unique `audits/<date-heure>-full-audit.md`. Il écrit désormais un **dossier**
  `audits/<AAAA-MM-JJ-HHMM>-full-audit/` contenant `report.md`, `report.json` et `report.sarif`. Les anciens
  rapports ne sont ni déplacés ni supprimés.
- Il en va de même pour tous les rapports produits par le moteur (`quality-gate`, `security-audit`…) ; un rapport
  existant n'est jamais écrasé.

## 7. Après la migration

- Lire `engineering-framework/CLAUDE.md` (nouvelle carte du framework) et la liste des skills.
- Lancer `python3 engineering-framework/tools/engstd.py gate` pour un premier état des preuves automatisées ;
  s'attendre à `INSUFFICIENT_EVIDENCE` tant que les outils (gitleaks, semgrep, trivy, build) ne sont pas installés.
- Pour la CI : réinstaller avec `--track-project-config`, versionner `engineering-framework/project/` et suivre
  [`integrations/ci/README.md`](../../engineering-framework/integrations/ci/README.md).

## 8. Revenir en arrière

- Avant le commit : `git checkout -- .` et `git clean` sur les fichiers ajoutés (relire la liste d'abord).
- Après le commit : `git revert`. Les fichiers remplacés sont aussi disponibles dans
  `engineering-framework/.backups/<horodatage>/`.
- Réinstaller la 1.x avec l'installateur 2.0 n'est pas pris en charge : `--version 1.x.y` est refusé (code
  retour `2`), et la 1.x n'a pas de version publiée (tag) à désigner.
