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
LENS_SECTIONS = ["Questions", "Preuves à examiner", "Contrôles liés", "Sévérité indicative", "Ne pas signaler"]
PACK_GUIDES = {
    "java/spring-boot": ["java.md", "spring-boot.md", "spring-security.md", "spring-testing.md", "persistence.md"],
    "typescript/angular": ["typescript.md", "angular.md", "angular-security.md", "angular-testing.md"],
}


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

    def test_each_challenge_angle_has_its_sections_and_cites_existing_controls(self):
        angles = sorted(p for p in glob.glob(os.path.join(DEVELOPMENT, "challenges", "*.md"))
                        if not p.endswith("README.md"))
        self.assertEqual(sorted(self.catalog.routing["challenges"]["angles"]),
                         [os.path.basename(p)[:-3] for p in angles])
        for path in angles:
            name = os.path.basename(path)
            text = read(path)
            self.assertEqual(LENS_SECTIONS, re.findall(r"^## (.+)$", text, flags=re.M), name)
            parts = re.split(r"^## .+$", text, flags=re.M)
            questions = re.findall(r"^[0-9]+\. \*\*", parts[1], flags=re.M)
            self.assertGreaterEqual(len(questions), 6, "%s : questions de la mission" % name)
            for severity in ("`critical`", "`high`", "`medium`", "`low`"):
                self.assertIn(severity, parts[4], name)
            self.assertTrue(parts[5].strip(), "%s : rien d'exclu" % name)
            cited = set(CONTROL_ID.findall(text))
            self.assertTrue(cited, name)
            self.assertEqual([], sorted(c for c in cited if c not in self.catalog.controls), name)

    def test_pack_development_guides_open_with_versions_and_are_loaded(self):
        technology_skill = dict((t["pack"], t["skill"]) for t in self.catalog.routing["technologies"])
        skill_texts = dict((os.path.basename(os.path.dirname(p)), read(p))
                           for p in glob.glob(os.path.join(SKILLS_DIR, "*", "SKILL.md")))
        for pack_id, expected in sorted(PACK_GUIDES.items()):
            development = os.path.join(FRAMEWORK_ROOT, "technology-packs", *(pack_id.split("/") + ["development"]))
            prefix = "engineering-framework/technology-packs/%s/development/" % pack_id
            found = sorted(os.path.basename(p) for p in glob.glob(os.path.join(development, "*.md")))
            self.assertEqual(sorted(expected + ["README.md"]), found, pack_id)
            documents = self.catalog.packs[pack_id].get("documents", [])
            self.assertEqual([], [n for n in found if "development/" + n not in documents], pack_id)
            baseline = skill_texts[technology_skill[pack_id]]
            self.assertIn(prefix, baseline)
            index = read(os.path.join(development, "README.md"))
            listed = {}
            for name in expected:
                where = "%s/%s" % (pack_id, name)
                text = read(os.path.join(development, name))
                headings = re.findall(r"^## (.+)$", text, flags=re.M)
                self.assertEqual(("Versions", "Sources"), (headings[0], headings[-1]), where)
                sources = text.split("\n## Sources\n", 1)[1]
                self.assertRegex(sources, r"Consultées le [0-9]{4}-[0-9]{2}-[0-9]{2}", where)
                self.assertIn("https://", sources, where)
                cited = set(CONTROL_ID.findall(text))
                self.assertTrue(cited, where)
                self.assertEqual([], sorted(c for c in cited if c not in self.catalog.controls), where)
                rows = [line for line in index.splitlines() if line.startswith("| [`%s`](%s)" % (name, name))]
                self.assertEqual(1, len(rows), "%s absent de la carte des guides" % where)
                listed[name] = set(re.findall(r"`([a-z0-9-]+)`", rows[0].split("|")[3]))
                self.assertIn(technology_skill[pack_id], listed[name], where)
                self.assertIn("`%s`" % name, baseline, "%s absent de %s" % (where, technology_skill[pack_id]))
            # La colonne « Skills qui le chargent » est exacte dans les deux sens.
            for skill, text in sorted(skill_texts.items()):
                if skill == technology_skill[pack_id]:
                    continue
                for name in expected:
                    self.assertEqual(skill in listed[name], (prefix + name) in text, "%s : %s" % (skill, name))

    def test_delivery_report_template_has_the_end_states(self):
        text = read(os.path.join(FRAMEWORK_ROOT, "core", "templates", "delivery-report.md"))
        for state in ("READY_FOR_REVIEW", "INCOMPLETE", "BLOCKED"):
            self.assertIn("`%s`" % state, text)
        for heading in ("Vérifications exécutées", "Vérifications non exécutées (`NOT_RUN`)", "Risques connus",
                        "Impact", "Actions restantes"):
            self.assertIn(heading, text)

    def test_development_skills_never_claim_conformity_and_respect_the_language(self):
        routing = self.catalog.routing
        for name in routing["skills"] + ["development-workflow", routing["challenges"]["skill"]]:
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
