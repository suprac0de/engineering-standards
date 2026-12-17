"""Agents, rules et import de CLAUDE.md distribués aux projets : en-têtes, outils autorisés, portée, cohérence des
listes (integration.yml, routage, bloc CLAUDE.md) et fichiers cités existants.

Architecture : docs/architecture/development-framework.md (§10, §11, DF6, DF11).
"""

import os
import re
import unittest

import yaml

from support import FRAMEWORK_ROOT

from engstd.catalog import load_catalog
from engstd.yamlio import load_yaml

REPO_ROOT = os.path.dirname(FRAMEWORK_ROOT)
INTEGRATION = os.path.join(FRAMEWORK_ROOT, "integrations", "claude-code")

# Champs d'en-tête retenus pour un agent (DF6) : pas de permissionMode, de hooks, de skills préchargées ni d'isolation.
AGENT_FIELDS = ("name", "description", "tools", "model")
# Outils autorisés par agent : aucun n'écrit de fichier ni ne lance d'autre agent ; le challenger n'exécute rien.
AGENT_TOOLS = {
    "engineering-challenger": {"Read", "Grep", "Glob"},
    "verification-runner": {"Bash", "PowerShell", "Read", "Grep", "Glob"},
}
FORBIDDEN_TOOLS = {"Edit", "Write", "NotebookEdit", "Agent", "Task"}
MAX_DESCRIPTION = 350
MAX_RULE_LINES = 40
ENGINEERING_CLAUDE_MAX_LINES = 150
IMPORT_LINE = "@engineering-framework/CLAUDE.md"


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def split_frontmatter(text):
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not match:
        return None, text
    return yaml.safe_load(match.group(1)), match.group(2)


class ClaudeComponentsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.integration = load_yaml(os.path.join(INTEGRATION, "integration.yml"))
        cls.catalog = load_catalog(FRAMEWORK_ROOT)
        cls.agents_dir = os.path.join(REPO_ROOT, *cls.integration["agents_dir"].split("/"))
        cls.rules_dir = os.path.join(REPO_ROOT, *cls.integration["rules_dir"].split("/"))

    def test_declared_directories_are_the_installed_ones(self):
        # Les installateurs codent ces chemins en dur ; integration.yml les documente : ils doivent concorder.
        self.assertEqual(".claude/skills", self.integration["skills_dir"])
        self.assertEqual(".claude/agents/engineering-framework", self.integration["agents_dir"])
        self.assertEqual(".claude/rules/engineering-framework", self.integration["rules_dir"])
        for key in ("skills_dir", "agents_dir", "rules_dir"):
            self.assertTrue(os.path.isdir(os.path.join(REPO_ROOT, self.integration[key])), key)

    def test_every_agent_and_rule_is_declared_once(self):
        for directory, key in ((self.agents_dir, "agents"), (self.rules_dir, "rules")):
            present = sorted(n[:-3] for n in os.listdir(directory) if n.endswith(".md"))
            self.assertEqual(present, sorted(self.integration[key]), key)
            self.assertEqual(len(self.integration[key]), len(set(self.integration[key])), key)
            self.assertEqual([], [n for n in os.listdir(directory) if not n.endswith(".md")], key)

    def test_agent_frontmatter_and_tools(self):
        skills = set(self.integration["skills"]) | set(self.integration["internal_skills"])
        for name in self.integration["agents"]:
            text = read(os.path.join(self.agents_dir, name + ".md"))
            header, body = split_frontmatter(text)
            self.assertIsNotNone(header, name)
            self.assertEqual(list(AGENT_FIELDS[:2]), list(header)[:2], name)
            self.assertEqual([], [k for k in header if k not in AGENT_FIELDS], name)
            self.assertEqual(name, header["name"])
            self.assertNotIn(name, skills, "agent et skill du même nom : %s" % name)
            self.assertLessEqual(len(header["description"]), MAX_DESCRIPTION, name)
            self.assertIn(name, AGENT_TOOLS, "outils non définis pour l'agent %s" % name)
            tools = set(t.strip() for t in header["tools"].split(","))
            self.assertEqual(AGENT_TOOLS[name], tools, name)
            self.assertFalse(tools & FORBIDDEN_TOOLS, name)
            self.assertIn("project.reporting_language", body, name)
            self.assertIn("NOT_RUN", body, name)
        self.assertNotIn("Bash", AGENT_TOOLS["engineering-challenger"])

    def test_agents_are_routed(self):
        routed = [agent["id"] for agent in self.catalog.routing["agents"]]
        self.assertEqual(sorted(self.integration["agents"]), sorted(routed))
        challenger = read(os.path.join(self.agents_dir, "engineering-challenger.md"))
        for angle in self.catalog.routing["challenges"]["angles"]:
            self.assertIn(angle, challenger)

    def test_rule_frontmatter_scope_and_size(self):
        for name in self.integration["rules"]:
            text = read(os.path.join(self.rules_dir, name + ".md"))
            header, body = split_frontmatter(text)
            self.assertIsNotNone(header, name)
            self.assertEqual(["paths"], list(header), name)
            patterns = header["paths"]
            self.assertIsInstance(patterns, list, name)
            self.assertTrue(patterns, name)
            for pattern in patterns:
                self.assertIsInstance(pattern, str, name)
                self.assertRegex(pattern, r"^\*\*/[A-Za-z0-9_.*{},/-]+$", "%s : motif %s" % (name, pattern))
                self.assertNotIn("..", pattern, name)
            self.assertLessEqual(text.count("\n"), MAX_RULE_LINES, name)
            self.assertIn("engineering-standards", body, name)

    def test_no_instruction_is_repeated_across_rules(self):
        seen = {}
        repeated = []
        for name in self.integration["rules"]:
            _, body = split_frontmatter(read(os.path.join(self.rules_dir, name + ".md")))
            for item in re.split(r"\n(?=- )", body):
                if not item.startswith("- "):
                    continue
                key = " ".join(item.split()).lower()
                if key in seen:
                    repeated.append("%s et %s : %s" % (seen[key], name, key[:60]))
                seen[key] = name
        self.assertEqual([], repeated)

    def test_components_cite_existing_skills_and_files(self):
        skills = set(self.integration["skills"])
        problems = []
        for directory, names in ((self.agents_dir, self.integration["agents"]), (self.rules_dir, self.integration["rules"])):
            for name in names:
                text = read(os.path.join(directory, name + ".md"))
                for cited in re.findall(r"`([a-z]+(?:-[a-z]+)+)`", text):
                    if (cited.endswith(("-baseline", "-engineer", "-guardian", "-audit", "-review", "-challenge",
                                        "-workflow", "-completion", "-architect", "-designer"))
                            and cited not in skills):
                        problems.append("%s : skill inconnue %s" % (name, cited))
                for path in re.findall(r"`(engineering-framework/[^`<>*]+?)`", text):
                    if not os.path.exists(os.path.join(REPO_ROOT, path.rstrip("/"))) and \
                            not path.endswith("project/project-profile.yml"):
                        problems.append("%s : fichier absent %s" % (name, path))
        self.assertEqual([], problems)

    def test_claude_md_block_imports_the_framework_rules(self):
        block = read(os.path.join(INTEGRATION, "claude-md-block.md"))
        # Claude Code n'importe pas un chemin placé entre accents graves ni dans un bloc de code : ligne nue.
        self.assertIn("\n%s\n" % IMPORT_LINE, block)
        self.assertNotIn("`%s`" % IMPORT_LINE, block)
        self.assertNotIn("```", block)
        for name in self.integration["agents"]:
            self.assertIn("`%s`" % name, block)
        lines = read(os.path.join(FRAMEWORK_ROOT, "CLAUDE.md")).count("\n")
        self.assertLessEqual(lines, ENGINEERING_CLAUDE_MAX_LINES, "engineering-framework/CLAUDE.md, importé à chaque session")


if __name__ == "__main__":
    unittest.main()
