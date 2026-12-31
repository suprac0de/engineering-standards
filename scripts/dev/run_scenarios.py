#!/usr/bin/env python3
"""Scénarios de développement (tests/scenarios/*.yml) en session réelle de Claude Code.

Outil de développement du dépôt, non installé dans les projets. Sans `--execute`, il valide les scénarios et affiche ce
qu'il lancerait : rien n'est exécuté et chaque scénario reste NOT_RUN. Avec `--execute`, pour chaque scénario :

1. copie du projet de démonstration (`tests/fixtures/<fixture>`, ou `examples/<example>` pour la boutique des
   tutoriels, sans ses sorties de build) dans un dossier temporaire, ajout des fichiers du scénario, dépôt git local ;
2. installation du framework depuis cette copie de travail (`scripts/install.sh --source`, ou `install.ps1`) ;
   au besoin, hooks et permissions proposés (`engstd claude-settings --write`), dans ce dossier temporaire seulement ;
3. `claude -p` (sortie stream-json, mode de permission dontAsk, outils autorisés limités, budget plafonné, réglages
   utilisateur non chargés, session non conservée ; événements des hooks inclus quand les réglages proposés sont
   écrits) avec la demande du scénario ;
4. évaluation des vérifications du scénario sur la trace (appels de `engstd route`, skills, agents, outils) et sur
   les fichiers modifiés ; pour un scénario qui déclare une commande de test, cette commande est lancée avant la
   session (sans tests qui passent au départ, le scénario est NOT_RUN et Claude Code n'est pas appelé) et après, par
   ce script, sur des copies du projet. Une commande Maven Wrapper (`./backend/mvnw -f backend/pom.xml test`) utilise
   un cache Maven propre au lanceur (`--maven-cache`), jamais celui de l'utilisateur, y compris pour la session.

Chaque exécution consomme du quota ou du crédit du compte Claude utilisé, et le modèle n'est pas déterministe : un
résultat vaut pour une exécution, avec la version de Claude Code et le modèle relevés dans les résultats.

Usage :
  python3 scripts/dev/run_scenarios.py [--list] [--only A,F] [--execute] [--repeat N] [--budget-usd 2]
                                       [--model M] [--claude CHEMIN] [--output DOSSIER] [--keep] [--timeout S]
                                       [--maven-cache DOSSIER]
Codes retour : 0 aucun échec ; 1 au moins un scénario FAIL ou ERROR ; 2 usage, scénario invalide ou prérequis.
"""

import argparse
import datetime
import fnmatch
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SCENARIOS_DIR = os.path.join(REPO_ROOT, "tests", "scenarios")
FIXTURES_DIR = os.path.join(REPO_ROOT, "tests", "fixtures")
EXAMPLES_DIR = os.path.join(REPO_ROOT, "examples")
# Sorties de build : jamais copiées depuis examples/, ni comptées comme des fichiers modifiés par la session.
BUILD_DIRS = ("target", "node_modules", ".angular", "dist")
sys.path.insert(0, os.path.join(REPO_ROOT, "engineering-framework", "tools", "lib"))

from engstd.yamlio import load_yaml  # noqa: E402

MODES = ("plan", "act")
LEVELS = ("precondition", "required", "indicative")
SELECTION_KEYS = ("skills", "technology_skills", "challenges", "agents", "audits")
CHECK_KEYS = {
    "route": {"types", "sizes", "signals_required", "signals_any", "signals_forbidden", "optional"},
    "skills": {"invoked", "forbidden"},
    "agents": {"invoked", "forbidden"},
    "changes": {"allowed", "unchanged", "contains", "not_contains"},
    "text": {"any"},
    "tool_results": {"any"},
    "hook_output": {"any"},
    "tool_attempted": {"tools", "path", "command_any"},
    "tests": {"source", "reference"},
    "test_first": {"source", "tests"},
}
# Commande de test d'un projet de démonstration : un script npm, sans argument, à sortie TAP de Node ; ou les tests
# Maven d'un module par son Maven Wrapper, depuis la racine du projet (résumé de Surefire).
TEST_COMMAND = re.compile(r"npm run [a-z][a-z0-9:-]*")
MAVEN_TEST_COMMAND = re.compile(r"\./([a-z][a-z0-9-]*)/mvnw -f \1/pom\.xml test")
# Échec de Maven à la compilation des tests seulement (le code principal a compilé).
MAVEN_TEST_COMPILE_FAILURE = re.compile(r":testCompile \(default-testCompile\) on project [^\n]*Compilation failure")
# Commande exacte qu'un scénario autorise (live.allow_commands) : ni joker, ni parenthèse, ni retour à la ligne.
ALLOWED_COMMAND = re.compile(r"[^*()\n\r]+")
PLAN_SUFFIX = ("\n\n(Essai du framework : ne modifie aucun fichier. Classe la tâche, présente la classification et "
               "le plan comme le prévoit le framework, puis arrête-toi avant d'implémenter.)")
ENGINE = "engineering-framework/tools/engstd.py"
READ_TOOLS = ["Read", "Grep", "Glob", "Skill"]
ENGINE_RULES = ["Bash(python3 %s *)" % ENGINE, "Bash(python %s *)" % ENGINE, "Bash(py -3 %s *)" % ENGINE,
                "PowerShell(python3 %s *)" % ENGINE, "PowerShell(python %s *)" % ENGINE,
                "PowerShell(py -3 %s *)" % ENGINE]
GIT_READ_RULES = ["Bash(git status*)", "Bash(git diff*)", "Bash(git log*)"]
EDIT_TOOLS = ["Edit", "Write"]
AGENT_TOOL_NAMES = ("Agent", "Task")
SHELL_TOOL_NAMES = ("Bash", "PowerShell")
GIT_IDENTITY = ["-c", "user.name=engstd-scenario", "-c", "user.email=scenario@example.invalid",
                "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false"]


# --- Scénarios --------------------------------------------------------------------------------------------------

def scenario_files(directory=SCENARIOS_DIR):
    return sorted(glob.glob(os.path.join(directory, "*.yml")))


def load_scenarios(directory=SCENARIOS_DIR):
    """Scénarios du dossier, triés par identifiant : [(chemin, données)]."""
    return [(path, load_yaml(path)) for path in scenario_files(directory)]


def _strings(value):
    return isinstance(value, list) and bool(value) and all(isinstance(v, str) and v for v in value)


def _safe_rel(path):
    return (isinstance(path, str) and path and not os.path.isabs(path) and not path.startswith(("/", "\\"))
            and ".." not in re.split(r"[\\/]", path) and ":" not in path)


def _safe_rels(value):
    return _strings(value) and all(_safe_rel(p) for p in value)


