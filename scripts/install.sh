#!/usr/bin/env bash
# Installateur du framework engineering-standards (Engineering Standards Platform) dans un projet.
#
# Usage : install.sh [options] <dossier-du-projet>      (aide complète : install.sh --help)
#
# Ce que l'installation ajoute au projet cible :
#   - .claude/skills/<skill>/        skills Claude Code distribuées (liste : integrations/claude-code/integration.yml)
#   - .claude/agents/engineering-framework/, .claude/rules/engineering-framework/
#                                    agents et rules à portée de chemin (mêmes listes)
#   - engineering-framework/         Core, packs, profils d'architecture, moteur engstd, intégrations
#   - engineering-framework/project/ fichiers propres au projet : profil (créé s'il manque, jamais écrasé),
#                                    framework.lock (version installée)
#   - un bloc balisé dans CLAUDE.md et dans .gitignore (le reste de ces fichiers n'est jamais modifié)
#
# Garanties :
#   - un fichier du framework modifié localement n'est jamais écrasé ni supprimé en silence : par défaut,
#     l'installation s'arrête avant toute écriture (voir --on-modified) ;
#   - chaque fichier remplacé est sauvegardé dans engineering-framework/.backups/<horodatage>/ ;
#   - en cas d'échec pendant l'écriture, tout est restauré automatiquement ;
#   - la version installée est verrouillée (framework.lock) : une réinstallation reprend la même version tant que
#     --update n'est pas demandé, et une version majeure n'est franchie qu'avec --allow-major ou --version.
#
# Compatible bash 3.2 (macOS), Linux, Git Bash. Implémentation parallèle : scripts/install.ps1 (même comportement).
#
# Codes retour : 0 succès (ou simulation) ; 1 échec avant toute écriture (téléchargement, intégrité) ;
# 2 usage ou prérequis ; 3 fichiers modifiés localement (--on-modified abort) ; 4 refus de la politique de version ;
# 5 échec pendant l'installation, état initial restauré ; 6 échec de la restauration (intervention manuelle).

set -u
set -o pipefail
# Tri et classes de caractères indépendants de la langue du poste (ordre identique à install.ps1).
export LC_ALL=C

INSTALLER_VERSION="2.1.1"
REPO_URL="https://github.com/suprac0de/engineering-standards.git"
# Miroir du dépôt (option prise en charge, utilisée par les modèles de CI et les tests) : https:// ou file:// seulement.
# La source utilisée est toujours affichée et enregistrée dans le verrou ; --expected-commit en vérifie l'intégrité.
if [ -n "${ENGSTD_INSTALL_REPO_URL:-}" ]; then
  case "$ENGSTD_INSTALL_REPO_URL" in
    https://* | file://*) REPO_URL="$ENGSTD_INSTALL_REPO_URL" ;;
    *) printf 'Erreur : ENGSTD_INSTALL_REPO_URL doit commencer par https:// ou file://\n' >&2; exit 2 ;;
  esac
fi
START_MARK="<!-- engineering-framework:start -->"
END_MARK="<!-- engineering-framework:end -->"
GIT_START="# engineering-framework:start"
GIT_END="# engineering-framework:end"
NL='
'

say() { printf '%s\n' "$*"; }
warn() { printf 'Attention : %s\n' "$*" >&2; }
die() {
  local code="$1"
  shift
  printf 'Erreur : %s\n' "$*" >&2
  exit "$code"
}

usage() {
  cat <<EOF
Installateur engineering-standards $INSTALLER_VERSION

Usage : install.sh [options] <dossier-du-projet>

Version installée
  --version X.Y.Z        installer cette version publiée (tag vX.Y.Z) ; autorise un changement de version majeure
  --ref <branche|tag>    installer une référence git non publiée (tests, préversions)
  --source <dossier>     installer depuis une copie locale du dépôt engineering-standards (hors ligne, tests)
  --update               passer à la dernière version publiée (sans cette option, la version verrouillée
                         dans engineering-framework/project/framework.lock est réinstallée)
  --allow-major          autoriser le passage à une version majeure supérieure (ex. 1.x vers 2.x)
  --expected-commit SHA  refuser l'installation si le commit obtenu n'est pas celui-ci (intégrité)

Contenu
  --packs <liste>        packs technologiques à installer, séparés par des virgules (ex. java/spring-boot),
                         ou « all » (défaut : ceux du verrou, sinon tous)
  --track-project-config versionner engineering-framework/project/ dans git (profil, exceptions, verrou),
                         nécessaire pour exécuter les quality gates en CI

Sécurité
  --dry-run              afficher ce qui serait fait, sans rien modifier
  --on-modified <mode>   fichiers du framework modifiés localement : abort (défaut, rien n'est modifié),
                         keep (les conserver tels quels), overwrite (les remplacer après sauvegarde)
  -h, --help             afficher cette aide

Codes retour : 0 succès ; 1 échec avant écriture ; 2 usage ou prérequis ; 3 fichiers modifiés localement ;
4 politique de version ; 5 échec, état restauré ; 6 échec de la restauration.
EOF
}

# --- Arguments -------------------------------------------------------------------------------------------------
TARGET=""
OPT_VERSION=""
OPT_REF=""
OPT_SOURCE=""
OPT_UPDATE=0
OPT_ALLOW_MAJOR=0
OPT_DRY_RUN=0
OPT_PACKS=""
OPT_ON_MODIFIED="abort"
OPT_TRACK=0
OPT_EXPECTED_COMMIT=""

need_value() {
  [ "$#" -ge 2 ] || die 2 "l'option $1 attend une valeur"
  case "$2" in
    -*) die 2 "l'option $1 attend une valeur (reçu : $2)" ;;
  esac
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --version) need_value "$@"; OPT_VERSION="$2"; shift 2 ;;
    --version=*) OPT_VERSION="${1#*=}"; shift ;;
    --ref) need_value "$@"; OPT_REF="$2"; shift 2 ;;
    --ref=*) OPT_REF="${1#*=}"; shift ;;
    --source) need_value "$@"; OPT_SOURCE="$2"; shift 2 ;;
    --source=*) OPT_SOURCE="${1#*=}"; shift ;;
    --packs) need_value "$@"; OPT_PACKS="$2"; shift 2 ;;
    --packs=*) OPT_PACKS="${1#*=}"; shift ;;
    --on-modified) need_value "$@"; OPT_ON_MODIFIED="$2"; shift 2 ;;
    --on-modified=*) OPT_ON_MODIFIED="${1#*=}"; shift ;;
    --expected-commit) need_value "$@"; OPT_EXPECTED_COMMIT="$2"; shift 2 ;;
    --expected-commit=*) OPT_EXPECTED_COMMIT="${1#*=}"; shift ;;
    --update) OPT_UPDATE=1; shift ;;
    --allow-major) OPT_ALLOW_MAJOR=1; shift ;;
    --dry-run) OPT_DRY_RUN=1; shift ;;
    --track-project-config) OPT_TRACK=1; shift ;;
    -h | --help) usage; exit 0 ;;
    --) shift; [ "$#" -gt 0 ] && { TARGET="$1"; shift; } ;;
    -*) die 2 "option inconnue : $1 (voir --help)" ;;
    *)
      [ -z "$TARGET" ] || die 2 "un seul dossier cible est accepté (reçu : $TARGET et $1)"
      TARGET="$1"
      shift
      ;;
  esac
done
[ "$#" -eq 0 ] || die 2 "argument inattendu : $1"

# --- Validation des entrées ------------------------------------------------------------------------------------
matches() { printf '%s\n' "$1" | grep -Eq "$2"; }
# in_list <liste, une valeur par ligne> <valeur>. Sans tube : avec pipefail, « printf | grep -q » échoue parfois alors que
# la valeur est présente (grep se termine à la première correspondance et printf reçoit SIGPIPE).
in_list() {
  case "$NL$1$NL" in
    *"$NL$2$NL"*) return 0 ;;
  esac
  return 1
}
no_newline() {
  case "$1" in
    *"$NL"*) die 2 "valeur invalide (retour à la ligne) pour $2" ;;
  esac
}
for pair in "TARGET:$TARGET" "--version:$OPT_VERSION" "--ref:$OPT_REF" "--source:$OPT_SOURCE" "--packs:$OPT_PACKS" \
  "--expected-commit:$OPT_EXPECTED_COMMIT"; do
  no_newline "${pair#*:}" "${pair%%:*}"
