"""`engstd claude-settings` et integrations/claude-code/settings.fragment.json : fragment limité à des règles `ask`
et à des hooks existants ; fusion idempotente qui conserve les autres clés ; aperçu sans écriture ; sauvegarde avant
écriture ; JSON invalide refusé ; retrait des seules entrées du framework. Tout se passe dans des dossiers temporaires.
"""

import json
import os
import re

from support import FRAMEWORK_ROOT, IsolatedTestCase

from engstd.claude_settings import fragment_problems, merge, remove

INTEGRATION = os.path.join(FRAMEWORK_ROOT, "integrations", "claude-code")
FRAGMENT = os.path.join(INTEGRATION, "settings.fragment.json")
KNOWN_TOOLS = {"Write", "Edit", "Bash", "PowerShell"}
EVENT_ARGUMENT = {"PreToolUse": "pre-tool-use", "PostToolUse": "post-tool-use"}
USER_SETTINGS = {
    "model": "opus",
    "permissions": {"allow": ["Bash(npm test)"], "ask": ["Bash(docker *)"]},
    "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo projet"}]}]},
    "env": {"DEBUG": "1"},
}


def load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


class FragmentTest(IsolatedTestCase):
    def test_fragment_only_proposes_ask_rules_and_framework_hooks(self):
        fragment = load(FRAGMENT)
        self.assertEqual([], fragment_problems(fragment))
        self.assertEqual({"permissions", "hooks"}, set(fragment))
        self.assertEqual({"ask"}, set(fragment["permissions"]))
        rules = fragment["permissions"]["ask"]
        self.assertEqual(len(rules), len(set(rules)))
        for rule in rules:
            self.assertRegex(rule, r"^(Bash|PowerShell|Read|Edit)\(.+\)$")
        for name in ("approvals.yml", "exceptions.yml"):
            self.assertIn("Edit(/engineering-framework/project/%s)" % name, rules)
        for event, groups in fragment["hooks"].items():
            self.assertIn(event, EVENT_ARGUMENT)
            for group in groups:
                self.assertTrue(set(group["matcher"].split("|")) <= KNOWN_TOOLS, group["matcher"])
                for handler in group["hooks"]:
                    self.assertLessEqual(handler["timeout"], 10)
                    match = re.match(r'^sh "\$\{CLAUDE_PROJECT_DIR\}/(engineering-framework/[^"]+)" ([a-z-]+)$',
                                     handler["command"])
                    self.assertIsNotNone(match, handler["command"])
                    script = os.path.join(os.path.dirname(FRAMEWORK_ROOT), *match.group(1).split("/"))
                    self.assertTrue(os.path.isfile(script), script)
                    self.assertEqual(EVENT_ARGUMENT[event], match.group(2))

    def test_invalid_fragments_are_detected(self):
        for fragment in ({"permissions": {"allow": ["Bash(*)"]}}, {"defaultMode": "acceptEdits"},
                         {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "prompt", "prompt": "x"}]}]}},
                         {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "x"}]}]}}):
            self.assertTrue(fragment_problems(fragment), fragment)


class MergeTest(IsolatedTestCase):
    def test_merge_is_idempotent_and_keeps_other_keys(self):
        fragment = load(FRAGMENT)
        merged, changes, _ = merge(USER_SETTINGS, fragment)
        self.assertTrue(changes)
        self.assertEqual("opus", merged["model"])
        self.assertEqual({"DEBUG": "1"}, merged["env"])
        self.assertEqual(["Bash(npm test)"], merged["permissions"]["allow"])
        self.assertEqual("Bash(docker *)", merged["permissions"]["ask"][0])
        self.assertEqual(list(USER_SETTINGS), list(merged)[:len(USER_SETTINGS)])
        again, changes_again, _ = merge(merged, fragment)
        self.assertEqual(merged, again)
        self.assertEqual([], changes_again)
        self.assertEqual({"matcher": "Bash", "hooks": [{"type": "command", "command": "echo projet"}]},
                         merged["hooks"]["PreToolUse"][0])

    def test_group_with_the_same_matcher_is_completed(self):
        fragment = {"hooks": {"PostToolUse": [{"matcher": "Write|Edit", "hooks": [
            {"type": "command", "command": "sh hook.sh", "timeout": 10}]}]}}
        current = {"hooks": {"PostToolUse": [{"matcher": "Write|Edit", "hooks": [{"type": "command", "command": "fmt"}]}]}}
        merged, changes, _ = merge(current, fragment)
        self.assertEqual(1, len(merged["hooks"]["PostToolUse"]))
        self.assertEqual(["fmt", "sh hook.sh"], [h["command"] for h in merged["hooks"]["PostToolUse"][0]["hooks"]])
        self.assertEqual(1, len(changes))

    def test_remove_restores_the_user_settings(self):
        fragment = load(FRAGMENT)
        merged, _, _ = merge(USER_SETTINGS, fragment)
        restored, changes = remove(merged, fragment)
        self.assertEqual(USER_SETTINGS, restored)
        self.assertEqual(len(fragment["permissions"]["ask"]) + 2, len(changes))
        empty, _ = remove(merge({}, fragment)[0], fragment)
        self.assertEqual({}, empty)

    def test_allow_rule_and_disabled_hooks_are_noted(self):
        fragment = load(FRAGMENT)
        _, _, notes = merge({"permissions": {"allow": ["Bash(git push *)"]}, "disableAllHooks": True}, fragment)
        self.assertTrue(any("Bash(git push *)" in n and "ask prévaut" in n for n in notes))
        self.assertTrue(any("disableAllHooks" in n for n in notes))