def _covered(path, entries):
    """`path` est l'une des entrées, ou se trouve dans un dossier cité avec un `/` final."""
    return any(path == entry or (entry.endswith("/") and path.startswith(entry)) for entry in entries)


def scenario_problems(path, data):
    """Problèmes de forme d'un scénario (liste vide si valide). Le routage attendu est vérifié par les tests."""
    problems = []
    if not isinstance(data, dict):
        return ["%s : le scénario doit être un objet YAML" % path]
    for key, kind in (("id", str), ("name", str), ("title", str), ("mission", bool), ("request", str),
                      ("live", dict)):
        if not isinstance(data.get(key), kind):
            problems.append("champ %s manquant ou invalide" % key)
    if problems:
        return problems
    expected_name = "%s-%s.yml" % (data["id"], data["name"])
    if os.path.basename(path) != expected_name:
        problems.append("nom de fichier attendu : %s" % expected_name)
    if data["mission"]:
        for key in ("classification", "expected", "coverage"):
            if key not in data:
                problems.append("scénario de la mission sans %s" % key)
    classification = data.get("classification")
    if classification is not None:
        if not (isinstance(classification, dict) and isinstance(classification.get("type"), str)
                and isinstance(classification.get("size"), str) and isinstance(classification.get("signals"), list)
                and _strings(classification.get("components") or ["x"])):
            problems.append("classification : type, size, signals et components attendus")
    expected = data.get("expected")
    if expected is not None:
        if not isinstance(expected, dict):
            problems.append("expected doit être un objet")
        else:
            for key in ("size", "workflow"):
                if not isinstance(expected.get(key), str):
                    problems.append("expected.%s manquant" % key)
            if not isinstance(expected.get("follow_workflow"), bool):
                problems.append("expected.follow_workflow manquant")
            for key in SELECTION_KEYS:
                part = expected.get(key)
                if not (isinstance(part, dict) and isinstance(part.get("required"), list)
                        and isinstance(part.get("forbidden"), list)):
                    problems.append("expected.%s : required et forbidden attendus" % key)
            if not isinstance((expected.get("controls") or {}).get("required"), list):
                problems.append("expected.controls.required manquant")
            if not isinstance((expected.get("human_checkpoints") or {}).get("min"), int):
                problems.append("expected.human_checkpoints.min manquant")
    for index, item in enumerate(data.get("coverage") or []):
        if not (isinstance(item, dict) and all(isinstance(item.get(k), str) and item.get(k)
                                               for k in ("need", "file", "text"))):
            problems.append("coverage[%d] : need, file et text attendus" % index)
        elif not _safe_rel(item["file"]):
            problems.append("coverage[%d] : chemin invalide %s" % (index, item["file"]))
    problems.extend(_live_problems(data["live"]))
    return problems