done

[ -n "$TARGET" ] || { usage >&2; die 2 "dossier du projet manquant"; }
[ -d "$TARGET" ] || die 2 "dossier introuvable : $TARGET"
TARGET="$(cd "$TARGET" && pwd -P)" || die 2 "dossier inaccessible : $TARGET"
[ "$TARGET" != "/" ] || die 2 "refus d'installer à la racine du système de fichiers"

OPT_VERSION="${OPT_VERSION#v}"
if [ -n "$OPT_VERSION" ]; then
  matches "$OPT_VERSION" '^[0-9]+\.[0-9]+\.[0-9]+$' || die 2 "--version attend X.Y.Z (reçu : $OPT_VERSION)"
  [ "${OPT_VERSION%%.*}" -ge 2 ] || die 2 "les versions 1.x s'installent avec l'installateur 1.x (tag v$OPT_VERSION)"
fi
if [ -n "$OPT_REF" ]; then
  matches "$OPT_REF" '^[A-Za-z0-9][A-Za-z0-9._/-]{0,99}$' || die 2 "--ref invalide : $OPT_REF"
  case "$OPT_REF" in *..*) die 2 "--ref invalide : $OPT_REF" ;; esac
fi
n=0
[ -n "$OPT_VERSION" ] && n=$((n + 1))
[ -n "$OPT_REF" ] && n=$((n + 1))
[ -n "$OPT_SOURCE" ] && n=$((n + 1))
[ "$n" -le 1 ] || die 2 "--version, --ref et --source s'excluent mutuellement"
case "$OPT_ON_MODIFIED" in
  abort | keep | overwrite) ;;
  *) die 2 "--on-modified attend abort, keep ou overwrite (reçu : $OPT_ON_MODIFIED)" ;;
esac
if [ -n "$OPT_EXPECTED_COMMIT" ]; then
  matches "$OPT_EXPECTED_COMMIT" '^[0-9a-f]{7,40}$' || die 2 "--expected-commit attend un identifiant de commit hexadécimal"
fi
if [ -n "$OPT_PACKS" ] && [ "$OPT_PACKS" != "all" ]; then
  matches "$OPT_PACKS" '^[a-z0-9-]+/[a-z0-9-]+(,[a-z0-9-]+/[a-z0-9-]+)*$' ||
    die 2 "--packs attend « all » ou une liste langage/pack séparée par des virgules (reçu : $OPT_PACKS)"
fi

# --- Prérequis -------------------------------------------------------------------------------------------------
if [ "${BASH_VERSINFO[0]}" -lt 3 ] || { [ "${BASH_VERSINFO[0]}" -eq 3 ] && [ "${BASH_VERSINFO[1]}" -lt 2 ]; }; then
  die 2 "bash 3.2 ou plus récent est requis (version : $BASH_VERSION)"
fi
for tool in awk sed grep find mktemp cp mv rm mkdir rmdir tr sort date cat wc head tail dirname cmp ln readlink; do
  command -v "$tool" >/dev/null 2>&1 || die 2 "commande requise introuvable : $tool"
done
if [ -z "$OPT_SOURCE" ]; then
  command -v git >/dev/null 2>&1 || die 2 "git est requis pour télécharger le framework (ou utiliser --source)"
fi
if command -v sha256sum >/dev/null 2>&1; then
  SHA_CMD="sha256sum"
elif command -v shasum >/dev/null 2>&1; then
  SHA_CMD="shasum -a 256"
elif command -v openssl >/dev/null 2>&1; then
  SHA_CMD="openssl dgst -sha256 -r"
else
  die 2 "aucun outil SHA-256 trouvé (sha256sum, shasum ou openssl)"
fi
CR="$(printf '\r')"
# Empreinte d'un fichier, retours chariot retirés (un fichier converti en CRLF reste reconnu).
hash_file() { tr -d '\r' <"$1" | $SHA_CMD | awk '{print $1}'; }
# hash_rels <dossier de base> <liste de chemins relatifs> : « empreinte␣␣chemin » pour chaque fichier, en un minimum
# de processus (les chemins relatifs ont été validés : ni espace, ni barre oblique inverse).
hash_rels() {
  local base="$1" list="$2" crs="$TMP/hash.cr" plain="$TMP/hash.plain"
  [ -s "$list" ] || return 0
  # -U : sous Git Bash, grep retire les CR en mode texte et ne trouverait jamais de fichier CRLF (sans effet ailleurs).
  (cd "$base" && tr '\n' '\0' <"$list" | xargs -0 grep -lU "$CR" -- 2>/dev/null) >"$crs" || true
  without "$crs" "$list" >"$plain"
  if [ -s "$plain" ]; then
    # shellcheck disable=SC2086  # SHA_CMD peut contenir des arguments (« shasum -a 256 »)
    (cd "$base" && tr '\n' '\0' <"$plain" | xargs -0 $SHA_CMD) | awk '{print substr($0, 1, 64) "  " substr($0, 67)}'
  fi
  while IFS= read -r rel; do
    printf '%s  %s\n' "$(hash_file "$base/$rel")" "$rel"
  done <"$crs"
}
# without <exclusions> <entrée> : lignes de l'entrée absentes du fichier d'exclusions (comparaison exacte).
without() { awk 'FILENAME == ARGV[1] { skip[$0] = 1; next } !($0 in skip)' "$1" "$2"; }
# invalid_rels <liste> : affiche les chemins refusés (hors des emplacements gérés, remontée, caractères inattendus).
invalid_rels() {
  awk '!/^(engineering-framework|\.claude\/skills|\.claude\/(agents|rules)\/engineering-framework)\/[A-Za-z0-9._@+\/-]+$/ || /\.\./ || /\/\// || /^engineering-framework\/project\//' "$1"
}

TMP="$(mktemp -d "${TMPDIR:-/tmp}/engstd-install.XXXXXX")" || die 2 "impossible de créer un dossier temporaire"
APPLYING=0
# shellcheck disable=SC2317  # appelée par trap
cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT

# --- État du projet cible --------------------------------------------------------------------------------------
FW="$TARGET/engineering-framework"
LOCK="$FW/project/framework.lock"
MANIFEST="$FW/.install-manifest"
AGENTS_REL=".claude/agents/engineering-framework"
RULES_REL=".claude/rules/engineering-framework"
for path in "$FW" "$FW/project" "$TARGET/.claude" "$TARGET/.claude/skills" "$TARGET/.claude/agents" "$TARGET/$AGENTS_REL" \
  "$TARGET/.claude/rules" "$TARGET/$RULES_REL"; do
  [ ! -L "$path" ] || die 2 "${path#"$TARGET"/} est un lien symbolique : refus d'écrire au travers (le remplacer par un dossier)"
done
[ ! -e "$FW" ] || [ -d "$FW" ] || die 2 "engineering-framework existe dans le projet mais n'est pas un dossier"

lock_get() { sed -n "s/^$1:[[:space:]]*\"\{0,1\}\([^\"]*\)\"\{0,1\}[[:space:]]*\$/\1/p" "$LOCK" | head -1; }
LOCK_VERSION=""
LOCK_REF=""
LOCK_COMMIT=""
LOCK_PACKS=""
LOCK_TRACK=""
if [ -f "$LOCK" ]; then
  LOCK_VERSION="$(lock_get version)"
  LOCK_REF="$(lock_get ref)"
  LOCK_COMMIT="$(lock_get commit)"
  LOCK_PACKS="$(lock_get packs)"
  LOCK_TRACK="$(lock_get track_project_config)"
  matches "$LOCK_VERSION" '^[0-9]+\.[0-9]+\.[0-9]+$' || die 2 "framework.lock illisible (version : « $LOCK_VERSION »)"
  [ -z "$LOCK_REF" ] || matches "$LOCK_REF" '^[A-Za-z0-9][A-Za-z0-9._/-]{0,99}$' || die 2 "framework.lock : ref invalide"
  [ -z "$LOCK_COMMIT" ] || [ "$LOCK_COMMIT" = "inconnu" ] || matches "$LOCK_COMMIT" '^[0-9a-f]{7,40}$' ||
    die 2 "framework.lock : commit invalide"
  [ -z "$LOCK_PACKS" ] || [ "$LOCK_PACKS" = "all" ] ||
    matches "$LOCK_PACKS" '^[a-z0-9-]+/[a-z0-9-]+(,[a-z0-9-]+/[a-z0-9-]+)*$' || die 2 "framework.lock : packs invalides"
