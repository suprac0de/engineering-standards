"""Hooks Claude Code du framework engineering-standards (bibliothèque standard Python seulement).

Usage : engstd_hook.py pre-tool-use | post-tool-use   (entrée JSON de Claude Code sur l'entrée standard)

PreToolUse (Write, Edit, Bash, PowerShell) : demande de confirmation (`ask`), avec sa raison, pour
  H1 un contenu qui ressemble à un secret — formats reconnaissables seulement ; le secret n'est jamais recopié ;
  H2 une commande destructrice — git push forcé ou suppression d'une branche principale, git reset --hard,
     git clean -f, git branch -D, suppression récursive hors dossier temporaire, flyway clean, liquibase drop-all,
     DROP ou TRUNCATE passé à un client SQL ;
  H3 un fichier protégé — décisions humaines du projet (approvals.yml, exceptions.yml), fichier installé du
     framework, migration Flyway versionnée déjà suivie par git.
PostToolUse (Write, Edit) :
  H4 rappel en contexte après la modification d'un manifeste de dépendances, sans blocage.

Propriétés : aucune écriture de fichier ni accès réseau ; la seule commande lancée est `git ls-files` (lecture, délai
de 3 secondes) pour H3. Rien n'est affiché quand il n'y a rien à signaler (code 0). Une entrée invalide ou une erreur
interne est écrite sur la sortie d'erreur avec le code 1, que Claude Code affiche comme un échec non bloquant : un
contrôle non exécuté n'est jamais présenté comme réussi. La décision est toujours `ask` : un humain tranche.

Ces hooks ne sont pas une frontière de sécurité : une commande peut être écrite de façon à leur échapper.
Documentation : integrations/claude-code/README.md.
"""

import json
import os
import posixpath
import re
import shlex
import subprocess
import sys

EVENTS = {"pre-tool-use": "PreToolUse", "post-tool-use": "PostToolUse"}
FILE_TOOLS = ("Write", "Edit")
SHELL_TOOLS = ("Bash", "PowerShell")
PREFIX = "engineering-standards"