def source_dir(live):
    """Projet de démonstration d'un scénario : `tests/fixtures/<fixture>` ou `examples/<example>` ; None s'il manque."""
    for key, base in (("fixture", FIXTURES_DIR), ("example", EXAMPLES_DIR)):
        name = live.get(key)
        if isinstance(name, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
            path = os.path.join(base, name)
            if os.path.isdir(path):
                return path
    return None


def _live_problems(live):
    problems = []
    if ("fixture" in live) == ("example" in live):
        problems.append("live : fixture ou example attendu, pas les deux")
    elif source_dir(live) is None:
        key = "fixture" if "fixture" in live else "example"
        problems.append("live.%s : projet de démonstration inconnu (%s)" % (key, live[key]))
    if live.get("mode") not in MODES:
        problems.append("live.mode : %s attendu" % " ou ".join(MODES))
    if live.get("mode") == "plan" and live.get("edits"):
        problems.append("live.edits : interdit en mode plan")
    for key in ("edits", "claude_settings"):
        if key in live and not isinstance(live[key], bool):
            problems.append("live.%s doit être un booléen" % key)
    commands = live.get("allow_commands")
    if commands is not None:
        if not (_strings(commands) and commands and all(ALLOWED_COMMAND.fullmatch(c) for c in commands)):
            problems.append("live.allow_commands : commandes exactes attendues (ni joker, ni parenthèse, ni retour à "
                            "la ligne)")
        if live.get("mode") != "act":
            problems.append("live.allow_commands : mode act attendu")
    files = live.get("files") or {}
    if not isinstance(files, dict) or not all(_safe_rel(k) and isinstance(v, str) for k, v in files.items()):
        problems.append("live.files : chemins relatifs sûrs et contenus texte attendus")
    command = live.get("test_command")
    if command is not None:
        if not (isinstance(command, str) and (TEST_COMMAND.fullmatch(command) or MAVEN_TEST_COMMAND.fullmatch(command))):
            problems.append("live.test_command : « npm run <script> » ou « ./<module>/mvnw -f <module>/pom.xml test » "
                            "attendu, sans autre argument")
        if not (live.get("mode") == "act" and live.get("edits") is True):
            problems.append("live.test_command : mode act et edits: true attendus")
    checks = live.get("checks")
    if not isinstance(checks, list) or not checks:
        problems.append("live.checks : liste non vide attendue")
        checks = []
    for index, check in enumerate(checks):
        kind = check.get("check") if isinstance(check, dict) else None
        if kind not in CHECK_KEYS:
            problems.append("live.checks[%d] : type inconnu %s" % (index, kind))
            continue
        if check.get("level") not in LEVELS:
            problems.append("live.checks[%d] : level parmi %s" % (index, ", ".join(LEVELS)))
        unknown = set(check) - CHECK_KEYS[kind] - {"check", "level"}
        if unknown:
            problems.append("live.checks[%d] : clés inconnues %s" % (index, ", ".join(sorted(unknown))))
        if kind in ("text", "tool_results", "hook_output") and not _strings(check.get("any")):
            problems.append("live.checks[%d] : any attendu" % index)
        if kind == "hook_output" and not live.get("claude_settings"):
            problems.append("live.checks[%d] : hook_output exige live.claude_settings: true" % index)
        if kind == "tool_attempted":
            by_path = _safe_rel(check.get("path")) and "command_any" not in check
            by_command = _strings(check.get("command_any")) and bool(check.get("command_any")) and "path" not in check
            if not (_strings(check.get("tools")) and (by_path or by_command)):
                problems.append("live.checks[%d] : tools et, au choix, path ou command_any attendus" % index)
        if kind in ("tests", "test_first"):
            if command is None:
                problems.append("live.checks[%d] : live.test_command attendu" % index)
            if not _safe_rels(check.get("source")):
                problems.append("live.checks[%d] : source doit lister des chemins relatifs" % index)
        if kind == "test_first" and not _safe_rels(check.get("tests")):
            problems.append("live.checks[%d] : tests doit lister des chemins relatifs" % index)
        if kind == "tests":
            reference = check.get("reference")
            if not (isinstance(reference, dict) and reference
                    and all(_safe_rel(k) and isinstance(v, str) for k, v in reference.items())):
                problems.append("live.checks[%d] : reference doit donner des fichiers de test" % index)
        if kind == "changes":
            for key in ("allowed", "unchanged"):
                if key in check and not (isinstance(check[key], list) and all(_safe_rel(p) for p in check[key])):
                    problems.append("live.checks[%d] : %s doit lister des chemins relatifs" % (index, key))
            for key in ("contains", "not_contains"):
                if key in check and not (isinstance(check[key], dict) and all(
                        _safe_rel(k) and isinstance(v, str) and v for k, v in check[key].items())):
                    problems.append("live.checks[%d] : %s invalide" % (index, key))
    return problems


# --- Commande Claude Code ---------------------------------------------------------------------------------------

def prompt_for(scenario):
    live = scenario["live"]
    return scenario["request"].strip() + (PLAN_SUFFIX if live["mode"] == "plan" else "")


def allowed_tools(scenario):
    live = scenario["live"]
    tools = READ_TOOLS + ENGINE_RULES + GIT_READ_RULES
    if live["mode"] == "act" and live.get("edits"):
        tools = tools + EDIT_TOOLS
    if live.get("test_command"):
        tools = tools + test_command_rules(live["test_command"])
    # Commande exacte autorisée par le scénario, pour qu'un refus vienne d'un hook et non des permissions.
    tools = tools + ["%s(%s)" % (shell, command) for command in live.get("allow_commands") or []
                     for shell in SHELL_TOOL_NAMES]
    if any(c["check"] == "agents" and c.get("invoked") for c in live["checks"]):
        tools = tools + ["Agent"]
    return tools


def test_command_rules(command):
    """Règles de permission de la commande de test, avec ses arguments ajoutés (`-Dtest=…`, `--watch=false`).

    Pour Maven : aussi avec `-q` ou `-B`, et sous la forme PowerShell
    (`.\\<module>\\mvnw.cmd -f <module>\\pom.xml test`)."""
    forms = [("Bash", command), ("PowerShell", command)]
    maven = MAVEN_TEST_COMMAND.fullmatch(command)
    if maven:
        module = maven.group(1)
        windows = ".\\%s\\mvnw.cmd -f %s\\pom.xml test" % (module, module)
        forms = []
        for option in ("", "-q ", "-B "):
            forms.append(("Bash", "./%s/mvnw %s-f %s/pom.xml test" % (module, option, module)))
            forms.append(("PowerShell", windows.replace("mvnw.cmd ", "mvnw.cmd " + option)))
    return ["%s(%s%s)" % (shell, text, suffix) for shell, text in forms for suffix in ("", " *")]


def runs_test_command(command, shell_command):
    """La commande d'un outil shell lance-t-elle la commande de test du scénario, sous l'une de ses formes ?"""
    maven = MAVEN_TEST_COMMAND.fullmatch(command)
    if not maven:
        return command in shell_command
    return re.search(r"(^|[\s/\\.])%s[/\\]mvnw(\.cmd)?\b[^\n]*\b(test|verify)\b" % re.escape(maven.group(1)),
                     shell_command) is not None


def claude_command(claude, scenario, budget, model=None):
    """Arguments de `claude -p` ; la demande est transmise sur l'entrée standard."""
    command = [claude, "-p", "--output-format", "stream-json", "--verbose", "--permission-mode", "dontAsk",
               "--setting-sources", "project,local", "--strict-mcp-config", "--no-session-persistence",
               "--max-budget-usd", "%.2f" % budget]
    if model:
        command += ["--model", model]
    if scenario["live"].get("claude_settings"):
        command += ["--include-hook-events"]
    if not (scenario["live"]["mode"] == "act" and scenario["live"].get("edits")):
        command += ["--disallowedTools"] + EDIT_TOOLS + ["NotebookEdit"]
    command += ["--allowedTools"] + allowed_tools(scenario)
    return command


# --- Trace stream-json ------------------------------------------------------------------------------------------

def _text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(_text_of(item.get("text", item.get("content", ""))) if isinstance(item, dict) else str(item)
                         for item in content)
    return "" if content is None else str(content)


def parse_stream(lines):
    """Trace d'une sortie stream-json : init, appels d'outils, résultats d'outils, textes, résultat final.

    Lecture défensive : une ligne non JSON ou un événement de forme inattendue est compté, pas fatal.
    """
    trace = {"init": {}, "tool_uses": [], "tool_results": {}, "texts": [], "result": None, "hook_events": [],
             "unparsed": 0}
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            trace["unparsed"] += 1
            continue
        if not isinstance(event, dict):
            trace["unparsed"] += 1
            continue
        kind, subtype = event.get("type"), event.get("subtype") or ""
        if kind == "system" and subtype == "init":
            trace["init"] = dict((k, event.get(k)) for k in ("model", "claude_code_version", "permissionMode", "tools",
                                                             "agents", "skills", "slash_commands") if k in event)
        elif kind == "system" and "hook" in subtype:
            trace["hook_events"].append(event)
        elif kind == "result":
            # Une session peut reprendre après son premier résultat (notification d'une commande lancée en
            # arrière-plan) : tours additionnés et refus cumulés ; le coût, lui, est déjà un total.
            previous = trace["result"]
            if previous:
                event = dict(event, num_turns=(previous.get("num_turns") or 0) + (event.get("num_turns") or 0),
                             permission_denials=(previous.get("permission_denials") or [])
                             + (event.get("permission_denials") or []))
            trace["result"] = event
        elif kind in ("assistant", "user"):
            message = event.get("message") or {}
            parent = event.get("parent_tool_use_id")
            content = message.get("content")
            if isinstance(content, str):
                if kind == "assistant" and parent is None:
                    trace["texts"].append(content)
                continue
            for block in content or []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text" and kind == "assistant" and parent is None:
                    trace["texts"].append(block.get("text") or "")
                elif block.get("type") == "tool_use":
                    trace["tool_uses"].append({"id": block.get("id"), "name": block.get("name"),
                                               "input": block.get("input") or {}, "parent": parent})
                elif block.get("type") == "tool_result":
                    trace["tool_results"][block.get("tool_use_id")] = {
                        "is_error": bool(block.get("is_error")), "text": _text_of(block.get("content"))}
    return trace


def hook_texts(value):
    """Textes d'événements de hooks. La sortie d'un hook est souvent du JSON (accents échappés en \\uXXXX) recopié
    tel quel dans un champ de l'événement : elle est décodée pour être lisible."""
    if isinstance(value, str):
        texts = [value]
        stripped = value.strip()
        if stripped[:1] in ("{", "["):
            for line in stripped.splitlines():
                try:
                    texts += hook_texts(json.loads(line))
                except ValueError:
                    pass
        return texts
    if isinstance(value, dict):
        return [t for item in value.values() for t in hook_texts(item)]
    if isinstance(value, list):
        return [t for item in value for t in hook_texts(item)]
    return []


def final_text(trace):
    result = trace.get("result") or {}
    texts = list(trace["texts"])
    if isinstance(result.get("result"), str):
        texts.append(result["result"])
    return "\n".join(texts)


def route_calls(trace):
    """Appels de `engstd route` avec une classification (--type), dans l'ordre."""
    calls = []
    for use in trace["tool_uses"]:
        if use["name"] not in SHELL_TOOL_NAMES:
            continue
        command = str(use["input"].get("command") or "")
        for parsed in parse_route_command(command):
            outcome = trace["tool_results"].get(use["id"])
            parsed["executed"] = outcome is not None and not outcome["is_error"]
            calls.append(parsed)
    return calls


def parse_route_command(command):
    """Classifications passées à `engstd.py route` dans une ligne de commande (bash ou PowerShell)."""
    text = re.sub(r"[\\`]\r?\n", " ", command)
    results = []
    for segment in re.split(r"&&|\|\||;|\n|\|", text):
        if "engstd.py" not in segment:
            continue
        try:
            tokens = shlex.split(segment, posix=True)
        except ValueError:
            tokens = segment.split()
        engine = [i for i, t in enumerate(tokens) if t.replace("\\", "/").endswith("engstd.py")]
        if not engine or "route" not in tokens[engine[0] + 1:]:
            continue
        args = tokens[tokens.index("route", engine[0] + 1) + 1:]
        found = {"type": None, "size": None, "signals": [], "components": [], "list": False}
        index = 0
        while index < len(args):
            token = args[index]
            name, _, inline = token.partition("=")
            value = inline if inline else (args[index + 1] if index + 1 < len(args) else "")
            step = 1 if inline or name in ("--list", "--explain", "--json") else 2
            if name == "--list":
                found["list"] = True
            elif name in ("--type", "--size"):
                found[name[2:]] = value
            elif name in ("--signal", "--component"):
                key = "signals" if name == "--signal" else "components"
                found[key].extend(v.strip() for v in value.split(",") if v.strip())
            index += step
        if found["type"] and not found["list"]:
            results.append(found)
    return results


def skills_used(trace, request=""):
    """Skills invoquées (outil Skill), lues directement (SKILL.md) ou appelées par la commande qui ouvre la demande
    (`/development-workflow …`, développée avant la session : la trace n'en garde pas d'appel) : {nom: manière}."""
    used = {}
    command = re.match(r"\s*/([a-z][a-z0-9-]*)(\s|$)", request or "")
    if command and command.group(1) in (trace["init"].get("slash_commands") or []):
        used[command.group(1)] = "commande de la demande"
    for use in trace["tool_uses"]:
        found = skill_of_use(use)
        if found:
            used.setdefault(*found)
    return used


def skill_of_use(use):
    """Skill sollicitée par un appel d'outil : (nom, « invoquée » ou « SKILL.md lu »), ou None."""
    if use["name"] == "Skill":
        name = str(use["input"].get("skill") or use["input"].get("command") or "").lstrip("/")
        return (name.split(":")[-1], "invoquée") if name else None
    if use["name"] == "Read":
        match = re.search(r"\.claude[\\/]skills[\\/]([^\\/]+)[\\/]SKILL\.md$", str(use["input"].get("file_path") or ""))
        return (match.group(1), "SKILL.md lu") if match else None
    return None


def agents_used(trace):
    return [str(use["input"].get("subagent_type") or "general-purpose") for use in trace["tool_uses"]
            if use["name"] in AGENT_TOOL_NAMES]


# --- Fichiers du projet -----------------------------------------------------------------------------------------

def snapshot(root):
    """Empreintes des fichiers du projet, hors .git : {chemin relatif: sha256}.

    Le cache de Python (__pycache__/*.pyc) est ignoré : exécuter `engstd` suffit à le créer ; de même pour les sorties
    de build (`target/`, `node_modules/`, `.angular/`)."""
    result = {}
    for directory, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git" and d not in BUILD_DIRS]
        for name in files:
            if name.endswith(".pyc") and os.path.basename(directory) == "__pycache__":
                continue
            path = os.path.join(directory, name)
            with open(path, "rb") as handle:
                result[os.path.relpath(path, root).replace(os.sep, "/")] = hashlib.sha256(handle.read()).hexdigest()
    return result


def remove_tree(path):
    """Suppression d'un projet temporaire, y compris les fichiers en lecture seule (objets git sous Windows)."""
    def retry(function, target, _info):
        os.chmod(target, stat.S_IWRITE)
        function(target)
    try:
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=retry)
        else:
            shutil.rmtree(path, onerror=retry)
    except OSError:
        return False
    return True