fi

LEGACY=0
if [ ! -f "$MANIFEST" ] && [ ! -f "$LOCK" ]; then
  for d in policies checklists standards templates architecture quality-gates backend-spring frontend-angular audits; do
    [ -d "$FW/$d" ] && LEGACY=1
  done
  [ -f "$FW/CLAUDE.md" ] && LEGACY=1
fi
FLAT_LEGACY=0
{ [ -f "$TARGET/ENGINEERING-FRAMEWORK.md" ] || { [ -f "$TARGET/policies/security-policy.md" ] &&
  [ -f "$TARGET/checklists/production.md" ]; }; } && FLAT_LEGACY=1

if [ -n "$LOCK_VERSION" ]; then
  INSTALLED="$LOCK_VERSION"
elif [ "$LEGACY" -eq 1 ]; then
  INSTALLED="1.x"
else
  INSTALLED=""
fi

# --- Obtention du framework ------------------------------------------------------------------------------------
KIND=""
REF=""
if [ -n "$OPT_SOURCE" ]; then
  [ -d "$OPT_SOURCE" ] || die 2 "--source : dossier introuvable : $OPT_SOURCE"
  SRC="$(cd "$OPT_SOURCE" && pwd -P)"
  [ "$SRC" != "$TARGET" ] || die 2 "--source et le projet cible sont le même dossier"
  KIND="source"
  REF="local"
  SRC_COMMIT="$(git -C "$SRC" rev-parse HEAD 2>/dev/null || true)"
  matches "${SRC_COMMIT:-x}" '^[0-9a-f]{40}$' || SRC_COMMIT="inconnu"
  SRC_ORIGIN="local"
else
  if [ -n "$OPT_VERSION" ]; then
    KIND="explicit"
    REF="v$OPT_VERSION"
  elif [ -n "$OPT_REF" ]; then
    KIND="ref"
    REF="$OPT_REF"
  elif [ -n "$LOCK_VERSION" ] && [ "$OPT_UPDATE" -eq 0 ]; then
    KIND="locked"
    REF="${LOCK_REF:-v$LOCK_VERSION}"
    [ "$REF" != "local" ] ||
      die 2 "la version verrouillée a été installée depuis une copie locale : préciser --source, --version ou --update"
  else
    LATEST="$(git ls-remote --tags --refs "$REPO_URL" 'v*' 2>/dev/null | awk '{print $2}' | sed 's#^refs/tags/v##' |
      grep -E '^[0-9]+\.[0-9]+\.[0-9]+$' | sort -t. -k1,1n -k2,2n -k3,3n | tail -1)" ||
      LATEST=""
    if [ -n "$LATEST" ]; then
      KIND="latest"
      REF="v$LATEST"
    else
      git ls-remote --heads "$REPO_URL" main >/dev/null 2>&1 || die 1 "dépôt injoignable : $REPO_URL"
      KIND="unreleased"
      REF="main"
      warn "aucune version publiée (tag vX.Y.Z) : installation de la branche main, non reproductible"
    fi
  fi
  say "Téléchargement de $REPO_URL ($REF)…"
  git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$REF" -- "$REPO_URL" "$TMP/src" >/dev/null 2>&1 ||
    die 1 "téléchargement impossible ($REF) depuis $REPO_URL"
  SRC="$TMP/src"
  SRC_COMMIT="$(git -C "$SRC" rev-parse HEAD 2>/dev/null)" || die 1 "commit téléchargé illisible"
  SRC_ORIGIN="$REPO_URL"
fi

# --- Intégrité de la source ------------------------------------------------------------------------------------
[ -f "$SRC/VERSION" ] || die 1 "source invalide : fichier VERSION absent ($SRC)"
SRC_VERSION="$(tr -d ' \r\n' <"$SRC/VERSION")"
matches "$SRC_VERSION" '^[0-9]+\.[0-9]+\.[0-9]+$' || die 1 "source invalide : VERSION « $SRC_VERSION »"
for required in engineering-framework/tools/engstd.py engineering-framework/integrations/claude-code/integration.yml \
  engineering-framework/integrations/claude-code/claude-md-block.md engineering-framework/project/project-profile.yml; do
  [ -f "$SRC/$required" ] || die 1 "source invalide ou version non prise en charge par cet installateur : $required absent"
done
case "$REF" in
  v[0-9]*) [ "$REF" = "v$SRC_VERSION" ] || die 1 "incohérence : le tag $REF contient la version $SRC_VERSION" ;;
esac
if [ -n "$OPT_EXPECTED_COMMIT" ]; then
  case "$SRC_COMMIT" in
    "$OPT_EXPECTED_COMMIT"*) ;;
    *) die 1 "commit obtenu ($SRC_COMMIT) différent du commit attendu ($OPT_EXPECTED_COMMIT)" ;;
  esac
fi
if [ "$KIND" = "locked" ] && [ -n "$LOCK_COMMIT" ] && [ "$LOCK_COMMIT" != "inconnu" ]; then
  case "$REF" in
    v[0-9]*)
      [ "$SRC_COMMIT" = "$LOCK_COMMIT" ] ||
        die 1 "le tag $REF pointe vers $SRC_COMMIT alors que le verrou indique $LOCK_COMMIT : tag déplacé, installation refusée"
      ;;
  esac
fi
if [ -n "$(find "$SRC/engineering-framework" "$SRC/.claude/skills" "$SRC/$AGENTS_REL" "$SRC/$RULES_REL" -type l 2>/dev/null |
  head -1)" ]; then
  die 1 "la source contient des liens symboliques : installation refusée"
fi

# --- Politique de version --------------------------------------------------------------------------------------
version_cmp() { # affiche -1, 0 ou 1
  awk -v a="$1" -v b="$2" 'BEGIN{split(a,x,".");split(b,y,".");for(i=1;i<=3;i++){if(x[i]+0<y[i]+0){print -1;exit}
    if(x[i]+0>y[i]+0){print 1;exit}}print 0}'
}
if [ "$(version_cmp "$INSTALLER_VERSION" "$SRC_VERSION")" = "-1" ]; then
  warn "cet installateur ($INSTALLER_VERSION) est plus ancien que la version à installer ($SRC_VERSION) : il peut en ignorer des fichiers ; le retélécharger, puis relancer"
fi
TRANSITION="installation initiale"
if [ -n "$INSTALLED" ]; then
  if [ "$INSTALLED" = "1.x" ]; then
    INSTALLED_MAJOR=1
    CMP=1
  else
    INSTALLED_MAJOR="${INSTALLED%%.*}"
    CMP="$(version_cmp "$SRC_VERSION" "$INSTALLED")"
  fi
  SRC_MAJOR="${SRC_VERSION%%.*}"
  case "$CMP" in
    0) TRANSITION="réinstallation de $INSTALLED" ;;
    1) TRANSITION="mise à jour $INSTALLED -> $SRC_VERSION" ;;
    -1) TRANSITION="retour arrière $INSTALLED -> $SRC_VERSION" ;;
  esac
  if [ "$KIND" != "explicit" ]; then
    if [ "$CMP" != "0" ] && [ -n "$LOCK_VERSION" ] && [ "$OPT_UPDATE" -eq 0 ]; then
      die 4 "version verrouillée $LOCK_VERSION, source $SRC_VERSION : ajouter --update pour changer de version"
    fi
    if [ "$CMP" = "-1" ]; then
      die 4 "retour arrière $INSTALLED -> $SRC_VERSION refusé : le demander explicitement avec --version $SRC_VERSION"
    fi
    if [ "$SRC_MAJOR" -gt "$INSTALLED_MAJOR" ] && [ "$OPT_ALLOW_MAJOR" -eq 0 ]; then
      die 4 "passage à une version majeure ($INSTALLED -> $SRC_VERSION) : relire docs/getting-started/migration-1.x-to-2.0.md, simuler avec --dry-run, puis relancer avec --allow-major"
    fi
  fi
  [ "$CMP" = "-1" ] && warn "retour arrière demandé explicitement : $INSTALLED -> $SRC_VERSION"
fi

