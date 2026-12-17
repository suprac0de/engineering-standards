"""Installation incomplète signalée par le moteur (engstd/installation.py).

Le projet est assemblé à la main, dans la disposition posée par les installateurs ; l'installation réelle est testée
par test_installer_sh.py et test_installer_ps1.py.
"""

import json
import os
import shutil
import unittest

from support import FRAMEWORK_ROOT, REPO_ROOT, IsolatedTestCase

from engstd.installation import DELIVERED, missing_files
from engstd.paths import ProjectPaths

AGENTS = os.path.join(".claude", "agents", "engineering-framework")
RULES = os.path.join(".claude", "rules", "engineering-framework")


class IncompleteInstallationTest(IsolatedTestCase):
    def setUp(self):
        super().setUp()
        self.root = self.empty_project()
        self.framework = os.path.join(self.root, "engineering-framework")
        shutil.copytree(FRAMEWORK_ROOT, self.framework, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        shutil.copytree(os.path.join(REPO_ROOT, ".claude", "skills"), os.path.join(self.root, ".claude", "skills"))
        for rel in (AGENTS, RULES):
            shutil.copytree(os.path.join(REPO_ROOT, rel), os.path.join(self.root, rel))
        self.manifest = os.path.join(self.framework, ".install-manifest")
        self.write(self.manifest, "# manifeste\n")

    def missing(self):
        return missing_files(ProjectPaths(self.root))

    def run_engine(self, *args):
        return self.engstd(*(args + ("--project", self.root)))

    def test_complete_installation_is_silent(self):
        self.assertEqual([], self.missing())
        code, _, err = self.run_engine("version")
        self.assertEqual((0, ""), (code, err))

    def test_agents_and_rules_left_out_by_an_old_installer_are_reported(self):
        shutil.rmtree(os.path.join(self.root, ".claude", "agents"))
        shutil.rmtree(os.path.join(self.root, ".claude", "rules"))
        missing = self.missing()
        self.assertEqual(8, len(missing), missing)
        self.assertIn(".claude/agents/engineering-framework/engineering-challenger.md", missing)
        self.assertIn(".claude/rules/engineering-framework/security.md", missing)
        for args in (("version",), ("validate",), ("detect",), ("route", "--list")):
            with self.subTest(command=args[0]):
                code, out, err = self.run_engine(*args)
                self.assertEqual(0, code, err)
                self.assertIn("installation incomplète : 8 fichier(s)", err)
                self.assertIn("Retélécharger l'installateur", err)
                self.assertNotIn("installation incomplète", out)

    def test_json_output_stays_valid(self):
        os.remove(os.path.join(self.root, ".claude", "skills", "code-review", "SKILL.md"))
        self.assertEqual([".claude/skills/code-review/SKILL.md"], self.missing())
        code, out, err = self.run_engine("validate", "--json")
        self.assertEqual(0, code)
        self.assertEqual([], json.loads(out)["errors"])
        self.assertIn("1 fichier(s)", err)

    def test_nothing_is_reported_outside_an_installed_project(self):
        shutil.rmtree(os.path.join(self.root, ".claude"))
        # Framework désigné par --framework, hors du projet.
        other = self.empty_project("autre")
        self.assertEqual([], missing_files(ProjectPaths(other, self.framework)))
        # Copie sans manifeste : dépôt source ou copie manuelle.
        os.remove(self.manifest)
        self.assertEqual([], self.missing())

    def test_unreadable_list_never_blocks_a_command(self):
        integration = os.path.join(self.framework, "integrations", "claude-code", "integration.yml")
        for content in ("skills: [", "- liste\n", "skills: texte\n", None):
            with self.subTest(content=content):
                if content is None:
                    os.remove(integration)
                else:
                    self.write(integration, content)
                self.assertEqual([], self.missing())
                self.assertEqual(0, self.run_engine("version")[0])

    def test_directories_match_the_integration_file(self):
        # Les trois listes existent et ne sont pas vides : sinon ce contrôle ne vérifierait plus rien.
        from engstd.yamlio import load_yaml
        data = load_yaml(os.path.join(FRAMEWORK_ROOT, "integrations", "claude-code", "integration.yml"))
        for key, directory_key, default, _ in DELIVERED:
            self.assertTrue(data[key], key)
            self.assertEqual(default, data[directory_key])


if __name__ == "__main__":
    unittest.main()