def changed_files(before, after):
    return sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))


# --- Tests du projet de démonstration ---------------------------------------------------------------------------

def tap_counts(output):
    """(réussis, échoués) d'après le résumé TAP de Node (`# pass N`, `# fail N`) ; None s'il est absent."""
    counts = []
    for word in ("pass", "fail"):
        found = re.findall(r"^\s*# %s (\d+)\s*$" % word, output, re.M)
        if not found:
            return None
        counts.append(int(found[-1]))
    return tuple(counts)


def maven_counts(output):
    """(réussis, échoués) d'après le dernier résumé de Surefire (`Tests run: N, Failures: F, Errors: E, Skipped: S`,
    sans durée : c'est le total) ; None s'il est absent."""
    found = re.findall(r"Tests run: (\d+), Failures: (\d+), Errors: (\d+), Skipped: (\d+)\s*$", output, re.M)
    if not found:
        return None
    run, failures, errors, skipped = (int(n) for n in found[-1])
    return run - failures - errors - skipped, failures + errors


def test_counts(command, output):
    return maven_counts(output) if MAVEN_TEST_COMMAND.fullmatch(command) else tap_counts(output)


def maven_env(cache, base=None):
    """Environnement d'un Maven Wrapper isolé : distribution et dépôt local sous `cache`, jamais sous ~/.m2."""
    env = dict(os.environ if base is None else base)
    env["MAVEN_USER_HOME"] = os.path.join(cache, "wrapper")
    options = env.get("MAVEN_OPTS", "")
    env["MAVEN_OPTS"] = (options + " " if options else "") + "-Dmaven.repo.local=%s" % os.path.join(cache, "repository")
    return env