# --- Skills et packs -------------------------------------------------------------------------------------------
INTEGRATION="$SRC/engineering-framework/integrations/claude-code/integration.yml"
yaml_list() { # yaml_list <clé> <fichier> : valeurs « ␣␣- x » sous une clé de premier niveau
  awk -v key="$1" '{sub(/\r$/,"")} /^[A-Za-z_]+:/{inlist=($0 ~ "^" key ":")} inlist && /^  - /{sub(/^  - /,""); print}' "$2"
}
SKILLS="$(yaml_list skills "$INTEGRATION")"
[ -n "$SKILLS" ] || die 1 "integration.yml : aucune skill déclarée"
for skill in $SKILLS; do
  matches "$skill" '^[a-z0-9][a-z0-9-]*$' || die 1 "integration.yml : identifiant de skill invalide : $skill"
  [ -f "$SRC/.claude/skills/$skill/SKILL.md" ] || die 1 "skill déclarée mais absente de la source : $skill"
done
# Agents et rules : listes facultatives (absentes des versions antérieures à 2.1).
AGENTS="$(yaml_list agents "$INTEGRATION")"
for agent in $AGENTS; do
  matches "$agent" '^[a-z0-9][a-z0-9-]*$' || die 1 "integration.yml : identifiant d'agent invalide : $agent"
  [ -f "$SRC/$AGENTS_REL/$agent.md" ] || die 1 "agent déclaré mais absent de la source : $agent"
done
RULES="$(yaml_list rules "$INTEGRATION")"
for rule in $RULES; do
  matches "$rule" '^[a-z0-9][a-z0-9-]*$' || die 1 "integration.yml : identifiant de rule invalide : $rule"
  [ -f "$SRC/$RULES_REL/$rule.md" ] || die 1 "rule déclarée mais absente de la source : $rule"
done

AVAILABLE_PACKS="$(cd "$SRC/engineering-framework/technology-packs" && find . -mindepth 3 -maxdepth 3 -name pack.yml |
  sed -e 's#^\./##' -e 's#/pack\.yml$##' | sort)"
PACKS="${OPT_PACKS:-${LOCK_PACKS:-all}}"
if [ "$PACKS" = "all" ]; then
  SELECTED_PACKS="$AVAILABLE_PACKS"
else
  SELECTED_PACKS="$(printf '%s\n' "$PACKS" | tr ',' '\n' | sort -u)"
  for pack in $SELECTED_PACKS; do
    in_list "$AVAILABLE_PACKS" "$pack" ||
      die 2 "pack inconnu : $pack (disponibles : $(printf '%s' "$AVAILABLE_PACKS" | tr '\n' ' '))"
    grep -q '^status:[[:space:]]*planned' "$SRC/engineering-framework/technology-packs/$pack/pack.yml" &&
      warn "le pack $pack est planifié : il est déclaré mais non fonctionnel"
  done
  PACKS="$(printf '%s' "$SELECTED_PACKS" | tr '\n' ',' | sed 's/,$//')"
fi
TRACK="$OPT_TRACK"
[ "$LOCK_TRACK" = "true" ] && TRACK=1

# --- Liste des fichiers à installer ----------------------------------------------------------------------------
src_of() {
  if [ "$1" = "engineering-framework/VERSION" ]; then printf '%s\n' "$SRC/VERSION"; else printf '%s\n' "$SRC/$1"; fi
}

PLAN="$TMP/plan"
mkdir -p "$PLAN"
(cd "$SRC" && find engineering-framework -type f ! -path 'engineering-framework/project/*' ! -path '*/__pycache__/*' \
  ! -name '*.pyc' ! -path 'engineering-framework/.backups/*' ! -name '.install-manifest' ! -name '.DS_Store' \
  ! -path 'engineering-framework/quality-gates/commands.md' ! -name 'VERSION') >"$PLAN/files.raw"
for pack in $AVAILABLE_PACKS; do
  in_list "$SELECTED_PACKS" "$pack" && continue
  grep -v "^engineering-framework/technology-packs/$pack/" "$PLAN/files.raw" >"$PLAN/files.tmp" || true
  mv "$PLAN/files.tmp" "$PLAN/files.raw"
done
for skill in $SKILLS; do
  (cd "$SRC" && find ".claude/skills/$skill" -type f ! -name '.DS_Store') >>"$PLAN/files.raw"
done
for agent in $AGENTS; do printf '%s/%s.md\n' "$AGENTS_REL" "$agent" >>"$PLAN/files.raw"; done
for rule in $RULES; do printf '%s/%s.md\n' "$RULES_REL" "$rule" >>"$PLAN/files.raw"; done
printf '%s\n' "engineering-framework/VERSION" >>"$PLAN/files.raw"
sort -u "$PLAN/files.raw" >"$PLAN/files"
BAD="$(invalid_rels "$PLAN/files" | head -1)"
[ -z "$BAD" ] || die 1 "nom de fichier inattendu dans la source : $BAD"

# Empreintes de la nouvelle version (VERSION est à la racine de la source).
printf '%s\n' "engineering-framework/VERSION" >"$PLAN/version.rel"
without "$PLAN/version.rel" "$PLAN/files" >"$PLAN/files.src"
hash_rels "$SRC" "$PLAN/files.src" >"$PLAN/new-manifest.tmp"
printf '%s  %s\n' "$(hash_file "$SRC/VERSION")" "engineering-framework/VERSION" >>"$PLAN/new-manifest.tmp"
sort -k2 "$PLAN/new-manifest.tmp" >"$PLAN/new-manifest"
[ "$(wc -l <"$PLAN/new-manifest")" -eq "$(wc -l <"$PLAN/files")" ] || die 1 "calcul des empreintes de la source incomplet"

# Empreintes de référence de l'installation existante : manifeste, sinon empreintes historiques 1.x.
: >"$PLAN/known"
if [ -f "$MANIFEST" ]; then
  grep -E '^[0-9a-f]{64}  ' "$MANIFEST" | tr -d '\r' >"$PLAN/known" || true
elif [ "$LEGACY" -eq 1 ] && [ ! -f "$SRC/scripts/legacy-checksums.txt" ]; then
  die 1 "source sans scripts/legacy-checksums.txt : mise à jour 1.x impossible"
elif [ -f "$SRC/scripts/legacy-checksums.txt" ]; then
  # Aussi sans engineering-framework/ : des skills 1.x peuvent être restées seules dans le projet.
  grep -E '^[0-9a-f]{64}  ' "$SRC/scripts/legacy-checksums.txt" | tr -d '\r' >"$PLAN/known" || true
fi

# Fichiers installés précédemment et absents de la nouvelle version (candidats à la suppression).
awk '{print substr($0, 67)}' "$PLAN/known" | sort -u >"$PLAN/previous.known"
without "$PLAN/files" "$PLAN/previous.known" >"$PLAN/previous.all"
invalid_rels "$PLAN/previous.all" >"$PLAN/previous.bad"
while IFS= read -r rel; do warn "entrée ignorée dans le manifeste : $rel"; done <"$PLAN/previous.bad"
without "$PLAN/previous.bad" "$PLAN/previous.all" >"$PLAN/previous"

# État actuel de chaque chemin concerné : absent, lien, dossier ou fichier (tests intégrés au shell, sans processus).
: >"$PLAN/state"
: >"$PLAN/existing"
for list in "$PLAN/files" "$PLAN/previous"; do
  while IFS= read -r rel; do
    dest="$TARGET/$rel"
    if [ -L "$dest" ]; then
      printf '%s link\n' "$rel" >>"$PLAN/state"
    elif [ -d "$dest" ]; then
      printf '%s dir\n' "$rel" >>"$PLAN/state"
    elif [ -f "$dest" ]; then
      printf '%s file\n' "$rel" >>"$PLAN/state"
      printf '%s\n' "$rel" >>"$PLAN/existing"
    elif [ -e "$dest" ]; then
      printf '%s dir\n' "$rel" >>"$PLAN/state"
    fi
  done <"$list"
done
hash_rels "$TARGET" "$PLAN/existing" >"$PLAN/current"

