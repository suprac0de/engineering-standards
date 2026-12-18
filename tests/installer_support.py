"""Utilitaires communs aux tests des installateurs (install.sh et install.ps1).

Tout se passe dans des dossiers temporaires : aucun projet utilisateur n'est lu ni modifié.
"""

import hashlib
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

from support import FRAMEWORK_ROOT

REPO_ROOT = os.path.dirname(FRAMEWORK_ROOT)
INSTALL_SH = os.path.join(REPO_ROOT, "scripts", "install.sh")
INSTALL_PS1 = os.path.join(REPO_ROOT, "scripts", "install.ps1")
GIT = shutil.which("git")
# Dernier commit 1.x publié sur main : ce que les projets 1.x ont réellement installé.
LAST_1X_COMMIT = "5d7ef8a"
LEGACY_DIRS = ("policies", "checklists", "standards", "templates", "architecture", "quality-gates",
               "backend-spring", "frontend-angular", "audits")
BACKUPS = os.path.join("engineering-framework", ".backups")
LOCK = os.path.join("engineering-framework", "project", "framework.lock")


def find_bash():
    """bash pour install.sh. Sous Windows, seulement s'il est désigné explicitement (ENGSTD_TEST_BASH) :
    le bash.exe trouvé dans le PATH peut être celui de WSL, qui ne voit pas les chemins Windows."""
    explicit = os.environ.get("ENGSTD_TEST_BASH")
    if explicit:
        return shutil.which(explicit) or explicit
    if os.name == "nt":
        return None
    return shutil.which("bash")


def find_powershell():
    """PowerShell pour install.ps1 : ENGSTD_TEST_POWERSHELL, sinon pwsh (7+), sinon powershell (5.1, Windows)."""
    explicit = os.environ.get("ENGSTD_TEST_POWERSHELL")
    if explicit:
        return shutil.which(explicit) or explicit
    return shutil.which("pwsh") or shutil.which("powershell")


BASH = find_bash()
POWERSHELL = find_powershell()


def remove_tree(path, ignore_errors=False):
    """shutil.rmtree qui supprime aussi les fichiers en lecture seule (objets git sous Windows)."""
    def retry(function, target, _info):
        os.chmod(target, stat.S_IWRITE)
        function(target)
    try:
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=retry)
        else:
            shutil.rmtree(path, onerror=retry)
    except OSError:
        if not ignore_errors:
            raise


def git_env():
    env = dict(os.environ)
    env.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0",
                "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
                "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"})
    env.pop("ENGSTD_INSTALL_FAIL_AFTER", None)
    env.pop("ENGSTD_INSTALL_REPO_URL", None)
    return env


def snapshot(root):
    """Empreinte de toute l'arborescence (contenu et liens), pour vérifier qu'une opération n'a rien modifié."""
    state = {}
    for directory, dirs, files in os.walk(root):
        for name in dirs + files:
            path = os.path.join(directory, name)
            rel = os.path.relpath(path, root)
            if os.path.islink(path):
                state[rel] = "link:" + os.readlink(path)
            elif os.path.isdir(path):
                state[rel] = "dir"
            else:
                with open(path, "rb") as handle:
                    state[rel] = hashlib.sha256(handle.read()).hexdigest()
    return state


def installed_tree(root):
    """Arborescence installée comparable d'un installateur à l'autre : sans les sauvegardes (horodatées, avec un
    journal propre à chaque installateur) et avec le verrou privé de ses lignes de date et d'installateur."""
    state = {k: v for k, v in snapshot(root).items() if k != BACKUPS and not k.startswith(BACKUPS + os.sep)}
    lock = os.path.join(root, LOCK)
    if os.path.isfile(lock):
        with open(lock, encoding="utf-8", newline="") as handle:
            state[LOCK] = [line for line in handle.read().split("\n")
                           if not line.startswith(("installed_at:", "installer:"))]
    return state


def current_version():
    with open(os.path.join(REPO_ROOT, "VERSION"), encoding="utf-8") as handle:
        return handle.read().strip()