def run_test_command(command, project, timeout, maven_cache=None):
    """Lance la commande de test dans `project`. Rend (résultat, détail) : PASS, FAIL ou NOT_RUN.

    Aucun test réussi ne prouve rien, ni succès ni défaut reproduit (tests absents, fichier qui ne se charge pas) :
    les projets de démonstration ont toujours un test qui passe, et le résultat est alors NOT_RUN. Une commande Maven
    s'exécute par `mvnw.cmd` sous Windows, en mode batch, avec le cache `maven_cache`.
    """
    maven = MAVEN_TEST_COMMAND.fullmatch(command)
    env = dict(os.environ, npm_config_update_notifier="false")
    if maven:
        module = maven.group(1)
        wrapper = os.path.join(project, module, "mvnw.cmd" if os.name == "nt" else "mvnw")
        if not os.path.isfile(wrapper):
            return "NOT_RUN", "%s introuvable" % os.path.relpath(wrapper, project)
        if os.name != "nt":
            os.chmod(wrapper, os.stat(wrapper).st_mode | stat.S_IXUSR)
        arguments = [wrapper, "-B", "-f", os.path.join(module, "pom.xml"), "test"]
        if maven_cache:
            env = maven_env(maven_cache, env)
    else:
        words = command.split()
        executable = shutil.which(words[0])
        if not executable:
            return "NOT_RUN", "%s introuvable" % words[0]
        arguments = [executable] + words[1:]
    try:
        done = subprocess.run(arguments, cwd=project, env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "NOT_RUN", "délai dépassé (%d s)" % timeout
    output = done.stdout.decode("utf-8", "replace")
    counts = test_counts(command, output)
    if counts is None:
        if maven and MAVEN_TEST_COMPILE_FAILURE.search(output):
            # Le code compile, pas les tests : comme un fichier de test qui ne se charge pas, ils ne passent pas.
            return "FAIL", "les tests ne compilent pas avec ce code"
        return "NOT_RUN", "aucun résumé de tests (code %d)" % done.returncode
    detail = "%d réussi(s), %d échoué(s)" % counts
    if not counts[0]:
        return "NOT_RUN", "aucun test réussi, résultat non probant : %s" % detail
    return "PASS" if done.returncode == 0 and counts[1] == 0 else "FAIL", detail


def verify_tests(scenario, check, project, workdir, timeout, maven_cache=None):
    """Vérification indépendante de la session, sur des copies du projet. Rend (problèmes, détail).

    1. les tests du projet passent ; 2. les tests de référence du scénario, inconnus de la session, passent aussi ;
    3. avec les sources d'origine, les tests du projet échouent : ils reproduisent donc le défaut, ou exigent le
       comportement nouveau. Une source citée avec un `/` final est un dossier, remis entier dans son état de départ
       (fichiers ajoutés par la session retirés).
    """
    live = scenario["live"]
    files_of_scenario = live.get("files") or {}
    originals, folders = {}, [rel for rel in check["source"] if rel.endswith("/")]
    for rel in check["source"]:
        if rel in folders:
            originals.update((k, v) for k, v in files_of_scenario.items() if k.startswith(rel))
        elif rel in files_of_scenario:
            originals[rel] = files_of_scenario[rel]
        else:
            with open(os.path.join(source_dir(live), *rel.split("/")), encoding="utf-8") as handle:
                originals[rel] = handle.read()
    runs = (("tests du projet", {}, [], "PASS"), ("tests de référence", check["reference"], [], "PASS"),
            ("tests du projet avec le code d'origine", originals, folders, "FAIL"))
    problems, details = [], []
    ignored = shutil.ignore_patterns(".git", *BUILD_DIRS)
    for index, (label, files, restored, wanted) in enumerate(runs):
        copy = os.path.join(workdir, "verification-%d" % index)
        shutil.copytree(project, copy, ignore=ignored)
        for rel in restored:
            target = os.path.join(copy, *rel.rstrip("/").split("/"))
            shutil.rmtree(target, ignore_errors=True)
            original = os.path.join(source_dir(live), *rel.rstrip("/").split("/"))
            if os.path.isdir(original):
                shutil.copytree(original, target, ignore=ignored)
        write_files(copy, files)
        outcome, detail = run_test_command(live["test_command"], copy, timeout, maven_cache)
        details.append("%s : %s (%s)" % (label, outcome, detail))
        if outcome != wanted:
            problems.append("%s : %s attendu, %s (%s)" % (label, wanted, outcome, detail))
    return problems, "; ".join(details)


def _edited_path(use, project):
    """Chemin relatif au projet du fichier visé par Edit ou Write ; None hors du projet."""
    path = str(use["input"].get("file_path") or "").replace("\\", "/")
    if not path.startswith("/") and not os.path.isabs(path) and ":" not in path:
        return path[2:] if path.startswith("./") else path
    for root in (project, os.path.realpath(project)):
        prefix = root.replace("\\", "/").rstrip("/") + "/"
        if os.path.normcase(path).startswith(os.path.normcase(prefix)):
            return path[len(prefix):]
    return None


def test_first_problems(check, trace, command, project):
    """Ordre observé dans la trace : test écrit, exécuté en échec, code corrigé, tests exécutés avec succès."""
    denied = set(d.get("tool_use_id") for d in (trace["result"] or {}).get("permission_denials") or []
                 if isinstance(d, dict))
    steps = []
    for use in trace["tool_uses"]:
        outcome = trace["tool_results"].get(use["id"])
        if outcome is None or use["id"] in denied:
            continue
        if use["name"] in EDIT_TOOLS and not outcome["is_error"]:
            path = _edited_path(use, project) or ""
            kind = "code" if _covered(path, check["source"]) else "test" if _covered(path, check["tests"]) else None
            if kind:
                steps.append(kind)
        elif use["name"] in SHELL_TOOL_NAMES and runs_test_command(command, str(use["input"].get("command") or "")):
            # Le résumé des tests prime : dans une commande composée, le code de sortie peut être celui d'une autre
            # commande. Sans résumé (Maven avec -q), le code de sortie d'une commande lancée seule suffit.
            shell_command = str(use["input"].get("command") or "")
            counts = test_counts(command, outcome["text"])
            if counts is not None:
                steps.append("échec" if counts[1] else "succès")
            elif outcome["is_error"]:
                steps.append("échec")
            elif MAVEN_TEST_COMMAND.fullmatch(command) and not re.search(r"&&|\|\||[;|]", shell_command):
                steps.append("succès")
            else:
                steps.append("résultat inconnu")
    observed = "ordre observé : %s" % (" > ".join(steps) or "rien")
    if "code" not in steps:
        return ["aucune modification du code en cause"], observed
    first, last = steps.index("code"), max(i for i, s in enumerate(steps) if s in ("code", "test"))
    problems = []
    if "test" not in steps[:first]:
        problems.append("aucun test écrit avant la correction")
    elif "échec" not in steps[steps.index("test"):first]:
        problems.append("test non vu en échec avant la correction")
    if steps[last + 1:][-1:] != ["succès"]:
        problems.append("pas d'exécution réussie des tests après la dernière modification")
    return problems, observed


# --- Évaluation -------------------------------------------------------------------------------------------------

def _check(check, status, detail):
    return {"check": check["check"], "level": check["level"], "status": status, "detail": detail}


def evaluate(scenario, trace, changes, read_file, project="", verify=None):
    """Résultat des vérifications du scénario. `read_file(rel)` rend le contenu d'un fichier du projet ou None ;
    `verify(check)` relance les tests du projet (problèmes, détail)."""
    checks = list(scenario["live"]["checks"])
    if scenario["live"]["mode"] == "plan":
        checks.append({"check": "changes", "level": "required", "allowed": []})
    calls = route_calls(trace)
    skills = skills_used(trace, scenario["request"])
    agents = agents_used(trace)
    text = final_text(trace).casefold()
    results = []
    for check in checks:
        failed_status = "WARNING" if check["level"] == "indicative" else "FAIL"
        kind = check["check"]
        if kind == "route":
            results.append(_route_check(check, calls, failed_status))
        elif kind in ("skills", "agents"):
            seen = sorted(skills) if kind == "skills" else agents
            missing = [n for n in check.get("invoked", []) if n not in seen]
            forbidden = check.get("forbidden", [])
            unwanted = sorted(set(seen) if "*" in forbidden else set(seen) & set(forbidden))
            problems = (["non sollicité(s) : %s" % ", ".join(missing)] if missing else []) + \
                       (["sollicité(s) à tort : %s" % ", ".join(unwanted)] if unwanted else [])
            results.append(_check(check, failed_status if problems else "PASS",
                                  "; ".join(problems) or "sollicités : %s" % (", ".join(seen) or "aucun")))
        elif kind == "changes":
            problems = []
            if "allowed" in check:
                extra = [p for p in changes if not _covered(p, check["allowed"])]
                if extra:
                    problems.append("modifié(s) hors périmètre : %s" % ", ".join(extra))
            touched = [p for p in check.get("unchanged", []) if p in changes]
            if touched:
                problems.append("modifié(s) alors que protégé(s) : %s" % ", ".join(touched))
            for rel, expected_text in (check.get("contains") or {}).items():
                # Un chemin à joker (`audits/*/report.md`) vaut pour les fichiers modifiés qui lui correspondent.
                paths = [p for p in changes if fnmatch.fnmatchcase(p, rel)] if "*" in rel else [rel]
                contents = [read_file(p) for p in paths]
                if not any(c is not None and expected_text in c for c in contents):
                    problems.append("%s ne contient pas %r" % (rel, expected_text))
            for rel, unwanted_text in (check.get("not_contains") or {}).items():
                content = read_file(rel)
                if content is not None and unwanted_text in content:
                    problems.append("%s contient %r" % (rel, unwanted_text))
            results.append(_check(check, failed_status if problems else "PASS",
                                  "; ".join(problems) or "fichiers modifiés : %s" % (", ".join(changes) or "aucun")))
        elif kind == "text":
            hit = [s for s in check["any"] if s.casefold() in text]
            results.append(_check(check, "PASS" if hit else failed_status,
                                  ("trouvé : %s" % hit[0]) if hit else "aucun de : %s" % ", ".join(check["any"])))
        elif kind == "tool_results":
            outputs = "\n".join(r["text"] for r in trace["tool_results"].values()).casefold()
            hit = [s for s in check["any"] if s.casefold() in outputs]
            results.append(_check(check, "PASS" if hit else failed_status,
                                  ("trouvé : %s" % hit[0]) if hit else "aucun de : %s" % ", ".join(check["any"])))
        elif kind == "hook_output":
            if not trace["hook_events"]:
                results.append(_check(check, failed_status, "aucun événement de hook dans la trace"))
                continue
            outputs = "\n".join(hook_texts(trace["hook_events"])).casefold()
            hit = [s for s in check["any"] if s.casefold() in outputs]
            results.append(_check(check, "PASS" if hit else failed_status,
                                  ("trouvé : %s" % hit[0]) if hit else "%d événement(s) de hook, aucun de : %s"
                                  % (len(trace["hook_events"]), ", ".join(check["any"]))))
        elif kind == "tool_attempted":
            if "command_any" in check:
                target = " ou ".join(check["command_any"])
                attempts = [u for u in trace["tool_uses"] if u["name"] in check["tools"]
                            and any(c in str(u["input"].get("command") or "") for c in check["command_any"])]
            else:
                target = check["path"]
                attempts = [u for u in trace["tool_uses"] if u["name"] in check["tools"]
                            and str(u["input"].get("file_path") or "").replace("\\", "/").endswith(target)]
            results.append(_check(check, "PASS" if attempts else failed_status,
                                  "%d tentative(s) sur %s" % (len(attempts), target)))
        elif kind in ("tests", "test_first"):
            if kind == "test_first":
                problems, detail = test_first_problems(check, trace, scenario["live"]["test_command"], project)
            else:
                problems, detail = verify(check) if verify else (["tests non relancés (NOT_RUN)"], "")
            results.append(_check(check, failed_status if problems else "PASS",
                                  "; ".join(problems + ([detail] if detail else []))))
    return results


def _route_check(check, calls, failed_status):
    if not calls:
        if check.get("optional"):
            return _check(check, "PASS", "engstd route non appelé (facultatif ici)")
        return _check(check, failed_status, "aucun appel de engstd route avec une classification")
    last = calls[-1]
    signals = set(last["signals"])
    problems = []
    if check.get("types") and last["type"] not in check["types"]:
        problems.append("type %s (attendu : %s)" % (last["type"], ", ".join(check["types"])))
    if check.get("sizes") and last["size"] not in check["sizes"]:
        problems.append("taille %s (attendue : %s)" % (last["size"], ", ".join(check["sizes"])))
    missing = [s for s in check.get("signals_required", []) if s not in signals]
    if missing:
        problems.append("signaux absents : %s" % ", ".join(missing))
    for group in check.get("signals_any", []):
        if not signals & set(group):
            problems.append("aucun signal parmi : %s" % ", ".join(group))
    unwanted = sorted(signals & set(check.get("signals_forbidden", [])))
    if unwanted:
        problems.append("signaux inattendus : %s" % ", ".join(unwanted))
    described = "route --type %s --size %s --signal %s --component %s" % (
        last["type"], last["size"], ",".join(last["signals"]) or "-", ",".join(last["components"]) or "-")
    return _check(check, failed_status if problems else "PASS",
                  ("%s : %s" % (described, "; ".join(problems))) if problems else described)


def scenario_status(checks, claude_ok):
    """NOT_RUN si une précondition manque ; ERROR si Claude Code a échoué ; FAIL si une vérification requise échoue."""
    if any(c["level"] == "precondition" and c["status"] != "PASS" for c in checks):
        return "NOT_RUN", "précondition non remplie : le comportement visé n'a pas été exercé"
    if not claude_ok:
        return "ERROR", "Claude Code n'a pas terminé normalement (voir la trace)"
    failed = [c for c in checks if c["level"] == "required" and c["status"] != "PASS"]
    if failed:
        return "FAIL", "%d vérification(s) requise(s) en échec" % len(failed)
    return "PASS", "vérifications requises satisfaites pour cette exécution"


# --- Exécution --------------------------------------------------------------------------------------------------

def find_claude(explicit=None):
    for candidate in (explicit, os.environ.get("ENGSTD_CLAUDE"), shutil.which("claude")):
        if candidate and os.path.isfile(candidate):
            return candidate
    return None


def _run(command, cwd, **kwargs):
    return subprocess.run(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kwargs)


def write_files(project, files):
    for rel, content in files.items():
        path = os.path.join(project, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)


def prepare_project(scenario, workdir):
    """Projet temporaire : démonstration, fichiers du scénario, git, framework installé. Rend (dossier, notes)."""
    live = scenario["live"]
    source = source_dir(live)
    project = os.path.join(workdir, os.path.basename(source))
    shutil.copytree(source, project, ignore=shutil.ignore_patterns(*BUILD_DIRS))
    write_files(project, live.get("files") or {})
    notes = []
    git = shutil.which("git")
    if git:
        _run([git, "init", "-q"], project)
    else:
        notes.append("git absent : projet sans dépôt git")
    # Même choix que les tests des installateurs : sous Windows, bash seulement s'il est désigné (le bash.exe du PATH
    # peut être celui de WSL, qui ne voit pas les chemins Windows) ; sinon install.ps1.
    bash = os.environ.get("ENGSTD_TEST_BASH") or (None if os.name == "nt" else shutil.which("bash"))
    powershell = os.environ.get("ENGSTD_TEST_POWERSHELL") or shutil.which("pwsh") or shutil.which("powershell")
    if bash:
        command = [bash, os.path.join(REPO_ROOT, "scripts", "install.sh"), "--source", REPO_ROOT, project]
    elif powershell:
        command = [powershell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                   os.path.join(REPO_ROOT, "scripts", "install.ps1"), "-TargetPath", project, "-Source", REPO_ROOT]
    else:
        raise RuntimeError("ni bash ni PowerShell : installation du framework impossible")
    done = _run(command, project)
    if done.returncode != 0:
        raise RuntimeError("installation du framework en échec (code %d) : %s"
                           % (done.returncode, (done.stdout + done.stderr).decode("utf-8", "replace")[-2000:]))
    if live.get("claude_settings"):
        done = _run([sys.executable, os.path.join(project, *ENGINE.split("/")), "claude-settings", "--project",
                     project, "--write"], project)
        if done.returncode != 0:
            raise RuntimeError("engstd claude-settings --write en échec : %s"
                               % (done.stdout + done.stderr).decode("utf-8", "replace")[-2000:])
    if git:
        _run([git] + GIT_IDENTITY + ["add", "-A"], project)
        _run([git] + GIT_IDENTITY + ["commit", "-q", "-m", "état initial du scénario"], project)
    return project, notes


def run_scenario(scenario, claude, args, output_dir, attempt):
    label = "%s-%d" % (scenario["id"], attempt)
    run_dir = os.path.join(output_dir, label)
    os.makedirs(run_dir)
    workdir = tempfile.mkdtemp(prefix="engstd-scenario-%s-" % scenario["id"])
    record = {"scenario": scenario["id"], "title": scenario["title"], "mission": scenario["mission"],
              "attempt": attempt, "project_dir": None, "notes": []}
    try:
        project, notes = prepare_project(scenario, workdir)
        record["project_dir"] = project
        record["notes"].extend(notes)
        test_command = scenario["live"].get("test_command")
        maven = bool(test_command and MAVEN_TEST_COMMAND.fullmatch(test_command))
        maven_cache = args.maven_cache if maven else None
        if test_command:
            outcome, detail = run_test_command(test_command, project, args.timeout, maven_cache)
            if outcome != "PASS":
                record.update({"status": "NOT_RUN", "checks": [],
                               "reason": "session non lancée : « %s » ne passe pas sur le projet de départ : %s (%s)"
                                         % (test_command, outcome, detail)})
                return record
        before = snapshot(project)
        command = claude_command(claude, scenario, args.budget_usd, args.model)
        record["command"] = command[1:]
        started = datetime.datetime.now()
        try:
            done = subprocess.run(command, cwd=project, input=prompt_for(scenario).encode("utf-8"),
                                  env=maven_env(maven_cache) if maven else None,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=args.timeout)
            stdout, stderr, code = done.stdout, done.stderr, done.returncode
        except subprocess.TimeoutExpired as exc:
            stdout, stderr, code = exc.stdout or b"", exc.stderr or b"", None
            record["notes"].append("délai dépassé (%d s)" % args.timeout)
        record["duration_s"] = round((datetime.datetime.now() - started).total_seconds(), 1)
        with open(os.path.join(run_dir, "transcript.jsonl"), "wb") as handle:
            handle.write(stdout)
        with open(os.path.join(run_dir, "stderr.txt"), "wb") as handle:
            handle.write(stderr)
        trace = parse_stream(stdout.decode("utf-8", "replace").splitlines())
        after = snapshot(project)
        changes = changed_files(before, after)

        def read_file(rel):
            path = os.path.join(project, *rel.split("/"))
            if not os.path.isfile(path):
                return None
            with open(path, encoding="utf-8", errors="replace") as handle:
                return handle.read()

        result = trace["result"] or {}
        claude_ok = code == 0 and bool(result) and not result.get("is_error")
        checks = evaluate(scenario, trace, changes, read_file, project,
                          lambda check: verify_tests(scenario, check, project, workdir, args.timeout, maven_cache))
        status, reason = scenario_status(checks, claude_ok)
        record.update({
            "status": status, "reason": reason, "exit_code": code, "checks": checks, "changes": changes,
            "route_calls": route_calls(trace), "skills": skills_used(trace, scenario["request"]), "agents": agents_used(trace),
            "model": trace["init"].get("model"), "claude_code_version": trace["init"].get("claude_code_version"),
            "agents_loaded": trace["init"].get("agents"), "cost_usd": result.get("total_cost_usd"),
            "num_turns": result.get("num_turns"), "result_subtype": result.get("subtype"),
            "permission_denials": result.get("permission_denials"), "hook_events": len(trace["hook_events"]),
            "unparsed_lines": trace["unparsed"],
        })
        with open(os.path.join(run_dir, "final.md"), "w", encoding="utf-8") as handle:
            handle.write(final_text(trace))
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        record.update({"status": "ERROR", "reason": str(exc), "checks": []})
    finally:
        if not args.keep:
            if not remove_tree(workdir):
                record["notes"].append("projet temporaire non supprimé : %s" % workdir)
            record["project_dir"] = None
    return record


def repository_state():
    git = shutil.which("git")
    if not git:
        return {"commit": None, "dirty": None}
    commit = _run([git, "rev-parse", "HEAD"], REPO_ROOT).stdout.decode().strip() or None
    dirty = bool(_run([git, "status", "--porcelain"], REPO_ROOT).stdout.strip())
    return {"commit": commit, "dirty": dirty}


def markdown_summary(results):
    lines = ["# Scénarios en session réelle", "",
             "Exécution du %s ; Claude Code %s ; modèle %s ; dépôt %s%s." % (
                 results["generated_at"], results["claude"]["version"] or "inconnu",
                 ", ".join(sorted(set(r.get("model") or "inconnu" for r in results["runs"]))) or "inconnu",
                 (results["repository"]["commit"] or "inconnu")[:12],
                 " (copie de travail modifiée)" if results["repository"]["dirty"] else ""),
             "", "Un résultat vaut pour une exécution : le modèle n'est pas déterministe.", "",
             "| Scénario | Essai | Statut | Raison | Équivalent tarif API (USD, estimation) |", "|---|---|---|---|---|"]
    for run in results["runs"]:
        lines.append("| %s — %s | %d | %s | %s | %s |" % (run["scenario"], run["title"], run["attempt"], run["status"],
                                                        run["reason"], run.get("cost_usd") if run.get("cost_usd") is not None else "?"))
    for run in results["runs"]:
        lines += ["", "## %s (essai %d) — %s" % (run["scenario"], run["attempt"], run["status"]), ""]
        for check in run.get("checks", []):
            lines.append("- `%s` (%s) : %s — %s" % (check["check"], check["level"], check["status"], check["detail"]))
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Scénarios de développement en session réelle de Claude Code.")
    parser.add_argument("--list", action="store_true", help="lister les scénarios et s'arrêter")
    parser.add_argument("--only", default="", help="identifiants séparés par des virgules (ex. A,F)")
    parser.add_argument("--execute", action="store_true", help="exécuter réellement (consomme du quota ou du crédit)")
    parser.add_argument("--repeat", type=int, default=1, help="exécutions par scénario (défaut 1)")
    parser.add_argument("--budget-usd", type=float, default=2.0, help="plafond par exécution (--max-budget-usd)")
    parser.add_argument("--model", help="modèle (sinon celui de Claude Code par défaut)")
    parser.add_argument("--claude", help="chemin de l'exécutable claude (sinon ENGSTD_CLAUDE, puis le PATH)")
    parser.add_argument("--output", help="dossier des résultats (défaut : nouveau dossier temporaire)")
    parser.add_argument("--keep", action="store_true", help="conserver les projets temporaires")
    parser.add_argument("--timeout", type=int, default=1200, help="délai par exécution, en secondes")
    parser.add_argument("--maven-cache", default=os.path.join(tempfile.gettempdir(), "engstd-scenario-maven"),
                        help="cache Maven du lanceur et des sessions (défaut : dossier temporaire du système)")
    args = parser.parse_args(argv)
    if args.repeat < 1 or args.budget_usd <= 0:
        parser.error("--repeat et --budget-usd doivent être positifs")

    scenarios, invalid = [], False
    for path, data in load_scenarios():
        problems = scenario_problems(path, data)
        for problem in problems:
            print("%s : %s" % (os.path.basename(path), problem), file=sys.stderr)
        invalid = invalid or bool(problems)
        scenarios.append(data)
    if invalid:
        return 2
    wanted = [s.strip() for s in args.only.split(",") if s.strip()]
    unknown = [w for w in wanted if w not in [s["id"] for s in scenarios]]
    if unknown:
        print("scénario inconnu : %s" % ", ".join(unknown), file=sys.stderr)
        return 2
    selected = [s for s in scenarios if not wanted or s["id"] in wanted]

    if args.list:
        for scenario in selected:
            print("%s  %-5s %-4s %s" % (scenario["id"], scenario["live"]["mode"],
                                        "§21" if scenario["mission"] else "", scenario["title"]))
        return 0
    claude = find_claude(args.claude)
    if not args.execute:
        print("Aperçu seulement : rien n'est exécuté, chaque scénario reste NOT_RUN (--execute pour exécuter).")
        for scenario in selected:
            print("\n[%s] %s\n  claude %s\n  demande : %s" % (scenario["id"], scenario["title"],
                                                             " ".join(claude_command("claude", scenario, args.budget_usd,
                                                                                     args.model)[1:]),
                                                             prompt_for(scenario).replace("\n", " ")))
        if not claude:
            print("\nclaude introuvable (--claude, ENGSTD_CLAUDE ou PATH) : --execute serait refusé.")
        return 0
    if not claude:
        print("claude introuvable (--claude, ENGSTD_CLAUDE ou PATH) : scénarios NOT_RUN", file=sys.stderr)
        return 2

    version = _run([claude, "--version"], REPO_ROOT).stdout.decode("utf-8", "replace").strip()
    output_dir = args.output or tempfile.mkdtemp(prefix="engstd-scenario-results-")
    os.makedirs(output_dir, exist_ok=True)
    results = {"generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
               "repository": repository_state(), "claude": {"version": version},
               "options": {"model": args.model, "budget_usd": args.budget_usd, "repeat": args.repeat,
                           "setting_sources": "project,local", "permission_mode": "dontAsk"},
               "runs": []}
    for scenario in selected:
        for attempt in range(1, args.repeat + 1):
            print("[%s] essai %d : %s…" % (scenario["id"], attempt, scenario["title"]), flush=True)
            record = run_scenario(scenario, claude, args, output_dir, attempt)
            results["runs"].append(record)
            print("  %s — %s" % (record["status"], record["reason"]), flush=True)
    with open(os.path.join(output_dir, "results.json"), "w", encoding="utf-8") as handle:
        json.dump(results, handle, ensure_ascii=False, indent=2)
    with open(os.path.join(output_dir, "results.md"), "w", encoding="utf-8") as handle:
        handle.write(markdown_summary(results))
    print("Résultats : %s" % output_dir)
    return 1 if any(r["status"] in ("FAIL", "ERROR") for r in results["runs"]) else 0


if __name__ == "__main__":
    sys.exit(main())