# Classement : ajout, mise à jour (fichier intact), inchangé, modifié localement, bloqué (dossier), suppression.
awk -v plan="$PLAN" '
  FILENAME == ARGV[1] { known[$0] = 1; next }
  FILENAME == ARGV[2] { cur[substr($0, 67)] = substr($0, 1, 64); next }
  FILENAME == ARGV[3] { st[$1] = $2; next }
  FILENAME == ARGV[4] {
    h = substr($0, 1, 64); r = substr($0, 67)
    if (st[r] == "link") out = "conflict"
    else if (st[r] == "dir") out = "blocked"
    else if (!(r in cur)) out = "add"
    else if (cur[r] == h) out = "same"
    else if ((cur[r] "  " r) in known) out = "update"
    else out = "conflict"
    print r > (plan "/" out); next
  }
  {
    r = $0
    if (!(r in st)) next
    if (st[r] == "file" && ((cur[r] "  " r) in known)) print r > (plan "/delete")
    else print r > (plan "/conflict-delete")
  }
' "$PLAN/known" "$PLAN/current" "$PLAN/state" "$PLAN/new-manifest" "$PLAN/previous"
for category in add update same conflict blocked delete conflict-delete; do
  [ -f "$PLAN/$category" ] || : >"$PLAN/$category"
done

count() { wc -l <"$1" | tr -d ' '; }
N_CONFLICT=$(($(count "$PLAN/conflict") + $(count "$PLAN/conflict-delete")))

# --- Détection de l'outillage du projet (profil et commands.md) ------------------------------------------------
POM=""
for c in "$TARGET/pom.xml" "$TARGET/backend/pom.xml"; do
  [ -f "$c" ] && POM="$c" && break
done
GRADLE=""
for c in "$TARGET/build.gradle" "$TARGET/build.gradle.kts" "$TARGET/backend/build.gradle" "$TARGET/backend/build.gradle.kts"; do
  [ -f "$c" ] && GRADLE="$c" && break
done
PKG=""
for c in "$TARGET/package.json" "$TARGET/frontend/package.json"; do
  [ -f "$c" ] && PKG="$c" && break
done
PACKAGE_MANAGER=""
PKG_DIR=""
if [ -n "$PKG" ]; then
  PKG_DIR="$(dirname "$PKG")"
  PACKAGE_MANAGER="npm"
  [ -f "$PKG_DIR/yarn.lock" ] && PACKAGE_MANAGER="yarn"
  [ -f "$PKG_DIR/pnpm-lock.yaml" ] && PACKAGE_MANAGER="pnpm"
