"""Fitness functions d'architecture : vérification des dépendances entre modules déclarés.

Analyse statique des imports (Java : `import` ; TypeScript/JavaScript : `import … from`, `export … from`,
`import()`, `require()`). Limites : réflexion, injection par nom, configuration et base de données partagée
ne sont pas vues ; les imports en commentaire sont comptés.
"""

import fnmatch
import os
import re

from .detect import SKIP_DIRS

JAVA_EXT = (".java",)
SCRIPT_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
MAX_FILE_BYTES = 2 * 1024 * 1024
DEFAULT_CONTROLS = {"forbidden": "ARC-BOUND-001", "allowed_only": "ARC-BOUND-001", "no_cycles": "ARC-DEP-001", "naming": "ARC-NAME-001"}

_JAVA_PACKAGE = re.compile(r"^\s*package\s+([A-Za-z_][\w.]*)\s*;", re.M)
_JAVA_IMPORT = re.compile(r"^\s*import\s+(?:static\s+)?([A-Za-z_][\w.]*?)(?:\.\*)?\s*;", re.M)
_SCRIPT_IMPORT = re.compile(
    r"(?:^|[^\w$.])(?:import|export)\s+(?:[^'\"`;]*?\s+from\s+)?(['\"])([^'\"\n]+)\1"
    r"|(?:^|[^\w$.])(?:require|import)\(\s*(['\"])([^'\"\n]+)\3\s*\)",
    re.M,
)


class FitnessConfigError(Exception):
    pass


def _match_any(name, patterns):
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)


def _line_of(text, offset):
    return text.count("\n", 0, offset) + 1


class _Modules(object):
    def __init__(self, modules):
        self.names = [m["name"] for m in modules]
        self.by_package = []
        self.by_path = []
        for module in modules:
            for package in module.get("java_packages", []):
                self.by_package.append((package, module["name"]))
            for path in module.get("paths", []):
                self.by_path.append((path.strip("/").replace("\\", "/"), module["name"]))
        self.by_package.sort(key=lambda item: -len(item[0]))
        self.by_path.sort(key=lambda item: -len(item[0]))

    def for_package(self, dotted):
        for package, name in self.by_package:
            if dotted == package or dotted.startswith(package + "."):
                return name
        return None

    def for_path(self, relative):
        for path, name in self.by_path:
            if relative == path or relative.startswith(path + "/"):
                return name
        return None


def _validate_rules(config, modules):
    errors = []
    for rule in config["rules"]:
        kind = rule["type"]
        if kind in ("forbidden", "allowed_only") and ("from" not in rule or "to" not in rule):
            errors.append("règle %s : `from` et `to` obligatoires pour %s" % (rule["id"], kind))
        if kind == "naming" and ("module" not in rule or "pattern" not in rule):
            errors.append("règle %s : `module` et `pattern` obligatoires pour naming" % rule["id"])
        if kind == "naming":
            try:
                re.compile(rule.get("pattern", ""))
            except re.error as exc:
                errors.append("règle %s : expression régulière invalide (%s)" % (rule["id"], exc))
        for key in ("from", "to", "module"):
            for pattern in rule.get(key, []):
                if not any(fnmatch.fnmatchcase(name, pattern) for name in modules.names):
                    errors.append("règle %s : `%s` vise un module inexistant (%s)" % (rule["id"], key, pattern))
    ids = [rule["id"] for rule in config["rules"]]
    for duplicate in sorted(set(i for i in ids if ids.count(i) > 1)):
        errors.append("identifiant de règle dupliqué : %s" % duplicate)
    names = modules.names
    for duplicate in sorted(set(n for n in names if names.count(n) > 1)):
        errors.append("module dupliqué : %s" % duplicate)
    return errors


def _iter_files(project_root, source_roots, excludes):
    for source_root in source_roots:
        base = os.path.normpath(os.path.join(project_root, source_root))
        if not os.path.isdir(base):
            continue
        for current, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS)
            for name in sorted(files):
                if not name.endswith(JAVA_EXT + SCRIPT_EXT):
                    continue
                path = os.path.join(current, name)
                relative = os.path.relpath(path, project_root).replace(os.sep, "/")
                if any(fnmatch.fnmatch(relative, pattern) for pattern in excludes):
                    continue
                yield path, relative


def _read(path):
    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            return None
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def _resolve_script(relative, specifier, aliases):
    if specifier.startswith("."):
        joined = os.path.normpath(os.path.join(os.path.dirname(relative), specifier)).replace(os.sep, "/")
        return None if joined.startswith("..") else joined
    for prefix, target in sorted(aliases.items(), key=lambda item: -len(item[0])):
        if specifier.startswith(prefix):
            return os.path.normpath(target.rstrip("/") + "/" + specifier[len(prefix):]).replace(os.sep, "/")
    return None  # paquet externe


