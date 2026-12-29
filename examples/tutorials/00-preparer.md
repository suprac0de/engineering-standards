# Tutoriel 0 — Préparer la copie de travail

**Objectif** : une copie de la boutique, hors du dépôt du framework, avec le framework installé comme dans un vrai
projet. **Durée** : 10 minutes, plus le premier téléchargement de Maven et des paquets npm.

Pourquoi une copie : les tutoriels modifient le code, et Claude Code lit le `CLAUDE.md` de tous les dossiers
parents. Ouvert dans le dépôt du framework, il suivrait les consignes de maintenance du framework, pas celles d'un
projet.

## 1. Copier la boutique et en faire un dépôt git

Depuis le dossier où vous avez cloné `engineering-standards` :

```bash
FRAMEWORK="$PWD"
cp -r examples/demo-shop ~/demo-shop
cd ~/demo-shop
git init -q && git add -A && git commit -qm "Boutique de démonstration"
```

```powershell
$Framework = (Get-Location).Path
Copy-Item -Recurse examples\demo-shop "$HOME\demo-shop"
Set-Location "$HOME\demo-shop"
git init -q; git add -A; git commit -qm "Boutique de démonstration"
```

Si git refuse de commiter, configurez d'abord votre identité (`git config --global user.name` et `user.email`).

## 2. Installer le framework

L'installation se fait depuis votre clone (`--source`), c'est-à-dire la version pour laquelle ces tutoriels sont
écrits. Sur un vrai projet, l'installateur télécharge la dernière version publiée ([README](../../README.md#installation)).

```bash
bash "$FRAMEWORK/scripts/install.sh" --source "$FRAMEWORK" .
```

```powershell
& "$Framework\scripts\install.ps1" -TargetPath . -Source $Framework
```

Si PowerShell refuse d'exécuter le script (stratégie d'exécution), lancez-le pour cette fois seulement :
`powershell -ExecutionPolicy Bypass -File "$Framework\scripts\install.ps1" -TargetPath . -Source $Framework`.

**À constater** :
- l'installateur annonce les fichiers ajoutés, puis « Profil projet : conservé tel quel ». La boutique est livrée
  avec un profil rempli, que l'installateur n'écrase jamais ;
- il crée `CLAUDE.md` et `.gitignore` avec un bloc délimité, et ajoute les skills, agents et rules sous `.claude/`.

Commitez l'installation, pour que les tutoriels suivants montrent seulement leurs propres changements :

```bash
git add -A && git commit -qm "Installation du framework"
```

## 3. Préparer les outils

```bash
python3 -m pip install --user -r engineering-framework/tools/requirements.txt   # PyYAML
python3 engineering-framework/tools/engstd.py version
./backend/mvnw -q -f backend/pom.xml test       # Windows : .\backend\mvnw.cmd -q -f backend\pom.xml test
npm --prefix frontend ci
npm --prefix frontend test -- --watch=false
```

Sous Windows, `python` ou `py -3` remplace `python3`. Toutes les commandes des tutoriels se lancent depuis la racine
de la boutique, une à la fois, comme le demandent les règles du framework à Claude Code. Le premier `mvnw` télécharge Maven et les dépendances : 24
tests réussis côté backend, 13 côté frontend. Si ces tests échouent, corrigez d'abord votre environnement (version de
Java ou de Node.js) : les tutoriels supposent un point de départ où tout passe.

## 4. Ouvrir Claude Code

```bash
claude
```

Dans le dossier `~/demo-shop`, jamais dans le clone du framework. Tapez `/` : les skills du framework
(`development-workflow`, `security-audit`…) apparaissent dans la liste. Si elles n'y sont pas, quittez et relancez
Claude Code : il ne voit les skills ajoutées qu'au démarrage.

Suite : [tutoriel 1, le moteur seul](01-moteur.md).

## Recommencer à zéro
Supprimez `~/demo-shop` et reprenez à l'étape 1. Pour annuler seulement le dernier tutoriel :
`git reset --hard && git clean -fd` dans `~/demo-shop` (cette commande efface vos modifications non commitées).