fi
CI_LIST=""
add_ci() { in_list "$CI_LIST" "$1" || CI_LIST="${CI_LIST:+$CI_LIST$NL}$1"; }
for f in "$TARGET"/.github/workflows/*.yml "$TARGET"/.github/workflows/*.yaml; do
  [ -f "$f" ] && add_ci "GitHub Actions (.github/workflows/)"
done
[ -f "$TARGET/.gitlab-ci.yml" ] && add_ci "GitLab CI (.gitlab-ci.yml)"
[ -f "$TARGET/Jenkinsfile" ] && add_ci "Jenkins (Jenkinsfile)"
[ -f "$TARGET/azure-pipelines.yml" ] && add_ci "Azure Pipelines (azure-pipelines.yml)"
[ -f "$TARGET/.circleci/config.yml" ] && add_ci "CircleCI (.circleci/config.yml)"
[ -f "$TARGET/bitbucket-pipelines.yml" ] && add_ci "Bitbucket Pipelines (bitbucket-pipelines.yml)"

first_match() { grep -m1 -oE "$1" "$2" 2>/dev/null | head -1; }
JAVA_VERSION=""
SPRING_BOOT_VERSION=""
BUILD_TOOL=""
if [ -n "$POM" ]; then
  BUILD_TOOL="Maven"
  JAVA_VERSION="$(first_match '<java\.version>[^<]+' "$POM" | sed 's/<java\.version>//')"
  [ -n "$JAVA_VERSION" ] || JAVA_VERSION="$(first_match '<maven\.compiler\.release>[^<]+' "$POM" | sed 's/<maven\.compiler\.release>//')"
  SPRING_BOOT_VERSION="$(grep -A5 'spring-boot-starter-parent' "$POM" | grep -m1 -oE '<version>[^<]+' | sed 's/<version>//')"
elif [ -n "$GRADLE" ]; then
  BUILD_TOOL="Gradle"
  JAVA_VERSION="$(first_match 'JavaLanguageVersion\.of\([0-9]+\)' "$GRADLE" | grep -oE '[0-9]+')"
  [ -n "$JAVA_VERSION" ] || JAVA_VERSION="$(first_match 'sourceCompatibility[^0-9]*[0-9][0-9_.]*' "$GRADLE" |
    grep -oE '[0-9][0-9_.]*$' | tr '_' '.')"
  SPRING_BOOT_VERSION="$(first_match "org\.springframework\.boot['\"]\)?[[:space:]]+version[[:space:]]+['\"][0-9][^'\"]*" "$GRADLE" |
    grep -oE "[0-9][^'\"]*$")"
fi
ANGULAR_VERSION=""
TS_VERSION=""
if [ -n "$PKG" ]; then
  ANGULAR_VERSION="$(first_match '"@angular/core"[[:space:]]*:[[:space:]]*"[^"]+"' "$PKG" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
  TS_VERSION="$(first_match '"typescript"[[:space:]]*:[[:space:]]*"[^"]+"' "$PKG" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
fi
for v in "$JAVA_VERSION" "$SPRING_BOOT_VERSION" "$ANGULAR_VERSION" "$TS_VERSION"; do
  [ -z "$v" ] || matches "$v" '^[0-9A-Za-z._-]{1,40}$' || die 1 "valeur détectée inattendue : $v"
done

# --- Blocs CLAUDE.md et .gitignore -----------------------------------------------------------------------------
BLOCK_FILE="$SRC/engineering-framework/integrations/claude-code/claude-md-block.md"
[ "$(head -1 "$BLOCK_FILE" | tr -d '\r')" = "$START_MARK" ] || die 1 "claude-md-block.md : marqueur de début absent"
[ "$(tail -1 "$BLOCK_FILE" | tr -d '\r')" = "$END_MARK" ] || die 1 "claude-md-block.md : marqueur de fin absent"
GIT_BLOCK_FILE="$PLAN/gitignore-block"
{
  printf '%s\n' "$GIT_START"
  printf '%s\n' "# Engineering Standards Platform : outillage local et rapports générés, hors du dépôt distant."
  printf '%s\n' "# Bloc géré par l'installateur (remplacé à chaque installation) ; le reste du fichier n'est pas modifié."
  for skill in $SKILLS; do printf '.claude/skills/%s/\n' "$skill"; done
  [ -z "$AGENTS" ] || printf '%s/\n' "$AGENTS_REL"
  [ -z "$RULES" ] || printf '%s/\n' "$RULES_REL"
  printf '%s\n' ".claude/settings.local.json"
  printf '%s\n' "engineering-framework/*"
  if [ "$TRACK" -eq 1 ]; then
    printf '%s\n' "# Configuration du projet versionnée : profil, exceptions, verrou."
    printf '%s\n' "!engineering-framework/project/"
  fi
  printf '%s\n' "audits/"
  printf '%s\n' "$GIT_END"
} >"$GIT_BLOCK_FILE"

marker_state() { # marker_state <fichier> <début> <fin> : none | ok | invalid
  [ -f "$1" ] || {
    echo none
    return
  }
  awk -v s="$2" -v e="$3" '{l=$0; sub(/\r$/,"",l); sub(/[ \t]+$/,"",l)} l==s{ns++; if(ne>0) bad=1} l==e{ne++; if(ns==0) bad=1}
    END{ if (ns==0 && ne==0) print "none"; else if (ns==1 && ne==1 && !bad) print "ok"; else print "invalid" }' "$1"
}
block_action() { # décrit l'action sur CLAUDE.md / .gitignore
  if [ -L "$1" ]; then
    echo "symlink"
  elif [ ! -e "$1" ]; then
    echo "create"
  else
    case "$(marker_state "$1" "$2" "$3")" in
      none) echo "append" ;;
      ok) echo "replace" ;;
      *) echo "invalid" ;;
    esac
  fi
}
CLAUDE_ACTION="$(block_action "$TARGET/CLAUDE.md" "$START_MARK" "$END_MARK")"
GITIGNORE_ACTION="$(block_action "$TARGET/.gitignore" "$GIT_START" "$GIT_END")"
[ "$CLAUDE_ACTION" != "invalid" ] || die 2 "CLAUDE.md : marqueurs engineering-framework incomplets ou dupliqués, à corriger à la main"
[ "$GITIGNORE_ACTION" != "invalid" ] || die 2 ".gitignore : marqueurs engineering-framework incomplets ou dupliqués, à corriger à la main"

PROFILE="$FW/project/project-profile.yml"
PROFILE_ACTION="keep"
[ -e "$PROFILE" ] || PROFILE_ACTION="create"

# --- Compte rendu du plan --------------------------------------------------------------------------------------
print_list() { # print_list <titre> <fichier>
  local n
  n="$(count "$2")"
  [ "$n" -gt 0 ] || return 0
  say "$1 ($n) :"
  head -20 "$2" | sed 's/^/  - /'
  [ "$n" -le 20 ] || say "  … et $((n - 20)) autre(s)"
}
say "Projet : $TARGET"
say "Framework : $SRC_VERSION (${REF}, commit $(printf '%s' "$SRC_COMMIT" | cut -c1-12)) — $TRANSITION"
say "Packs : $PACKS"
say "Fichiers du framework : $(count "$PLAN/add") ajout(s), $(count "$PLAN/update") mise(s) à jour, $(count "$PLAN/same") inchangé(s), $(count "$PLAN/delete") suppression(s)"
print_list "Fichiers du framework modifiés localement" "$PLAN/conflict"
print_list "Fichiers retirés de cette version mais modifiés localement" "$PLAN/conflict-delete"
case "$PROFILE_ACTION" in
  create) say "Profil projet : créé (versions détectées renseignées, champs métier et sécurité à compléter)" ;;
  *) say "Profil projet : conservé tel quel" ;;
esac
describe_block() {
  case "$1" in
    create) echo "créé avec le bloc du framework" ;;
    append) echo "bloc ajouté en fin de fichier" ;;
    replace) echo "bloc du framework mis à jour si nécessaire (le reste du fichier est conservé)" ;;
    symlink) echo "lien symbolique, non modifié : ajouter le bloc à la main" ;;
  esac
}
say "CLAUDE.md : $(describe_block "$CLAUDE_ACTION")"
say ".gitignore : $(describe_block "$GITIGNORE_ACTION")"
[ "$FLAT_LEGACY" -eq 0 ] || warn "fichiers d'une toute première installation 1.x détectés à la racine du projet (ENGINEERING-FRAMEWORK.md, policies/, checklists/…) : non gérés par cet installateur, à retirer à la main après vérification"

if [ "$(count "$PLAN/blocked")" -gt 0 ]; then
  print_list "Emplacements de fichiers du framework occupés par un dossier" "$PLAN/blocked"
  if [ "$OPT_DRY_RUN" -eq 0 ]; then
    say "Aucune modification effectuée : déplacer ces dossiers, puis relancer l'installation."
    exit 3
  fi
  say "L'installation réelle s'arrêterait sans rien modifier."
fi
if [ "$N_CONFLICT" -gt 0 ]; then
  case "$OPT_ON_MODIFIED" in
    abort)
      if [ "$OPT_DRY_RUN" -eq 1 ]; then
        say "L'installation réelle s'arrêterait sans rien modifier : choisir --on-modified keep ou overwrite."
      else
        say "Aucune modification effectuée. Comparer ces fichiers à la nouvelle version, puis relancer avec"
        say "--on-modified keep (conserver vos versions) ou --on-modified overwrite (remplacer, après sauvegarde)."
        exit 3
      fi
      ;;
    keep) say "Ces fichiers modifiés seront conservés tels quels (--on-modified keep)." ;;
    overwrite) say "Ces fichiers modifiés seront remplacés après sauvegarde (--on-modified overwrite)." ;;
  esac
fi
if [ "$OPT_DRY_RUN" -eq 1 ]; then
  say "Simulation (--dry-run) : aucune modification effectuée."
  exit 0
fi

# --- Application, avec journal et restauration automatique -----------------------------------------------------
STAMP="$(date -u +%Y%m%d-%H%M%S)"
BACKUP_REL="engineering-framework/.backups/$STAMP"
i=1
while [ -e "$TARGET/$BACKUP_REL" ]; do
  BACKUP_REL="engineering-framework/.backups/$STAMP-$i"
  i=$((i + 1))
done
JOURNAL="$TMP/journal"
: >"$JOURNAL"
OPS=0
FAIL_AFTER="${ENGSTD_INSTALL_FAIL_AFTER:-}" # injection de panne : réservé aux tests de l'installateur
[ -z "$FAIL_AFTER" ] || matches "$FAIL_AFTER" '^[0-9]+$' || FAIL_AFTER=""

rollback() {
  local kind rel backup failed=0 line
  say "Restauration de l'état initial…" >&2
  awk '{a[NR]=$0} END{for(i=NR;i>0;i--) print a[i]}' "$JOURNAL" >"$TMP/journal.rev"
  while IFS= read -r line; do
    kind="${line%% *}"
    rel="${line#* }"
    case "$kind" in
      M)
        backup="${rel#*|}"
        rel="${rel%%|*}"
        if [ -L "$TARGET/$rel" ]; then rm -f "$TARGET/$rel"; fi
        cat "$TARGET/$backup" >"$TARGET/$rel" 2>/dev/null || failed=1
        ;;
      L)
        backup="${rel#*|}"
        rel="${rel%%|*}"
        rm -f "$TARGET/$rel" 2>/dev/null
        ln -s "$backup" "$TARGET/$rel" 2>/dev/null || failed=1
        ;;
      C) rm -f "$TARGET/$rel" 2>/dev/null || failed=1 ;;
      D) rmdir "$TARGET/$rel" 2>/dev/null || true ;;
    esac
  done <"$TMP/journal.rev"
  if [ "$failed" -ne 0 ]; then
    printf 'Erreur : la restauration a échoué ; journal des opérations :\n' >&2
    cat "$JOURNAL" >&2
    exit 6
  fi
}
fail() {
  printf 'Erreur : %s\n' "$*" >&2
  rollback
  printf "État initial restauré ; aucune modification n'a été conservée.\n" >&2
  exit 5
}
# shellcheck disable=SC2317  # appelée par trap
on_signal() {
  if [ "$APPLYING" -eq 1 ]; then
    APPLYING=0
    fail "installation interrompue"
  fi
  exit 130
}
trap on_signal INT TERM HUP

tick() {
  OPS=$((OPS + 1))
  if [ -n "$FAIL_AFTER" ] && [ "$OPS" -ge "$FAIL_AFTER" ]; then
    fail "panne injectée après $OPS opération(s) (ENGSTD_INSTALL_FAIL_AFTER)"
  fi
}
mkdirs() { # crée le dossier relatif et ses parents, en journalisant chaque dossier créé
  local rel="$1" acc="" part rest
  rest="$rel/"
  while [ -n "$rest" ]; do
    part="${rest%%/*}"
    rest="${rest#*/}"
    acc="${acc:+$acc/}$part"
    if [ ! -d "$TARGET/$acc" ]; then
      [ ! -e "$TARGET/$acc" ] || fail "$acc existe et n'est pas un dossier"
      mkdir "$TARGET/$acc" || fail "création impossible : $acc"
      printf 'D %s\n' "$acc" >>"$JOURNAL"
    fi
  done
}
backup_file() { # sauvegarde un fichier existant avant modification ou suppression
  local rel="$1"
  if [ -L "$TARGET/$rel" ]; then
    printf 'L %s|%s\n' "$rel" "$(readlink "$TARGET/$rel")" >>"$JOURNAL"
    return 0
  fi
  mkdirs "$(dirname "$BACKUP_REL/$rel")"
  printf 'C %s\n' "$BACKUP_REL/$rel" >>"$JOURNAL"
  cat "$TARGET/$rel" >"$TARGET/$BACKUP_REL/$rel" || fail "sauvegarde impossible : $rel"
  printf 'M %s|%s\n' "$rel" "$BACKUP_REL/$rel" >>"$JOURNAL"
}
write_file() { # write_file <rel> <fichier contenu> : écrit (remplace) de façon atomique
  local rel="$1" content="$2"
  mkdirs "$(dirname "$rel")"
  if [ -e "$TARGET/$rel" ] || [ -L "$TARGET/$rel" ]; then
    backup_file "$rel"
  else
    printf 'C %s\n' "$rel" >>"$JOURNAL"
  fi
  printf 'C %s\n' "$rel.engstd-tmp" >>"$JOURNAL"
  cp "$content" "$TARGET/$rel.engstd-tmp" || fail "écriture impossible : $rel"
  mv -f "$TARGET/$rel.engstd-tmp" "$TARGET/$rel" || fail "remplacement impossible : $rel"
  tick
}
delete_file() {
  backup_file "$1"
  rm -f "$TARGET/$1" || fail "suppression impossible : $1"
  tick
}

