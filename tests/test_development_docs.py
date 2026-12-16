"""Guides d'utilisation du Development Framework : exemples conformes au moteur, catalogue complet, ancres valides."""

import glob
import json
import os
import re
import shlex
import subprocess
import sys
import unittest

from support import FRAMEWORK_ROOT

from engstd.catalog import load_catalog
from engstd.yamlio import load_yaml

REPO_ROOT = os.path.dirname(FRAMEWORK_ROOT)
DOCS = os.path.join(REPO_ROOT, "docs", "development-framework")
ENGINE = os.path.join(FRAMEWORK_ROOT, "tools", "engstd.py")
PROJECT = os.path.join(REPO_ROOT, "tests", "fixtures", "multi-stack")
# Ligne du tableau d'un exemple → clé de la sortie JSON de `engstd route`.
ROWS = {"Skills": "skills", "Skill technologique": "technology_skills", "Angles": "challenges",
        "Agents proposés": "agents", "Audits recommandés": "audits"}


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def anchors(text):
    """Ancres GitHub des titres : minuscules, ponctuation retirée, espaces en tirets."""
    text = re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)
    return {re.sub(r"[^\w\- ]", "", title.strip().lower()).replace(" ", "-")
            for title in re.findall(r"^#{1,6} (.+)$", text, re.M)}


class ExamplesTest(unittest.TestCase):
    def test_examples_show_the_engine_selection(self):
        text = read(os.path.join(DOCS, "examples.md"))
        sections = [s for s in re.split(r"^## ", text, flags=re.M)[1:] if re.match(r"\d+\. ", s)]
        self.assertEqual(6, len(sections))
        for section in sections:
            title = section.splitlines()[0]
            commands = re.findall(r"engstd\.py (route .+)", section)
            self.assertEqual(1, len(commands), title)
            process = subprocess.run([sys.executable, ENGINE] + shlex.split(commands[0])
                                     + ["--project", PROJECT, "--framework", FRAMEWORK_ROOT, "--json"],
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8",
                                     env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            self.assertEqual(0, process.returncode, "%s : %s" % (title, process.stderr))
            result = json.loads(process.stdout)
            self.assertEqual([], result["warnings"], title)
            for row, key in ROWS.items():
                with self.subTest(example=title, row=row):
                    cell = re.search(r"^\| %s \| (.*) \|$" % row, section, re.M)
                    self.assertIsNotNone(cell)
                    self.assertEqual([entry["id"] for entry in result[key]], re.findall(r"`([a-z-]+)`", cell.group(1)))


class CatalogueTest(unittest.TestCase):
    def test_every_distributed_component_is_documented(self):
        manifest = load_yaml(os.path.join(FRAMEWORK_ROOT, "integrations", "claude-code", "integration.yml"))
        routing = load_catalog(FRAMEWORK_ROOT).routing
        expected = {"skills.md": manifest["skills"] + routing["challenges"]["angles"],
                    "claude-code.md": manifest["agents"] + manifest["rules"],
                    "workflows.md": [entry["id"] for key in ("sizes", "task_types", "signals") for entry in routing[key]]}
        missing = ["%s : %s" % (name, item) for name, items in expected.items()
                   for item in items if "`%s`" % item not in read(os.path.join(DOCS, name))]
        self.assertEqual([], missing)

    def test_entry_page_links_every_guide(self):
        index = read(os.path.join(DOCS, "README.md"))
        names = {os.path.basename(path) for path in glob.glob(os.path.join(DOCS, "*.md"))} - {"README.md"}
        self.assertEqual([], sorted(name for name in names if "](%s)" % name not in index))

    def test_anchors_resolve(self):
        broken = []
        for path in glob.glob(os.path.join(DOCS, "*.md")):
            for target in re.findall(r"\]\(([^)\s]*#[^)\s]+)\)", read(path)):
                if re.match(r"^[a-z]+:", target):
                    continue
                name, anchor = target.split("#", 1)
                file = os.path.normpath(os.path.join(DOCS, name)) if name else path
                if anchor not in anchors(read(file)):
                    broken.append("%s -> %s" % (os.path.basename(path), target))
        self.assertEqual([], broken)


if __name__ == "__main__":
    unittest.main()
