"""Détection des technologies, composants, CI et indices de fonctionnalités d'un projet.

Lecture seule. Parcours limité en profondeur ; les dossiers générés ou de dépendances sont ignorés.
Les marqueurs de détection proviennent des manifestes de packs (`detection.markers`) : le moteur ne
contient aucune règle propre à une technologie.
"""

import fnmatch
import os
import re

from . import versions

MAX_DEPTH = 3
MAX_READ_BYTES = 2 * 1024 * 1024
SKIP_DIRS = {
    "node_modules", "dist", "build", "target", "out", "bin", "obj", "vendor", "venv", "coverage",
    "__pycache__", "Pods", "engineering-framework", "audits", "tmp", "temp",
}

CI_FILES = [
    ("github-actions", ".github/workflows", "*.yml"),
    ("github-actions", ".github/workflows", "*.yaml"),
    ("gitlab-ci", "", ".gitlab-ci.yml"),
    ("jenkins", "", "Jenkinsfile"),
    ("azure-pipelines", "", "azure-pipelines.yml"),
    ("bitbucket-pipelines", "", "bitbucket-pipelines.yml"),
    ("circleci", ".circleci", "config.yml"),
]

FEATURE_HINTS = {
    "containers": ["Dockerfile", "Containerfile", "*.Dockerfile", "docker-compose*.yml", "docker-compose*.yaml", "compose.yml", "compose.yaml"],
    "iac": ["*.tf", "Chart.yaml", "kustomization.yaml", "kustomization.yml", "*.bicep", "template.yaml", "serverless.yml", "cdk.json"],
}

LOCKFILES = [("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("package-lock.json", "npm"), ("npm-shrinkwrap.json", "npm")]


def _read(path):
    try:
        with open(path, "rb") as handle:
            return handle.read(MAX_READ_BYTES).decode("utf-8", "replace")
    except OSError:
        return ""


def walk(root, max_depth=MAX_DEPTH):
    """Produit (chemin_relatif, dossiers, fichiers) en ignorant les dossiers cachés et générés."""
    root = os.path.abspath(root)
    for current, dirs, files in os.walk(root):
        relative = os.path.relpath(current, root)
        depth = 0 if relative == "." else relative.count(os.sep) + 1
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS and depth < max_depth)
        yield ("." if relative == "." else relative.replace(os.sep, "/")), dirs, set(files)


def _marker_matches(directory, files, marker):
    if marker["file"] not in files:
        return False
    if "contains_any" not in marker and "not_contains" not in marker:
        return True
    content = _read(os.path.join(directory, marker["file"]))
    if "contains_any" in marker and not any(token in content for token in marker["contains_any"]):
        return False
    if "not_contains" in marker and any(token in content for token in marker["not_contains"]):
        return False
    return True


def _is_inside(child, parent):
    return parent == "." or child == parent or child.startswith(parent + "/")


def _extract_versions(directory, pack):
    found = {}
    for spec in pack["detection"].get("versions", []):
        if spec["name"] in found:
            continue
        path = os.path.join(directory, spec["file"])
        if not os.path.isfile(path):
            continue
        match = re.search(spec["regex"], _read(path), re.M)
        if match:
            found[spec["name"]] = match.group(1)
    return found


def _package_manager(project_root, directory):
    for base in (directory, project_root):
        for lockfile, manager in LOCKFILES:
            if os.path.isfile(os.path.join(base, lockfile)):
                return manager, lockfile
    return "npm", None


def detect_ci(project_root):
    systems = []
    for system, folder, pattern in CI_FILES:
        base = os.path.join(project_root, folder) if folder else project_root
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            if fnmatch.fnmatch(name, pattern) and os.path.isfile(os.path.join(base, name)):
                path = (folder + "/" + name) if folder else name
                systems.append({"system": system, "file": path})
    return systems


def detect_feature_hints(project_root):
    hints = {}
    for relative, _dirs, files in walk(project_root):
        for feature, patterns in FEATURE_HINTS.items():
            for name in sorted(files):
                if any(fnmatch.fnmatch(name, pattern) for pattern in patterns):
                    path = name if relative == "." else relative + "/" + name
                    hints.setdefault(feature, []).append(path)
    return {feature: paths[:10] for feature, paths in hints.items()}


def detect(project_root, catalog, max_depth=MAX_DEPTH):
    """Retourne {components, ci, feature_hints, warnings, unknown_stack}."""
    project_root = os.path.abspath(project_root)
    candidates = []
    for relative, _dirs, files in walk(project_root, max_depth):
        directory = project_root if relative == "." else os.path.join(project_root, relative)
        for pack_id in sorted(catalog.packs):
            pack = catalog.packs[pack_id]
            markers = [m["file"] for m in pack["detection"]["markers"] if _marker_matches(directory, files, m)]
            if markers:
                candidates.append({"pack": pack_id, "path": relative, "markers": sorted(set(markers)), "dir": directory})

    # Les détections imbriquées d'un même pack (multi-modules Maven/Gradle, projets d'un espace Angular)
    # sont rattachées au composant parent : les checks s'exécutent à la racine du build.
    candidates.sort(key=lambda c: (c["pack"], c["path"].count("/") if c["path"] != "." else -1, c["path"]))
    components, warnings = [], []
    for candidate in candidates:
        parent = next((c for c in components if c["pack"] == candidate["pack"] and _is_inside(candidate["path"], c["path"])), None)
        if parent is not None:
            parent["submodules"].append(candidate["path"])
            continue
        pack = catalog.packs[candidate["pack"]]
        detected_versions = _extract_versions(candidate["dir"], pack)
        support = {}
        for technology in pack["technologies"]:
            name = technology["name"]
            if name in detected_versions and pack["status"] != "implemented":
                support[name] = "unvalidated"
            elif name in detected_versions:
                ok = versions.satisfies(detected_versions[name], technology["supported"])
                support[name] = "unknown" if ok is None else ("supported" if ok else "unsupported")
                if ok is False:
                    warnings.append("%s (%s) : %s %s hors de la plage supportée %s" % (
                        candidate["pack"], candidate["path"], name, detected_versions[name], technology["supported"]))
            else:
                support[name] = "unknown"
        component = {
            "id": "%s@%s" % (candidate["pack"], candidate["path"]),
            "pack": candidate["pack"],
            "pack_status": pack["status"],
            "component": pack["component"],
            "path": candidate["path"],
            "markers": candidate["markers"],
            "versions": detected_versions,
            "version_support": support,
            "submodules": [],
        }
        if "package.json" in candidate["markers"] or os.path.isfile(os.path.join(candidate["dir"], "package.json")):
            manager, lockfile = _package_manager(project_root, candidate["dir"])
            component["package_manager"] = manager
            if lockfile is None:
                warnings.append("%s : aucun lockfile, gestionnaire de paquets supposé npm" % component["id"])
        alternatives = [name for name in pack["detection"].get("alternatives", []) if os.path.isfile(os.path.join(candidate["dir"], name))]
        if len(alternatives) > 1:
            warnings.append("%s : plusieurs systèmes de build (%s) ; les checks de chacun s'appliquent" % (
                component["id"], ", ".join(alternatives)))
        if pack["status"] != "implemented":
            warnings.append("%s : pack « %s » planifié — aucun contrôle ni check spécifique, seuls les contrôles du Core s'appliquent" % (
                component["id"], candidate["pack"]))
        components.append(component)

    components.sort(key=lambda c: (c["path"], c["pack"]))
    return {
        "components": components,
        "ci": detect_ci(project_root),
        "feature_hints": detect_feature_hints(project_root),
        "warnings": warnings,
        "unknown_stack": not components,
    }