APPLYING=1
mkdirs "engineering-framework/project"
mkdirs "$BACKUP_REL"

cat "$PLAN/add" "$PLAN/update" >"$PLAN/write"
[ "$OPT_ON_MODIFIED" = "overwrite" ] && cat "$PLAN/conflict" >>"$PLAN/write"
while IFS= read -r rel; do
  [ -n "$rel" ] || continue
  write_file "$rel" "$(src_of "$rel")"
done <"$PLAN/write"
cat "$PLAN/delete" >"$PLAN/remove"
[ "$OPT_ON_MODIFIED" = "overwrite" ] && cat "$PLAN/conflict-delete" >>"$PLAN/remove"
while IFS= read -r rel; do
  [ -n "$rel" ] || continue
  delete_file "$rel"
done <"$PLAN/remove"

# Vérification d'intégrité : chaque fichier installé doit correspondre à la source.
if [ "$OPT_ON_MODIFIED" = "keep" ]; then
  without "$PLAN/conflict" "$PLAN/files" >"$PLAN/verify"
else
  cp "$PLAN/files" "$PLAN/verify"
fi
while IFS= read -r rel; do
  if [ ! -f "$TARGET/$rel" ] || [ -L "$TARGET/$rel" ]; then
    fail "fichier manquant après copie : $rel"
  fi
done <"$PLAN/verify"
hash_rels "$TARGET" "$PLAN/verify" >"$PLAN/verify.hash"
MISMATCH="$(awk 'FILENAME == ARGV[1] { want[$0] = 1; next } !($0 in want) { print substr($0, 67); exit }' \
  "$PLAN/new-manifest" "$PLAN/verify.hash")"
[ -z "$MISMATCH" ] || fail "empreinte inattendue après copie : $MISMATCH"
[ "$(wc -l <"$PLAN/verify.hash")" -eq "$(wc -l <"$PLAN/verify")" ] || fail "vérification d'intégrité incomplète"

# Manifeste : fichiers installés ; les fichiers conservés (--on-modified keep) gardent leur empreinte de référence.
{
  printf '%s\n' "# Manifeste d'installation engineering-standards $SRC_VERSION — géré par l'installateur, ne pas modifier."
  printf '%s\n' "# Empreintes SHA-256 (retours chariot retirés) des fichiers installés, pour détecter les modifications locales."
  if [ "$OPT_ON_MODIFIED" = "keep" ]; then
    # Fichiers conservés : leur empreinte de référence (manifeste ou 1.x) est reprise, pour rester signalés.
    awk 'FILENAME == ARGV[1] { kept[$0] = 1; next }
      FILENAME == ARGV[2] { r = substr($0, 67); if (!(r in ref)) ref[r] = $0; next }
      FILENAME == ARGV[3] { r = substr($0, 67); if (!(r in kept)) print; else if (r in ref) print ref[r]; next }
      ($0 in ref) { print ref[$0] }' "$PLAN/conflict" "$PLAN/known" "$PLAN/new-manifest" "$PLAN/conflict-delete"
  else
    cat "$PLAN/new-manifest"
  fi
} >"$PLAN/manifest.out"
write_file "engineering-framework/.install-manifest" "$PLAN/manifest.out"

# Verrou de version.
{
  printf '%s\n' "# Verrou de version du framework engineering-standards — géré par l'installateur, ne pas modifier à la main."
  printf '%s\n' "# Une réinstallation reprend cette version ; pour en changer : --update ou --version (install.sh), -Update ou -Version (install.ps1)."
  printf 'schema_version: 1\n'
  printf 'version: "%s"\n' "$SRC_VERSION"
  printf 'ref: "%s"\n' "$REF"
  printf 'commit: "%s"\n' "$SRC_COMMIT"
  printf 'source: "%s"\n' "$SRC_ORIGIN"
  printf 'packs: "%s"\n' "$PACKS"
  printf 'track_project_config: "%s"\n' "$([ "$TRACK" -eq 1 ] && echo true || echo false)"
  printf 'installed_at: "%s"\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  printf 'installer: "install.sh %s"\n' "$INSTALLER_VERSION"
} >"$PLAN/lock.out"
write_file "engineering-framework/project/framework.lock" "$PLAN/lock.out"

# Profil projet : créé seulement s'il manque, jamais écrasé.
if [ "$PROFILE_ACTION" = "create" ]; then
  cp "$SRC/engineering-framework/project/project-profile.yml" "$PLAN/profile.out"
  set_field() { # remplace la valeur REPLACE_ME d'une clé unique ; les valeurs ont été validées
    [ -n "$2" ] || return 0
    # awk plutôt que sed : octets préservés (CR d'un modèle en CRLF compris, comme install.ps1), y compris sous
    # Git Bash, dont sed et awk retirent les CR en mode texte (BINMODE=3 : lecture binaire ; sans effet ailleurs).
    # La valeur passe par l'environnement : aucun caractère n'y est interprété.
    ENGSTD_FIELD_VALUE="$2" awk -v BINMODE=3 -v key="$1" '
      match($0, "^[ \t]*" key ":[ \t]*\"REPLACE_ME\"") {
        $0 = substr($0, 1, RLENGTH - 12) "\"" ENVIRON["ENGSTD_FIELD_VALUE"] "\"" substr($0, RLENGTH + 1)
      }
      { print }' "$PLAN/profile.out" >"$PLAN/profile.tmp" && mv "$PLAN/profile.tmp" "$PLAN/profile.out"
  }
  if [ -n "$BUILD_TOOL" ]; then
    set_field language "Java"
    set_field build_tool "$BUILD_TOOL"
  fi
  set_field java_version "$JAVA_VERSION"
  set_field spring_boot_version "$SPRING_BOOT_VERSION"
  [ -n "$ANGULAR_VERSION" ] && set_field framework "Angular"
  set_field angular_version "$ANGULAR_VERSION"
  set_field typescript_version "$TS_VERSION"
  set_field package_manager "$PACKAGE_MANAGER"
  if [ -n "$CI_LIST" ]; then
    set_field ci "$(printf '%s' "$CI_LIST" | tr '\n' ',' | sed -e 's/,$//' -e 's/,/, /g')"
  fi
  write_file "engineering-framework/project/project-profile.yml" "$PLAN/profile.out"
fi

# Bloc CLAUDE.md et bloc .gitignore.
apply_block() { # apply_block <fichier relatif> <action> <fichier bloc> <début> <fin>
  local rel="$1" action="$2" block="$3" out="$PLAN/block.out"
  case "$action" in
    symlink) return 0 ;;
    create) cp "$block" "$out" ;;
    append)
      cat "$TARGET/$rel" >"$out"
      [ -z "$(tail -c 1 "$TARGET/$rel")" ] || printf '\n' >>"$out"
      printf '\n' >>"$out"
      cat "$block" >>"$out"
      ;;
    replace)
      # BINMODE=3 : CR des lignes existantes et du bloc conservés sous Git Bash, comme sous Linux et dans install.ps1.
      awk -v BINMODE=3 -v blockfile="$block" -v s="$4" -v e="$5" '
        BEGIN { while ((getline line < blockfile) > 0) text = text line "\n" }
        { l = $0; sub(/\r$/, "", l); sub(/[ \t]+$/, "", l) }
        l == s { printf "%s", text; skip = 1; next }
        l == e { skip = 0; next }
        !skip { print }
      ' "$TARGET/$rel" >"$out"
      ;;
  esac
  if [ "$action" = "replace" ] && cmp -s "$out" "$TARGET/$rel" 2>/dev/null; then
    return 0
  fi
  write_file "$rel" "$out"
}
apply_block "CLAUDE.md" "$CLAUDE_ACTION" "$BLOCK_FILE" "$START_MARK" "$END_MARK"
apply_block ".gitignore" "$GITIGNORE_ACTION" "$GIT_BLOCK_FILE" "$GIT_START" "$GIT_END"