class ClaudeSettingsCliTest(IsolatedTestCase):
    def setUp(self):
        super().setUp()
        self.root = self.empty_project()
        self.local = os.path.join(self.root, ".claude", "settings.local.json")
        self.shared = os.path.join(self.root, ".claude", "settings.json")

    def run_cli(self, *args):
        return self.engstd("claude-settings", "--project", self.root, *args)

    def backups(self):
        base = os.path.join(self.root, "engineering-framework", ".backups")
        found = []
        for directory, _, files in os.walk(base):
            found += [os.path.join(directory, name) for name in files]
        return sorted(found)

    def test_preview_writes_nothing(self):
        code, out, err = self.run_cli()
        self.assertEqual(0, code, err)
        self.assertIn("Changements proposés :", out)
        self.assertIn("+ permissions.ask : Bash(git push *)", out)
        self.assertIn("Aperçu seulement", out)
        self.assertEqual([], os.listdir(self.root))

    def test_write_backup_idempotence_and_remove(self):
        self.write(self.local, json.dumps(USER_SETTINGS, indent=2) + "\n")
        with open(self.local, "rb") as handle:
            original = handle.read()
        code, out, err = self.run_cli("--write")
        self.assertEqual(0, code, err)
        self.assertIn("Écrit : .claude/settings.local.json ; sauvegarde : engineering-framework/.backups/", out)
        merged = load(self.local)
        self.assertEqual("opus", merged["model"])
        self.assertIn("Read(.env)", merged["permissions"]["ask"])
        [backup] = self.backups()
        with open(backup, "rb") as handle:
            self.assertEqual(original, handle.read())
        code, out, _ = self.run_cli("--write")
        self.assertIn("Rien à écrire.", out)
        self.assertEqual(1, len(self.backups()))
        code, out, err = self.run_cli("--remove", "--write")
        self.assertEqual(0, code, err)
        self.assertEqual(USER_SETTINGS, load(self.local))
        # Deux écritures (souvent dans la même seconde) : la sauvegarde de l'original n'est jamais écrasée.
        contents = []
        for path in self.backups():
            with open(path, "rb") as handle:
                contents.append(handle.read())
        self.assertEqual(2, len(contents))
        self.assertIn(original, contents)
        self.assertEqual(merged, json.loads([c for c in contents if c != original][0].decode("utf-8")))
        self.assertFalse(os.path.exists(self.shared))

    def test_shared_file_and_json_output(self):
        code, out, err = self.run_cli("--shared", "--write", "--json")
        self.assertEqual(0, code, err)
        data = json.loads(out)
        self.assertEqual(".claude/settings.json", data["file"])
        self.assertTrue(data["written"])
        self.assertIsNone(data["backup"])
        self.assertEqual(load(self.shared), data["settings"])
        self.assertFalse(os.path.exists(self.local))

    def test_invalid_existing_settings_are_refused_unchanged(self):
        for content in ("{ invalide", "[1, 2]", '{"permissions": ["Bash(*)"]}', '{"hooks": {"PreToolUse": {}}}'):
            self.write(self.local, content)
            code, out, err = self.run_cli("--write")
            self.assertEqual(2, code, content)
            self.assertIn("aucune modification", err)
            with open(self.local, encoding="utf-8") as handle:
                self.assertEqual(content, handle.read())
        self.assertEqual([], self.backups())
