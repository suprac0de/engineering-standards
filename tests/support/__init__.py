"""Outils communs aux tests : copies isolées des projets de démonstration, outils simulés, appel de la CLI."""

import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FRAMEWORK_ROOT = os.path.join(REPO_ROOT, "engineering-framework")
FIXTURES = os.path.join(REPO_ROOT, "tests", "fixtures")
FAKE_TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fake_tool.py")
ENGINE = os.path.join(FRAMEWORK_ROOT, "tools", "engstd.py")

sys.path.insert(0, os.path.join(FRAMEWORK_ROOT, "tools", "lib"))

from engstd import cli  # noqa: E402


class IsolatedTestCase(unittest.TestCase):
    """Chaque test travaille dans un dossier temporaire ; les projets de démonstration ne sont jamais modifiés."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="engstd-test-")
        self._saved_env = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._saved_env)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def project(self, name):
        target = os.path.join(self.tmp, name)
        shutil.copytree(os.path.join(FIXTURES, name), target)
        return target

    def empty_project(self, name="projet"):
        target = os.path.join(self.tmp, name)
        os.makedirs(target)
        return target

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)

    def fake_tools(self, *names, **scenarios):
        """Installe des outils simulés dans un dossier placé en tête du PATH."""
        bin_dir = os.path.join(self.tmp, "fake-bin")
        os.makedirs(bin_dir, exist_ok=True)
        for name in names:
            if os.name == "nt":
                path = os.path.join(bin_dir, name + ".cmd")
                self.write(path, '@"%s" "%s" %s %%*\r\n' % (sys.executable, FAKE_TOOL, name))
            else:
                path = os.path.join(bin_dir, name)
                self.write(path, '#!/bin/sh\nexec "%s" "%s" %s "$@"\n' % (sys.executable, FAKE_TOOL, name))
                os.chmod(path, 0o755)
        os.environ["PATH"] = bin_dir + os.pathsep + os.environ.get("PATH", "")
        for tool, scenario in scenarios.items():
            os.environ["ENGSTD_FAKE_%s" % tool.upper()] = scenario
        return bin_dir

    def isolate_path(self):
        """PATH réduit au dossier des outils simulés : aucun outil réel de la machine n'est exécuté."""
        bin_dir = os.path.join(self.tmp, "fake-bin")
        os.makedirs(bin_dir, exist_ok=True)
        os.environ["PATH"] = bin_dir

    def engstd(self, *args):
        """Appelle la CLI dans le processus ; retourne (code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = cli.main(list(args))
            except SystemExit as exc:  # erreurs d'usage argparse
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def report_from_output(self, project_root, stdout):
        """Charge le report.json annoncé par la ligne « Rapport : » de la sortie standard."""
        import json
        line = next(l for l in stdout.splitlines() if l.startswith("Rapport : "))
        first = line[len("Rapport : "):].split(", ")[0]
        directory = os.path.dirname(os.path.join(project_root, first))
        with open(os.path.join(directory, "report.json"), "r", encoding="utf-8") as handle:
            return json.load(handle), directory