def _cycles(nodes, edges):
    """Composantes fortement connexes (Tarjan, itératif) de taille >= 2."""
    graph = dict((node, sorted(set(edges.get(node, ())))) for node in nodes)
    index, low, on_stack, stack, result = {}, {}, set(), [], []
    counter = [0]
    for start in sorted(graph):
        if start in index:
            continue
        work = [(start, 0)]
        while work:
            node, position = work.pop()
            if position == 0:
                index[node] = low[node] = counter[0]
                counter[0] += 1
                stack.append(node)
                on_stack.add(node)
            successors = graph.get(node, [])
            if position < len(successors):
                work.append((node, position + 1))
                nxt = successors[position]
                if nxt not in index:
                    work.append((nxt, 0))
                elif nxt in on_stack:
                    low[node] = min(low[node], index[nxt])
                continue
            if low[node] == index[node]:
                component = []
                while True:
                    item = stack.pop()
                    on_stack.discard(item)
                    component.append(item)
                    if item == node:
                        break
                if len(component) > 1:
                    result.append(sorted(component))
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
    return result


def run_fitness(project_root, config):
    """Exécute les règles. Lève FitnessConfigError si la configuration est incohérente."""
    modules = _Modules(config["modules"])
    errors = _validate_rules(config, modules)
    if errors:
        raise FitnessConfigError("; ".join(errors))
    source_roots = config.get("source_roots") or ["."]
    excludes = config.get("exclude") or []
    aliases = config.get("aliases") or {}

    edges = {}      # (src, dst) -> premier emplacement
    file_module = {}
    scanned = unassigned = 0
    for path, relative in _iter_files(project_root, source_roots, excludes):
        text = _read(path)
        if text is None:
            continue
        scanned += 1
        if relative.endswith(JAVA_EXT):
            package = _JAVA_PACKAGE.search(text)
            source = modules.for_package(package.group(1)) if package else None
            source = source or modules.for_path(relative)
            targets = [(modules.for_package(m.group(1)), m.start(1), m.group(1)) for m in _JAVA_IMPORT.finditer(text)]
        else:
            source = modules.for_path(relative)
            targets = []
            for m in _SCRIPT_IMPORT.finditer(text):
                specifier = m.group(2) or m.group(4)
                offset = m.start(2) if m.group(2) else m.start(4)
                resolved = _resolve_script(relative, specifier, aliases)
                targets.append((modules.for_path(resolved) if resolved else None, offset, specifier))
        if source is None:
            unassigned += 1
            continue
        file_module[relative] = source
        for target, offset, specifier in targets:
            if target is None or target == source:
                continue
            edges.setdefault((source, target), []).append({"file": relative, "line": _line_of(text, offset), "import": specifier})

    violations = []
    for rule in config["rules"]:
        kind = rule["type"]
        control = rule.get("control") or DEFAULT_CONTROLS[kind]
        severity = rule.get("severity") or ("low" if kind == "naming" else "medium")
        base = {"rule_id": rule["id"], "type": kind, "control": control, "severity": severity}
        if kind in ("forbidden", "allowed_only"):
            for (src, dst), locations in sorted(edges.items()):
                if not _match_any(src, rule["from"]):
                    continue
                broken = _match_any(dst, rule["to"]) if kind == "forbidden" else not _match_any(dst, rule["to"])
                if broken:
                    for location in locations:
                        item = dict(base)
                        item.update(location)
                        item["message"] = "%s → %s interdit par la règle %s (%s)" % (src, dst, rule["id"], location["import"])
                        violations.append(item)
        elif kind == "no_cycles":
            scope = [n for n in modules.names if _match_any(n, rule.get("module") or ["*"])]
            adjacency = {}
            for (src, dst) in edges:
                if src in scope and dst in scope:
                    adjacency.setdefault(src, []).append(dst)
            for cycle in _cycles(scope, adjacency):
                sample = next(((s, d) for (s, d) in sorted(edges) if s in cycle and d in cycle), None)
                location = edges[sample][0] if sample else {"file": None, "line": None}
                item = dict(base)
                item.update({"file": location["file"], "line": location["line"]})
                item["message"] = "cycle de dépendances entre modules : %s" % " ↔ ".join(cycle)
                violations.append(item)
        elif kind == "naming":
            pattern = re.compile(rule["pattern"])
            for relative, module in sorted(file_module.items()):
                if _match_any(module, rule["module"]) and not pattern.search(os.path.basename(relative)):
                    item = dict(base)
                    item.update({"file": relative, "line": None})
                    item["message"] = "nom de fichier non conforme à %s (règle %s)" % (rule["pattern"], rule["id"])
                    violations.append(item)

    counts = {}
    for module in file_module.values():
        counts[module] = counts.get(module, 0) + 1
    return {
        "files_scanned": scanned,
        "files_unassigned": unassigned,
        "modules": dict((name, counts.get(name, 0)) for name in modules.names),
        "dependencies": len(edges),
        "violations": violations,
        "rules_by_control": sorted(set(r.get("control") or DEFAULT_CONTROLS[r["type"]] for r in config["rules"])),
    }
