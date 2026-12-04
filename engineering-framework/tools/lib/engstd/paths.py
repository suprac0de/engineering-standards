"""Résolution des racines (framework, projet), de la version du framework et des fichiers du projet.

Disposition installée :  <projet>/engineering-framework/{core,technology-packs,...,tools,project}
Dépôt source :           <dépôt>/engineering-framework/... et <dépôt>/VERSION
"""

import os
import re
import subprocess

ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FRAMEWORK_ROOT = os.path.abspath(os.path.join(ENGINE_DIR, "..", "..", ".."))
FRAMEWORK_DIRNAME = "engineering-framework"
_VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?$")


def is_framework_root(path):
    return os.path.isfile(os.path.join(path, "core", "controls", "catalog.yml"))


def framework_version(framework_root):
    """Version lue dans engineering-framework/VERSION (installé) ou ../VERSION (dépôt source)."""
    for candidate in (os.path.join(framework_root, "VERSION"), os.path.join(framework_root, "..", "VERSION")):
        if os.path.isfile(candidate):
            with open(candidate, "r", encoding="utf-8") as handle:
                text = handle.read().strip()
            if _VERSION_RE.match(text):
                return text
    return None


class ProjectPaths(object):
    """Chemins utilisés par une exécution du moteur."""

    def __init__(self, project_root=None, framework_root=None):
        if project_root:
            self.project_root = os.path.abspath(project_root)
        else:
            candidate = os.path.dirname(DEFAULT_FRAMEWORK_ROOT)
            self.project_root = candidate if os.path.basename(DEFAULT_FRAMEWORK_ROOT) == FRAMEWORK_DIRNAME else os.getcwd()
        if framework_root:
            self.framework_root = os.path.abspath(framework_root)
        else:
            local = os.path.join(self.project_root, FRAMEWORK_DIRNAME)
            self.framework_root = local if is_framework_root(local) else DEFAULT_FRAMEWORK_ROOT
        self.config_dir = os.path.join(self.project_root, FRAMEWORK_DIRNAME, "project")
        self.profile = os.path.join(self.config_dir, "project-profile.yml")
        self.exceptions = os.path.join(self.config_dir, "exceptions.yml")
        self.quality_gates = os.path.join(self.config_dir, "quality-gates.yml")
        self.architecture_rules = os.path.join(self.config_dir, "architecture-rules.yml")
        self.approvals = os.path.join(self.config_dir, "approvals.yml")
        self.audits_dir = os.path.join(self.project_root, "audits")

    def rel(self, path):
        """Chemin relatif à la racine du projet, séparateurs « / » (pour les rapports)."""
        try:
            relative = os.path.relpath(os.path.abspath(path), self.project_root)
        except ValueError:
            return path.replace(os.sep, "/")
        return relative.replace(os.sep, "/")


def git_info(project_root):
    """Commit, branche et état du dépôt git ; None si git est absent ou si ce n'est pas un dépôt.

    Commandes en lecture seule, sans shell, avec délai.
    """
    info = {"commit": None, "branch": None, "dirty": None}

    def run(args):
        try:
            completed = subprocess.run(
                ["git", "-C", project_root] + args,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=15, check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if completed.returncode != 0:
            return None
        return completed.stdout.decode("utf-8", "replace").strip()

    commit = run(["rev-parse", "HEAD"])
    if commit is None:
        return info
    info["commit"] = commit
    branch = run(["rev-parse", "--abbrev-ref", "HEAD"])
    info["branch"] = branch if branch and branch != "HEAD" else None
    status = run(["status", "--porcelain", "--untracked-files=no"])
    info["dirty"] = bool(status) if status is not None else None
    return info