# engineering-framework/quality-gates/commands.md : régénéré à chaque installation depuis l'outillage détecté.
maven_has() { [ -n "$POM" ] && grep -q "$1" "$POM"; }
gradle_has() { [ -n "$GRADLE" ] && grep -qE "$1" "$GRADLE"; }
npm_has_script() { [ -n "$PKG" ] && grep -qE "\"$1\"[[:space:]]*:" "$PKG"; }
{
  echo "# Commandes de quality gate détectées pour ce projet"
  echo
  echo "Fichier généré par l'installateur à partir de ce qui est réellement présent dans ce dépôt ; il est régénéré"
  echo "à chaque installation (l'ancienne version est sauvegardée dans \`engineering-framework/.backups/\`)."
  echo "Les commandes exactes exécutées par le moteur : \`python3 engineering-framework/tools/engstd.py gate --dry-run\`."
  echo "Modèle générique : \`core/quality-gates/commands.example.md\`."
  echo
  if [ -n "$POM" ]; then
    echo "## Backend : Maven"
    echo "Détecté : \`${POM#"$TARGET"/}\`"
    echo "- \`./mvnw -B test\`"
    echo "- \`./mvnw -B verify\`"
    if maven_has "maven-checkstyle-plugin"; then echo "- \`./mvnw -B checkstyle:check\`"; else echo "- maven-checkstyle-plugin absent du pom.xml : l'ajouter pour activer ce contrôle."; fi
    if maven_has "spotbugs-maven-plugin"; then echo "- \`./mvnw -B spotbugs:check\`"; else echo "- spotbugs-maven-plugin absent du pom.xml : l'ajouter pour activer ce contrôle."; fi
    if maven_has "jacoco-maven-plugin"; then echo "- \`./mvnw -B jacoco:report\`"; else echo "- jacoco-maven-plugin absent du pom.xml : l'ajouter pour mesurer la couverture."; fi
    maven_has "spotless-maven-plugin" && echo "- \`./mvnw -B spotless:check\`"
    maven_has "dependency-check-maven" && echo "- \`./mvnw -B org.owasp:dependency-check-maven:check\`"
    echo
  fi
  if [ -n "$GRADLE" ]; then
    echo "## Backend : Gradle"
    echo "Détecté : \`${GRADLE#"$TARGET"/}\`"
    echo "- \`./gradlew test\`"
    echo "- \`./gradlew build\`"
    if gradle_has "checkstyle"; then echo "- \`./gradlew checkstyleMain checkstyleTest\`"; else echo "- plugin checkstyle absent de ${GRADLE#"$TARGET"/} : l'ajouter pour activer ce contrôle."; fi
    if gradle_has "spotbugs"; then echo "- \`./gradlew spotbugsMain\`"; else echo "- plugin spotbugs absent de ${GRADLE#"$TARGET"/} : l'ajouter pour activer ce contrôle."; fi
    if gradle_has "jacoco"; then echo "- \`./gradlew jacocoTestReport\`"; else echo "- plugin jacoco absent de ${GRADLE#"$TARGET"/} : l'ajouter pour mesurer la couverture."; fi
    gradle_has "spotless" && echo "- \`./gradlew spotlessCheck\`"
    echo
  fi
  if [ -z "$POM" ] && [ -z "$GRADLE" ]; then
    echo "## Backend"
    echo "Aucun pom.xml ni build.gradle(.kts) à la racine ou sous backend/ : aucun outil de build backend détecté."
    echo
  fi
  if [ -n "$PKG" ]; then
    case "$PACKAGE_MANAGER" in
      pnpm) INSTALL_CMD="pnpm install --frozen-lockfile"; RUN_PREFIX="pnpm run" ;;
      yarn) INSTALL_CMD="yarn install --frozen-lockfile"; RUN_PREFIX="yarn" ;;
      *) INSTALL_CMD="npm ci"; RUN_PREFIX="npm run" ;;
    esac
    echo "## Frontend : $PACKAGE_MANAGER"
    echo "Détecté : \`${PKG#"$TARGET"/}\`"
    echo "- \`$INSTALL_CMD\`"
    if npm_has_script "lint"; then echo "- \`$RUN_PREFIX lint\`"; else echo "- aucun script « lint » dans package.json : en ajouter un pour activer ce contrôle."; fi
    if npm_has_script "test"; then echo "- \`$RUN_PREFIX test -- --watch=false\` (adapter l'option au lanceur de tests réel)"; else echo "- aucun script « test » dans package.json."; fi
    if npm_has_script "build"; then echo "- \`$RUN_PREFIX build\`"; else echo "- aucun script « build » dans package.json."; fi
    [ -f "$PKG_DIR/tsconfig.json" ] && echo "- \`npx tsc --noEmit\`"
    echo
  else
    echo "## Frontend"
    echo "Aucun package.json à la racine ou sous frontend/ : aucun gestionnaire de paquets frontend détecté."
    echo
  fi
  echo "## CI"
  if [ -n "$CI_LIST" ]; then
    echo "Détectée dans ce dépôt :"
    printf '%s\n' "$CI_LIST" | sed 's/^/- /'
  else
    echo "Aucun fichier de configuration de CI détecté. En ajouter un (modèles : \`engineering-framework/integrations/ci/\`) avant de considérer un contrôle comme appliqué."
  fi
  echo
  echo "## Sécurité et chaîne logicielle (non détectées : à brancher délibérément)"
  echo "- \`python3 engineering-framework/tools/engstd.py gate\` exécute Semgrep, Trivy, Gitleaks, ZAP ou SonarQube s'ils sont installés ; un outil absent donne NOT_RUN."
  echo "- \`trivy image <image:tag>\` pour les images de conteneur."
  echo "- Analyse dynamique uniquement sur une cible autorisée (\`params.dast_target_url\` dans \`engineering-framework/project/quality-gates.yml\`)."
  echo
  echo "## Règles"
  echo "- Épingler les versions des outils en CI."
  echo "- Conserver les rapports lisibles par machine comme artefacts de CI."
  echo "- Bloquer sur des seuils convenus, pas sur chaque avertissement informatif."
  echo "- Ne jamais afficher de secret dans les journaux de CI."
} >"$PLAN/commands.out"
write_file "engineering-framework/quality-gates/commands.md" "$PLAN/commands.out"

# Journal d'installation (non critique) puis fin de la transaction.
{
  echo "Installation engineering-standards : $TRANSITION"
  echo "Date : $(date -u +%Y-%m-%dT%H:%M:%SZ) ; installateur : install.sh $INSTALLER_VERSION"
  echo "Source : $SRC_ORIGIN ($REF, commit $SRC_COMMIT)"
  echo "Packs : $PACKS ; option --on-modified : $OPT_ON_MODIFIED"
  echo "Fichiers sauvegardés ici avant remplacement ou suppression (arborescence relative au projet)."
  echo "Opérations :"
  cat "$JOURNAL"
} >"$TARGET/$BACKUP_REL/install.log" 2>/dev/null || warn "journal d'installation non écrit"
APPLYING=0
trap - INT TERM HUP

say "Installation terminée : engineering-standards $SRC_VERSION dans $TARGET"
say "Sauvegardes et journal : $BACKUP_REL/"
if [ "$OPT_ON_MODIFIED" = "keep" ] && [ "$N_CONFLICT" -gt 0 ]; then
  say "Fichiers modifiés conservés : comparer avec la nouvelle version (dépôt engineering-standards, tag $REF)."
fi
if [ "$PROFILE_ACTION" = "create" ]; then
  say "Compléter les champs métier et sécurité de engineering-framework/project/project-profile.yml (REPLACE_ME)."
elif ! grep -q '^profile_version:[[:space:]]*2' "$PROFILE" 2>/dev/null; then
  say "Profil au format 1.x : voir « python3 engineering-framework/tools/engstd.py profile migrate --output <fichier> »."
fi
PY=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null; then
    PY="$candidate"
    break
  fi
done
if [ -z "$PY" ]; then
  say "Python 3.9+ introuvable : les skills fonctionneront en mode manuel (sans le moteur engstd)."
elif ! "$PY" -c 'import yaml' 2>/dev/null; then
  say "PyYAML absent : le moteur engstd ne pourra pas s'exécuter (installer PyYAML, par exemple « $PY -m pip install --user PyYAML »)."
else
  say "Moteur : $PY engineering-framework/tools/engstd.py --help"
fi
exit 0
