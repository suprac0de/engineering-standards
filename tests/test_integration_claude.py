"""Intégration Claude Code : cohérence entre les skills du dépôt, integration.yml, le bloc CLAUDE.md et la doc."""

import os
import re
import unittest

import yaml

from support import FRAMEWORK_ROOT

from engstd.yamlio import load_yaml

REPO_ROOT = os.path.dirname(FRAMEWORK_ROOT)
INTEGRATION = os.path.join(FRAMEWORK_ROOT, "integrations", "claude-code")
SKILLS_DIR = os.path.join(REPO_ROOT, ".claude", "skills")

# En-tête des skills : champs natifs de Claude Code retenus (docs/architecture/development-framework.md, DF4).
OPTIONAL_FRONTMATTER = ("argument-hint",)
# Claude Code charge au démarrage le nom et la description de chaque skill dans un budget limité (de l'ordre de 1 %
# de la fenêtre de contexte) : les skills propres au projet doivent aussi y trouver place.
MAX_DESCRIPTION = 350
MAX_DESCRIPTIONS_TOTAL = 6000
MAX_SKILL_LINES = 120


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


class ClaudeIntegrationTest(unittest.TestCase):
    def setUp(self):
        self.manifest = load_yaml(os.path.join(INTEGRATION, "integration.yml"))
        self.public = self.manifest["skills"]
        self.internal = self.manifest["internal_skills"]

    def test_every_skill_is_declared_once(self):
        present = sorted(d for d in os.listdir(SKILLS_DIR) if os.path.isdir(os.path.join(SKILLS_DIR, d)))
        self.assertEqual(present, sorted(self.public + self.internal))
        self.assertFalse(set(self.public) & set(self.internal))

    def test_simple_format_readable_by_installers(self):
        # Les installateurs lisent les lignes « ␣␣- id » sous la clé : aucune liste en ligne.
        text = read(os.path.join(INTEGRATION, "integration.yml"))
        lines = []
        current = None
        for line in text.splitlines():
            if re.match(r"^[a-z_]+:", line):
                current = line.split(":")[0]
            match = re.match(r"^  - ([a-z0-9][a-z0-9-]*)$", line)
            if match and current == "skills":
                lines.append(match.group(1))
        self.assertEqual(self.public, lines)

    def frontmatter(self, skill):
        text = read(os.path.join(SKILLS_DIR, skill, "SKILL.md"))
        match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        self.assertIsNotNone(match, skill)
        return match.group(1)

    def test_skill_frontmatter_is_native(self):
        for skill in self.public + self.internal:
            header = self.frontmatter(skill)
            keys = [line.split(":", 1)[0] for line in header.splitlines() if line and not line.startswith(" ")]
            self.assertEqual(["name", "description"], keys[:2], skill)
            self.assertEqual([], [k for k in keys[2:] if k not in OPTIONAL_FRONTMATTER], skill)
            self.assertEqual(len(keys), len(set(keys)), skill)
            self.assertIn("name: %s\n" % skill, header + "\n")

    def test_skill_descriptions_fit_the_listing_budget(self):
        total = 0
        for skill in self.public:
            description = yaml.safe_load(self.frontmatter(skill))["description"]
            self.assertLessEqual(len(description), MAX_DESCRIPTION, skill)
            total += len(description)
        self.assertLessEqual(total, MAX_DESCRIPTIONS_TOTAL)

    def test_skills_stay_short(self):
        for skill in self.public + self.internal:
            lines = read(os.path.join(SKILLS_DIR, skill, "SKILL.md")).count("\n")
            self.assertLessEqual(lines, MAX_SKILL_LINES, skill)

    def test_skill_lists_are_in_sync(self):
        block = read(os.path.join(INTEGRATION, "claude-md-block.md"))
        self.assertTrue(block.startswith("<!-- engineering-framework:start -->"))
        self.assertTrue(block.rstrip().endswith("<!-- engineering-framework:end -->"))
        framework_claude = read(os.path.join(FRAMEWORK_ROOT, "CLAUDE.md"))
        readme = read(os.path.join(REPO_ROOT, "README.md"))
        missing = ["%s : %s" % (where, skill) for skill in self.public
                   for where, text in (("bloc CLAUDE.md", block), ("engineering-framework/CLAUDE.md", framework_claude),
                                       ("README.md", readme))
                   if "`%s`" % skill not in text]
        self.assertEqual([], missing, "skills distribuées absentes de ces listes")
        for skill in self.internal:
            self.assertNotIn("`%s`" % skill, block)

    def test_skills_only_reference_existing_framework_files(self):
        missing = []
        for skill in self.public:
            text = read(os.path.join(SKILLS_DIR, skill, "SKILL.md"))
            for path in re.findall(r"`(engineering-framework/[^`<>*…]+?)`", text):
                path = path.split(" ")[0].rstrip("/")
                if path.endswith((".yml", ".md", ".py", ".json")) or os.path.isdir(os.path.join(REPO_ROOT, path)):
                    generated = ("project/approvals.yml", "project/exceptions.yml", "project/quality-gates.yml",
                                 "project/architecture-rules.yml", "project/framework.lock", "quality-gates/commands.md")
                    if path.endswith(generated):
                        continue
                    if not os.path.exists(os.path.join(REPO_ROOT, path)):
                        missing.append("%s : %s" % (skill, path))
        self.assertEqual([], missing)


if __name__ == "__main__":
    unittest.main()
