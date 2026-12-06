"""Couche développement : structure des principes et des guides, modèle de compte rendu, skills de développement."""

import glob
import os
import re
import unittest

from support import FRAMEWORK_ROOT, REPO_ROOT

from engstd.catalog import load_catalog

DEVELOPMENT = os.path.join(FRAMEWORK_ROOT, "core", "development")
SKILLS_DIR = os.path.join(REPO_ROOT, ".claude", "skills")
PRINCIPLE_FIELDS = ["**Objet**", "**Quand l'appliquer**", "**Quand s'en abstenir**",
                    "**Risques d'une application mécanique**", "**Contrôles liés**"]
CONTROL_ID = re.compile(r"`([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+-[0-9]{3})`")


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


class DevelopmentContentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog(FRAMEWORK_ROOT)

    def test_each_principle_states_when_to_apply_and_when_not(self):
        files = sorted(glob.glob(os.path.join(DEVELOPMENT, "principles", "*.md")))
        self.assertEqual(["architecture.md", "design.md", "evolution.md", "operability.md"],
                         [os.path.basename(f) for f in files])
        for path in files:
            blocks = re.split(r"^## ", read(path), flags=re.M)[1:]
            self.assertTrue(blocks, path)
            for block in blocks:
                title = block.splitlines()[0]
                positions = [block.find(field) for field in PRINCIPLE_FIELDS]
                self.assertNotIn(-1, positions, "%s : %s" % (os.path.basename(path), title))
                self.assertEqual(sorted(positions), positions, "%s : %s" % (os.path.basename(path), title))
                linked = CONTROL_ID.findall(block[positions[-1]:])
                self.assertTrue(linked, "%s : %s sans contrôle lié" % (os.path.basename(path), title))

    def test_each_guide_cites_existing_controls_and_is_used_by_a_skill(self):
        skills_text = "\n".join(read(p) for p in glob.glob(os.path.join(SKILLS_DIR, "*", "SKILL.md")))
        guides = sorted(glob.glob(os.path.join(DEVELOPMENT, "guides", "*.md")))
        self.assertEqual(7, len(guides))
        for path in guides:
            cited = set(CONTROL_ID.findall(read(path)))
            self.assertTrue(cited, path)
            self.assertEqual([], sorted(c for c in cited if c not in self.catalog.controls), path)
            relative = "engineering-framework/core/development/guides/%s" % os.path.basename(path)
            self.assertIn("`%s`" % relative, skills_text, "guide chargé par aucune skill : %s" % relative)

    def test_delivery_report_template_has_the_end_states(self):
        text = read(os.path.join(FRAMEWORK_ROOT, "core", "templates", "delivery-report.md"))
        for state in ("READY_FOR_REVIEW", "INCOMPLETE", "BLOCKED"):
            self.assertIn("`%s`" % state, text)
        for heading in ("Vérifications exécutées", "Vérifications non exécutées (`NOT_RUN`)", "Risques connus",
                        "Impact", "Actions restantes"):
            self.assertIn(heading, text)

    def test_development_skills_never_claim_conformity_and_respect_the_language(self):
        routing = self.catalog.routing
        for name in routing["skills"] + ["development-workflow"]:
            if name in routing["audits"]:
                continue  # skill d'audit existante (code-review), testée par ailleurs
            text = read(os.path.join(SKILLS_DIR, name, "SKILL.md"))
            self.assertIn("project.reporting_language", text, name)
            self.assertIsNone(re.search(r"\b(est|sont) (conforme|sûr|sécurisé)s?\b", text), name)

    def test_framework_claude_md_stays_short(self):
        lines = read(os.path.join(FRAMEWORK_ROOT, "CLAUDE.md")).count("\n")
        self.assertLessEqual(lines, 150)


if __name__ == "__main__":
    unittest.main()