# H1 — formats de secrets reconnaissables. Liste volontairement plus étroite que celle du masquage des rapports
# (tools/lib/engstd/redact.py) : une demande de confirmation à chaque `password=` écrit serait du bruit.
SECRET_PATTERNS = [
    ("clé privée", re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----")),
    ("clé d'accès AWS", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("jeton GitHub", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("jeton GitLab", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}")),
    ("jeton Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("clé d'API Google", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("clé secrète Stripe", re.compile(r"\b[rs]k_live_[0-9A-Za-z]{16,}")),
    # Mot de passe littéral dans une URL de connexion ; une variable ou un gabarit (${…}, <…>, %…%) n'est pas signalé.
    ("chaîne de connexion avec mot de passe",
     re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s:/@'\"]+:[^\s/@'\"$<{%*][^\s/@'\"]*@", re.I)),
]

PROTECTED_DECISIONS = ("engineering-framework/project/approvals.yml", "engineering-framework/project/exceptions.yml")
MANIFEST = "engineering-framework/.install-manifest"
FLYWAY_VERSIONED = re.compile(r"(^|/)V[0-9][0-9._]*__[^/]*\.sql$", re.I)
DEPENDENCY_MANIFESTS = ("pom.xml", "build.gradle", "build.gradle.kts", "package.json", "libs.versions.toml")

PROTECTED_BRANCHES = ("main", "master", "develop", "trunk")
SQL_CLIENTS = ("psql", "mysql", "mariadb", "sqlcmd", "sqlplus", "sqlite3", "mongosh", "mongo", "clickhouse-client")
SQL_DESTRUCTIVE = re.compile(r"(?i)\b(?:drop\s+(?:table|database|schema|view|index)|truncate)\b")
SHELLS = ("bash", "sh", "zsh", "dash", "pwsh", "powershell")
WRAPPERS = ("sudo", "doas", "command", "nohup", "time", "exec")
PS_REMOVE = ("remove-item", "rm", "del", "ri", "rd", "rmdir", "erase")
TEMP_PREFIXES = ("/tmp/", "/var/tmp/", "/private/tmp/", "/private/var/folders/", "/var/folders/", "$tmpdir", "${tmpdir}",
                 "$tmp", "${tmp}", "$temp", "${temp}", "$env:temp", "$env:tmp", "%temp%", "%tmp%")


# --- Chemins ---------------------------------------------------------------------------------------------------
def _windows(path):
    return bool(re.match(r"^[A-Za-z]:([\\/]|$)", path or ""))


def _normalize(path, windows):
    text = (path or "").replace("\\", "/")
    if windows:
        match = re.match(r"^/([A-Za-z])(/.*)?$", text)  # forme Git Bash : /c/projet
        if match:
            text = match.group(1) + ":" + (match.group(2) or "/")
        if re.match(r"^[A-Za-z]:", text):
            text = text[0].upper() + text[1:]
    text = posixpath.normpath(text) if text else text
    return text.rstrip("/") if len(text) > 1 else text


def relative_to(path, root):
    """Chemin relatif de `path` dans `root` (séparateurs `/`), ou None s'il est hors du projet."""
    if not path or not root:
        return None
    windows = _windows(path) or _windows(root)
    if not (os.path.isabs(path) or path.startswith("/") or _windows(path)):
        path = root.rstrip("/\\") + "/" + path
    target, base = _normalize(path, windows), _normalize(root, windows)
    if windows:
        target_cmp, base_cmp = target.lower(), base.lower()
    else:
        target_cmp, base_cmp = target, base
    if target_cmp == base_cmp:
        return ""
    if target_cmp.startswith(base_cmp.rstrip("/") + "/"):
        return target[len(base.rstrip("/")) + 1:]
    return None


# --- H1 : secrets ----------------------------------------------------------------------------------------------
def secret_kinds(text):
    if not isinstance(text, str) or not text:
        return []
    return [label for label, pattern in SECRET_PATTERNS if pattern.search(text)]


# --- H2 : commandes destructrices ------------------------------------------------------------------------------
def _segments(command):
    return [part for part in re.split(r"\s*(?:\|\||&&|[;|&\n])\s*", command) if part.strip()]


def _tokens(segment, powershell):
    try:
        tokens = shlex.split(segment, posix=not powershell)
    except ValueError:
        tokens = segment.split()
    if powershell:
        tokens = [t[1:-1] if len(t) > 1 and t[0] == t[-1] and t[0] in "'\"" else t for t in tokens]
    while tokens and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[0]) or tokens[0] in WRAPPERS
                      or (tokens[0] == "env")):
        tokens = tokens[1:]
        while tokens and tokens[0].startswith("-") and tokens[0] != "-":
            tokens = tokens[1:]
    return tokens


def _program(token):
    name = re.split(r"[\\/]", token)[-1].lower()
    return name[:-4] if name.endswith(".exe") else name


def _short_flags(tokens):
    """Lettres des options courtes groupées (-xdf) ; les options longues sont rendues telles quelles."""
    letters = set()
    for token in tokens:
        if re.match(r"^-[A-Za-z]+$", token):
            letters.update(token[1:])
    return letters


def _git_reasons(args):
    # Options globales de git avant la sous-commande (-C dossier, -c clé=valeur, --no-pager…).
    index = 0
    while index < len(args) and args[index].startswith("-"):
        index += 2 if args[index] in ("-C", "-c") else 1
    if index >= len(args):
        return []
    sub, rest = args[index], args[index + 1:]
    reasons = []
    if sub == "push":
        if any(a == "--force" or a.startswith("--force-with-lease") for a in rest) or "f" in _short_flags(rest) or \
                any(a.startswith("+") for a in rest):
            reasons.append("git push forcé : réécrit l'historique distant")
        deleting = "--delete" in rest or "d" in _short_flags(rest)
        if any((deleting and a in PROTECTED_BRANCHES) or a.lstrip(":") in PROTECTED_BRANCHES and a.startswith(":")
               for a in rest):
            reasons.append("suppression d'une branche principale distante")
    elif sub == "reset" and "--hard" in rest:
        reasons.append("git reset --hard : modifications locales perdues")
    elif sub == "clean" and ("--force" in rest or "f" in _short_flags(rest)):
        reasons.append("git clean forcé : fichiers non suivis supprimés")
    elif sub == "branch":
        flags = _short_flags(rest)
        if "D" in flags:
            reasons.append("git branch -D : branche supprimée même non fusionnée")
        elif ("d" in flags or "--delete" in rest) and any(a in PROTECTED_BRANCHES for a in rest):
            reasons.append("suppression d'une branche principale")
    return reasons


def _temporary(target):
    lowered = target.replace("\\", "/").lower()
    return lowered.startswith(TEMP_PREFIXES) or "/appdata/local/temp/" in lowered


def _removal_reasons(program, args, powershell):
    targets = [a for a in args if not a.startswith("-") and not (powershell and a.startswith("/"))]
    if program == "rm" and not powershell:
        recursive = "--recursive" in args or {"r", "R"} & _short_flags(args)
    elif program in PS_REMOVE and powershell:
        recursive = any(len(a) > 1 and "-recurse".startswith(a.lower()) and a.lower() != "-" for a in args) or \
            {"r", "R"} & _short_flags(args) or any(a.lower() == "/s" for a in args)
    else:
        return []
    if recursive and targets and not all(_temporary(t) for t in targets):
        return ["suppression récursive hors dossier temporaire"]
    return []


def command_reasons(command, powershell=False, depth=0):
    if not isinstance(command, str) or not command.strip():
        return []
    reasons = []
    sql_client = False
    for segment in _segments(command):
        tokens = _tokens(segment, powershell)
        if not tokens:
            continue
        program, args = _program(tokens[0]), tokens[1:]
        lowered = [a.lower() for a in args]
        if program == "git":
            reasons += _git_reasons(args)
        reasons += _removal_reasons(program, args, powershell)
        if program == "flyway" and "clean" in lowered or any(a in ("flyway:clean", "flywayclean") for a in lowered):
            reasons.append("flyway clean : toutes les tables du schéma supprimées")
        if program == "liquibase" and any(a in ("drop-all", "dropall") for a in lowered):
            reasons.append("liquibase drop-all : toutes les tables du schéma supprimées")
        if program in SQL_CLIENTS:
            sql_client = True
        if program in SHELLS and depth < 2:
            for flag in ("-c", "-command", "-commandwithargs"):
                if flag in lowered and lowered.index(flag) + 1 < len(args):
                    inner = args[lowered.index(flag) + 1]
                    reasons += command_reasons(inner, program in ("pwsh", "powershell"), depth + 1)
    if sql_client and SQL_DESTRUCTIVE.search(command):
        reasons.append("DROP ou TRUNCATE passé à un client SQL")
    return list(dict.fromkeys(reasons))


# --- H3 : fichiers protégés ------------------------------------------------------------------------------------
def _installed_files(root):
    try:
        with open(os.path.join(root, *MANIFEST.split("/")), encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except OSError:
        return set()
    return set(line[66:].strip() for line in lines if re.match(r"^[0-9a-f]{64}  ", line))


def _git_tracked(root, rel):
    """True si git suit le fichier, False sinon, None si on ne peut pas le savoir."""
    environment = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    try:
        result = subprocess.run(["git", "ls-files", "--error-unmatch", "--", rel], cwd=root, env=environment,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode == 0:
        return True
    return False if result.returncode == 1 else None


def protected_reasons(rel, root):
    if rel is None:
        return []
    if rel in PROTECTED_DECISIONS:
        return ["%s enregistre des décisions humaines (approbations, exceptions de risque)" % rel]
    if rel in _installed_files(root):
        return ["%s est un fichier installé du framework : la prochaine mise à jour le signalera comme modifié ; "
                "préférer la configuration du projet (engineering-framework/project/)" % rel]
    if FLYWAY_VERSIONED.search(rel) and os.path.isfile(os.path.join(root, *rel.split("/"))):
        tracked = _git_tracked(root, rel)
        if tracked:
            return ["%s est une migration versionnée déjà suivie par git : ne jamais la modifier une fois appliquée, "
                    "en ajouter une nouvelle" % rel]
        if tracked is None:
            return ["%s est une migration versionnée existante (suivi git non vérifié) : ne jamais la modifier une fois "
                    "appliquée" % rel]
    return []


# --- Événements ------------------------------------------------------------------------------------------------
def pre_tool_use(tool, tool_input, root):
    reasons = []
    if tool in FILE_TOOLS:
        path = tool_input.get("file_path")
        text = tool_input.get("content") if tool == "Write" else tool_input.get("new_string")
        kinds = secret_kinds(text)
        if kinds:
            reasons.append("contenu ressemblant à un secret (%s) dans %s : confirmer qu'il ne s'agit pas d'un secret "
                           "réel (SEC-SECRET-001)" % (", ".join(kinds), os.path.basename(path or "") or "le fichier"))
        reasons += protected_reasons(relative_to(path, root), root)
    elif tool in SHELL_TOOLS:
        found = command_reasons(tool_input.get("command"), powershell=(tool == "PowerShell"))
        if found:
            reasons.append("commande destructrice (%s)" % " ; ".join(found))
    return reasons


def post_tool_use(tool, tool_input, tool_response, root):
    if tool not in FILE_TOOLS or isinstance(tool_response, str):
        return None
    path = tool_input.get("file_path") or ""
    name = re.split(r"[\\/]", path)[-1]
    if name not in DEPENDENCY_MANIFESTS:
        return None
    shown = relative_to(path, root) or name
    return ("%s : manifeste de dépendances modifié (%s). Toute dépendance ajoutée ou mise à jour doit être justifiée "
            "(MNT-DEPS-001) et ses vulnérabilités connues vérifiées (DSO-SCA-001) ; le signaler dans le compte rendu."
            % (PREFIX, shown))


def _emit(stream, text):
    stream.buffer.write((text + "\n").encode("utf-8"))
    stream.flush()


def _fail(message):
    _emit(sys.stderr, "%s hook : %s : contrôle non exécuté (NOT_RUN)" % (PREFIX, message))
    return 1


def main(argv):
    if len(argv) != 2 or argv[1] not in EVENTS:
        return _fail("usage : engstd_hook.py pre-tool-use|post-tool-use")
    if sys.version_info < (3, 9):
        return _fail("Python 3.9 ou plus récent requis")
    event = EVENTS[argv[1]]
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError) as exc:
        return _fail("entrée JSON invalide (%s)" % exc.__class__.__name__)
    if not isinstance(data, dict) or not isinstance(data.get("tool_input", {}), dict):
        return _fail("entrée JSON inattendue (objet avec tool_name et tool_input attendu)")
    if data.get("hook_event_name") not in (None, event):
        return _fail("événement %s reçu par le hook %s" % (data.get("hook_event_name"), argv[1]))
    tool = data.get("tool_name")
    tool_input = data.get("tool_input") or {}
    root = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    try:
        if event == "PreToolUse":
            reasons = pre_tool_use(tool, tool_input, root)
            if reasons:
                output = {"hookSpecificOutput": {"hookEventName": event, "permissionDecision": "ask",
                                                 "permissionDecisionReason": "%s : %s" % (PREFIX, " ; ".join(reasons))}}
                _emit(sys.stdout, json.dumps(output))
        else:
            context = post_tool_use(tool, tool_input, data.get("tool_response"), root)
            if context:
                _emit(sys.stdout, json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": context}}))
    except Exception as exc:  # garde-fou : une erreur interne ne doit jamais passer pour un succès silencieux
        return _fail("erreur interne (%s)" % exc.__class__.__name__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
