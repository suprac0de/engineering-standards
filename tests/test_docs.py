"""Documentation : liens relatifs valides et identifiants de contrôles existants dans tous les fichiers Markdown."""

import os
import re
import unittest

from support import FRAMEWORK_ROOT

from engstd.catalog import load_catalog

REPO_ROOT = os.path.dirname(FRAMEWORK_ROOT)
SKIP = {".git", "node_modules", "fixtures", "audits", ".backups"}
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
# Identifiant de contrôle cité entre accents graves : `SEC-AUTHZ-002`. Les intervalles « `X-001` à `X-006` » sont
# couverts puisque chaque borne est vérifiée.
CONTROL_REF = re.compile(r"`((?:SEC|CQ|ARC|PERF|TST|REL|OBS|DOC|DSO|MNT|SPRING|NG|MONO|MODMONO|MSVC|HYB|SLS|DJANGO|FLUTTER|REACT|NODE)"
                         r"(?:-[A-Z0-9]+)+-[0-9]{3})`")
# Fichiers où des identifiants fictifs ou hérités sont cités volontairement.
CONTROL_REF_EXEMPT = {"docs/controls/legacy-mapping.md"}


def _installed(path):
    relative = os.path.relpath(path, REPO_ROOT).replace(os.sep, "/")
    return relative.startswith(("engineering-framework/", ".claude/skills/", ".claude/agents/engineering-framework/",
                                ".claude/rules/engineering-framework/"))


def markdown_files():
    for directory, dirs, files in os.walk(REPO_ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP and not (d.startswith(".") and d != ".claude" and d != ".github")]
        for name in files:
            if name.endswith(".md"):
                yield os.path.join(directory, name)


class DocumentationTest(unittest.TestCase):
    def test_relative_links_resolve(self):
        broken = []
        for path in markdown_files():
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            text = re.sub(r"```.*?```", "", text, flags=re.S)
            for target in LINK.findall(text):
                if re.match(r"^[a-z]+:", target) or target.startswith("#"):
                    continue
                target = target.split("#", 1)[0]
                if not target:
                    continue
                resolved = os.path.normpath(os.path.join(os.path.dirname(path), target))
                if not os.path.exists(resolved):
                    broken.append("%s -> %s" % (os.path.relpath(path, REPO_ROOT), target))
                elif _installed(path) and not _installed(resolved):
                    # Seuls engineering-framework/ et les dossiers du framework sous .claude/ sont installés.
                    broken.append("%s -> %s (cible non installée dans les projets)" % (os.path.relpath(path, REPO_ROOT), target))
        self.assertEqual([], broken)

    def test_cited_controls_exist(self):
        catalog = load_catalog(FRAMEWORK_ROOT)
        unknown = []
        for path in markdown_files():
            relative = os.path.relpath(path, REPO_ROOT).replace(os.sep, "/")
            if relative in CONTROL_REF_EXEMPT:
                continue
            with open(path, encoding="utf-8") as handle:
                for number, line in enumerate(handle, 1):
                    for control_id in CONTROL_REF.findall(line):
                        if control_id not in catalog.controls:
                            unknown.append("%s:%d %s" % (relative, number, control_id))
        self.assertEqual([], unknown)


if __name__ == "__main__":
    unittest.main()