def history_available():
    if not GIT:
        return False
    try:
        out = subprocess.run([GIT, "-C", REPO_ROOT, "cat-file", "-e", LAST_1X_COMMIT + "^{commit}"],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=git_env())
        return out.returncode == 0
    except OSError:
        return False


def symlinks_supported(directory):
    probe = os.path.join(directory, "lien-test")
    try:
        os.symlink(directory, probe)
    except (OSError, NotImplementedError):
        return False
    os.remove(probe)
    return True


class InstallerFixture(unittest.TestCase):
    """Base commune : source distribuable temporaire et projet cible vide. Les sous-classes définissent install()."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="engstd-installer-")
        self.addCleanup(remove_tree, self.tmp, True)
        self.source = self.make_source()
        self.target = os.path.join(self.tmp, "projet")
        os.makedirs(self.target)

    def install(self, *args, source=True, env=None, target=None):
        raise NotImplementedError

    def make_source(self, name="source", version=None, extra=None, drop=()):
        """Copie distribuable du dépôt (VERSION, engineering-framework, skills, agents, rules, empreintes 1.x),
        modifiable."""
        root = os.path.join(self.tmp, name)
        ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
        shutil.copytree(os.path.join(REPO_ROOT, "engineering-framework"), os.path.join(root, "engineering-framework"),
                        ignore=ignore)
        for sub in ("skills", "agents", "rules"):
            shutil.copytree(os.path.join(REPO_ROOT, ".claude", sub), os.path.join(root, ".claude", sub))
        os.makedirs(os.path.join(root, "scripts"))
        shutil.copy(os.path.join(REPO_ROOT, "scripts", "legacy-checksums.txt"), os.path.join(root, "scripts"))
        self.write(os.path.join(root, "VERSION"), (version or current_version()) + "\n")
        for rel, content in (extra or {}).items():
            self.write(os.path.join(root, rel), content)
        for rel in drop:
            os.remove(os.path.join(root, rel))
        return root

    def write(self, path, content, mode="w"):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, mode, encoding="utf-8", newline="") as handle:
            handle.write(content)

    def read(self, rel, root=None):
        with open(os.path.join(root or self.target, rel), encoding="utf-8", newline="") as handle:
            return handle.read()

    def assertInstalled(self, args=(), code=0, **kwargs):
        rc, out = self.install(*args, **kwargs)
        self.assertEqual(code, rc, out)
        return out

    def lock(self, key, root=None):
        for line in self.read("engineering-framework/project/framework.lock", root).splitlines():
            if line.startswith(key + ":"):
                return line.split(":", 1)[1].strip().strip('"')
        return None

    def keep_only_1x_skills(self, target):
        """Installation 1.x dont il ne reste que les skills (engineering-framework/ supprimé ou jamais versionné)."""
        self.build_legacy_1x(target)
        shutil.rmtree(os.path.join(target, "engineering-framework"))

    def build_legacy_1x(self, target):
        """Reconstitue à l'identique une installation 1.x (dernier commit 1.x) dans `target`."""
        names = subprocess.run([GIT, "-C", REPO_ROOT, "ls-tree", "-r", "--name-only", LAST_1X_COMMIT],
                               stdout=subprocess.PIPE, check=True, env=git_env(), universal_newlines=True).stdout.split()
        for name in names:
            parts = name.split("/")
            if name.startswith(".claude/skills/") or name == "engineering-framework/CLAUDE.md" or \
                    (parts[0] == "engineering-framework" and len(parts) > 2 and parts[1] in LEGACY_DIRS) or \
                    name == "engineering-framework/project/project-profile.yml":
                content = subprocess.run([GIT, "-C", REPO_ROOT, "show", "%s:%s" % (LAST_1X_COMMIT, name)],
                                         stdout=subprocess.PIPE, check=True, env=git_env()).stdout
                path = os.path.join(target, *parts)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as handle:
                    handle.write(content)
        self.write(os.path.join(target, "engineering-framework", "quality-gates", "commands.md"), "# généré par la 1.x\n")
        self.write(os.path.join(target, ".claude", "skills", "ma-skill", "SKILL.md"), "---\nname: ma-skill\n---\n")
