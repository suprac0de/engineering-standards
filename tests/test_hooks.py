"""Hooks Claude Code (integrations/claude-code/hooks/) : exécutés réellement sur des entrées JSON simulées, dans des
dossiers temporaires. Décision `ask` et sa raison, absence de sortie quand il n'y a rien à signaler, entrées
invalides signalées (code 1, jamais de faux succès), chemins Windows, aucune écriture, durée.

Les faux secrets sont construits par concaténation : aucune valeur détectable n'est écrite dans ce fichier.
Sans git, les cas de migration suivie par git sont ignorés (NOT_RUN) ; sans bash, ceux du lanceur aussi.
"""

import importlib.util
import json
import os
import subprocess
import sys
import time
import unittest

from installer_support import BASH, GIT, git_env, snapshot
from support import FRAMEWORK_ROOT, IsolatedTestCase

HOOKS = os.path.join(FRAMEWORK_ROOT, "integrations", "claude-code", "hooks")
HOOK = os.path.join(HOOKS, "engstd_hook.py")
LAUNCHER = os.path.join(HOOKS, "run-hook.sh")
MAX_SECONDS = 5

PRIVATE_KEY = "-----BEGIN " + "OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXktdjEAAAA\n"
AWS_KEY = "AKIA" + "IOSFODNN7" + "EXAMPLE"
GITHUB_TOKEN = "ghp" + "_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"


def load_module():
    """Module du hook, chargé sans écrire de cache de bytecode dans le dépôt."""
    saved, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location("engstd_hook", HOOK)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = saved
    return module


class HookTestCase(IsolatedTestCase):
    def setUp(self):
        super().setUp()
        self.root = self.empty_project()

    def run_hook(self, event, payload, raw=None, root=None):
        if raw is None:
            payload = dict(payload, hook_event_name={"pre-tool-use": "PreToolUse", "post-tool-use": "PostToolUse"}[event],
                           cwd=root or self.root, session_id="test")
            raw = json.dumps(payload).encode("utf-8")
        env = dict(os.environ, CLAUDE_PROJECT_DIR=root or self.root)
        start = time.time()
        result = subprocess.run([sys.executable, "-I", HOOK, event], input=raw, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, env=env, cwd=self.root, timeout=30)
        self.assertLess(time.time() - start, MAX_SECONDS)
        return result.returncode, result.stdout.decode("utf-8"), result.stderr.decode("utf-8")

    def decision(self, tool, tool_input, root=None):
        """Raison de la demande de confirmation, ou None si le hook ne dit rien."""
        code, out, err = self.run_hook("pre-tool-use", {"tool_name": tool, "tool_input": tool_input}, root=root)
        self.assertEqual(0, code, err)
        self.assertEqual("", err)
        if not out.strip():
            return None
        output = json.loads(out)["hookSpecificOutput"]
        self.assertEqual({"hookEventName", "permissionDecision", "permissionDecisionReason"}, set(output))
        self.assertEqual("PreToolUse", output["hookEventName"])
        self.assertEqual("ask", output["permissionDecision"])
        self.assertTrue(output["permissionDecisionReason"].startswith("engineering-standards : "))
        return output["permissionDecisionReason"]


class SecretHookTest(HookTestCase):
    def test_recognisable_secrets_ask_without_echoing_them(self):
        cases = [
            ("Write", {"file_path": os.path.join(self.root, "id_ed25519"), "content": PRIVATE_KEY}, "clé privée", "b3BlbnNz"),
            ("Edit", {"file_path": os.path.join(self.root, "src", "app.yml"), "old_string": "key: x",
                      "new_string": "key: " + AWS_KEY, "replace_all": False}, "clé d'accès AWS", AWS_KEY),
            ("Write", {"file_path": os.path.join(self.root, "ci.sh"), "content": "TOKEN=" + GITHUB_TOKEN}, "jeton GitHub",
             GITHUB_TOKEN),
            ("Write", {"file_path": os.path.join(self.root, "app.properties"),
                       "content": "url=postgresql://app:" + "Sup3rS3cret" + "@db:5432/app"},
             "chaîne de connexion avec mot de passe", "Sup3rS3cret"),
        ]
        for tool, tool_input, kind, secret in cases:
            reason = self.decision(tool, tool_input)
            self.assertIsNotNone(reason, kind)
            self.assertIn(kind, reason)
            self.assertIn("SEC-SECRET-001", reason)
            self.assertNotIn(secret, reason)

    def test_placeholders_and_ordinary_content_pass_silently(self):
        for content in ("url=postgresql://app:${DB_PASSWORD}@db/app", "password: <mot-de-passe>",
                        "spring.datasource.password=${DB_PASSWORD}", "public class Facture {}\n", ""):
            self.assertIsNone(self.decision("Write", {"file_path": os.path.join(self.root, "a.txt"), "content": content}),
                              content)


class CommandHookTest(HookTestCase):
    def test_destructive_commands_ask(self):
        cases = [
            ("Bash", "git push --force origin feature", "git push forcé"),
            ("Bash", "git push -f", "git push forcé"),
            ("Bash", "git push --force-with-lease origin feature", "git push forcé"),
            ("Bash", "git push origin +feature", "git push forcé"),
            ("Bash", "git push origin --delete main", "branche principale"),
            ("Bash", "git push origin :master", "branche principale"),
            ("Bash", "cd app && git -C repo reset --hard HEAD~1", "git reset --hard"),
            ("Bash", "git clean -xdf", "git clean forcé"),
            ("Bash", "git branch -D feature/old", "git branch -D"),
            ("Bash", "git branch -d main", "branche principale"),
            ("Bash", "rm -rf build/ && echo ok", "suppression récursive"),
            ("Bash", "sudo rm -r -f /srv/data", "suppression récursive"),
            ("Bash", "./mvnw flyway:clean", "flyway clean"),
            ("Bash", "flyway -url=jdbc:x clean", "flyway clean"),
            ("Bash", "./gradlew flywayClean", "flyway clean"),
            ("Bash", "liquibase drop-all", "liquibase drop-all"),
            ("Bash", "echo 'DROP TABLE factures;' | psql -h db app", "DROP ou TRUNCATE"),
            ("Bash", "mysql app -e \"truncate table logs\"", "DROP ou TRUNCATE"),
            ("Bash", "bash -c 'git reset --hard'", "git reset --hard"),
            ("PowerShell", "Remove-Item -Recurse -Force .\\dist", "suppression récursive"),
            ("PowerShell", "rm -r -fo C:\\projet\\build", "suppression récursive"),
            ("PowerShell", "git push --force", "git push forcé"),
        ]
        for tool, command, expected in cases:
            reason = self.decision(tool, {"command": command, "description": "test"})
            self.assertIsNotNone(reason, command)
            self.assertIn("commande destructrice", reason)
            self.assertIn(expected, reason, command)

    def test_ordinary_commands_pass_silently(self):
        cases = [
            ("Bash", "git push -u origin feature"), ("Bash", "git push"), ("Bash", "git reset --soft HEAD~1"),
            ("Bash", "git clean -n"), ("Bash", "git branch -d feature/merged"), ("Bash", "npm test"),
            ("Bash", "rm -rf /tmp/build-cache \"$TMPDIR/x\""), ("Bash", "rm fichier.txt"),
            ("Bash", "grep -rn 'DROP TABLE' src/"), ("Bash", "./mvnw -q verify"), ("Bash", "flyway migrate"),
            ("PowerShell", "Remove-Item -Recurse $env:TEMP\\work"), ("PowerShell", "Get-ChildItem -Recurse"),
            ("Bash", ""),
        ]
        for tool, command in cases:
            self.assertIsNone(self.decision(tool, {"command": command}), command)


class ProtectedFileHookTest(HookTestCase):
    def test_human_decisions_are_protected_with_windows_paths(self):
        reason = self.decision("Edit", {"file_path": os.path.join(self.root, "engineering-framework", "project",
                                                                  "exceptions.yml"), "old_string": "a", "new_string": "b"})
        self.assertIn("engineering-framework/project/exceptions.yml enregistre des décisions humaines", reason)
        # Chemins Windows (séparateurs, casse de la lettre de lecteur, forme Git Bash) traités sur tout système.
        for path, root in (("C:\\Projet\\engineering-framework\\project\\approvals.yml", "c:\\Projet"),
                           ("c:/Projet/engineering-framework/project/approvals.yml", "/c/Projet")):
            reason = self.decision("Write", {"file_path": path, "content": "x"}, root=root)
            self.assertIn("engineering-framework/project/approvals.yml enregistre des décisions humaines", reason)
        self.assertIsNone(self.decision("Write", {"file_path": "D:\\Autre\\engineering-framework\\project\\approvals.yml",
                                                  "content": "x"}, root="C:\\Projet"))

    def test_installed_framework_files_are_protected(self):
        self.write(os.path.join(self.root, "engineering-framework", ".install-manifest"),
                   "# manifeste\n%s  engineering-framework/core/policies/security-policy.md\n"
                   "%s  .claude/skills/code-review/SKILL.md\n" % ("a" * 64, "b" * 64))
        for rel in ("engineering-framework/core/policies/security-policy.md", ".claude/skills/code-review/SKILL.md"):
            reason = self.decision("Edit", {"file_path": os.path.join(self.root, *rel.split("/")), "old_string": "a",
                                            "new_string": "b"})
            self.assertIn("%s est un fichier installé du framework" % rel, reason)
        self.assertIsNone(self.decision("Write", {"file_path": os.path.join(self.root, "src", "Main.java"), "content": "x"}))

    @unittest.skipUnless(GIT, "git indisponible : migration suivie par git NOT_RUN")
    def test_tracked_flyway_migration_is_protected(self):
        migrations = os.path.join(self.root, "src", "main", "resources", "db", "migration")
        self.write(os.path.join(migrations, "V1__init.sql"), "create table t (id int);\n")
        self.write(os.path.join(migrations, "R__vues.sql"), "create view v as select 1;\n")
        env = git_env()
        subprocess.run([GIT, "init", "-q", self.root], check=True, env=env)
        subprocess.run([GIT, "-C", self.root, "add", "."], check=True, env=env)
        subprocess.run([GIT, "-C", self.root, "commit", "-q", "-m", "init"], check=True, env=env)
        self.write(os.path.join(migrations, "V2__ajout.sql"), "alter table t add c int;\n")
        reason = self.decision("Edit", {"file_path": os.path.join(migrations, "V1__init.sql"), "old_string": "int",
                                        "new_string": "bigint"})
        self.assertIn("V1__init.sql est une migration versionnée déjà suivie par git", reason)
        for name in ("V2__ajout.sql", "R__vues.sql", "V3__nouvelle.sql"):
            self.assertIsNone(self.decision("Write", {"file_path": os.path.join(migrations, name), "content": "x"}), name)


class PostToolUseHookTest(HookTestCase):
    def context(self, tool_input, tool_response):
        code, out, err = self.run_hook("post-tool-use", {"tool_name": "Edit", "tool_input": tool_input,
                                                         "tool_response": tool_response})
        self.assertEqual(0, code, err)
        if not out.strip():
            return None
        output = json.loads(out)["hookSpecificOutput"]
        self.assertEqual({"hookEventName", "additionalContext"}, set(output))
        self.assertEqual("PostToolUse", output["hookEventName"])
        return output["additionalContext"]

    def test_dependency_manifest_reminder(self):
        for rel in ("pom.xml", "backend/build.gradle.kts", "frontend/package.json", "gradle/libs.versions.toml"):
            context = self.context({"file_path": os.path.join(self.root, *rel.split("/"))},
                                   {"filePath": "x", "type": "update"})
            self.assertIn("manifeste de dépendances modifié (%s)" % rel, context)
            self.assertIn("MNT-DEPS-001", context)
            self.assertIn("DSO-SCA-001", context)
        self.assertIsNone(self.context({"file_path": os.path.join(self.root, "pom.xml")}, "Erreur : fichier introuvable"))
        self.assertIsNone(self.context({"file_path": os.path.join(self.root, "src", "App.java")}, {"filePath": "x"}))


class HookRobustnessTest(HookTestCase):
    def test_invalid_input_is_reported_never_silently_passed(self):
        cases = [
            ("pre-tool-use", b"pas du json"), ("pre-tool-use", b"[1, 2]"), ("post-tool-use", b'{"tool_input": "x"}'),
            ("pre-tool-use", b'{"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {}}'),
        ]
        for event, raw in cases:
            code, out, err = self.run_hook(event, None, raw=raw)
            self.assertEqual(1, code, raw)
            self.assertEqual("", out)
            self.assertIn("NOT_RUN", err)
        result = subprocess.run([sys.executable, "-I", HOOK, "inconnu"], input=b"{}", stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE)
        self.assertEqual(1, result.returncode)
        self.assertIn("usage", result.stderr.decode("utf-8"))

    def test_hook_writes_nothing(self):
        self.write(os.path.join(self.root, "engineering-framework", ".install-manifest"), "")
        before = snapshot(self.root)
        hooks_before = snapshot(HOOKS)
        self.decision("Write", {"file_path": os.path.join(self.root, "a.pem"), "content": PRIVATE_KEY})
        self.decision("Bash", {"command": "git reset --hard"})
        self.run_hook("post-tool-use", {"tool_name": "Write", "tool_input": {"file_path": os.path.join(self.root, "pom.xml")},
                                        "tool_response": {"filePath": "x"}})
        self.assertEqual(before, snapshot(self.root))
        self.assertEqual(hooks_before, snapshot(HOOKS))

    def test_relative_paths(self):
        module = load_module()
        cases = [
            ("/home/dev/projet/src/a.ts", "/home/dev/projet", "src/a.ts"),
            ("/home/dev/projet", "/home/dev/projet/", ""),
            ("/home/dev/autre/a.ts", "/home/dev/projet", None),
            ("/home/dev/projet-2/a.ts", "/home/dev/projet", None),
            ("C:\\Projet\\src\\a.ts", "c:\\projet", "src/a.ts"),
            ("C:\\Projet\\src\\..\\..\\Autre\\a.ts", "C:\\Projet", None),
            ("src/a.ts", "/home/dev/projet", "src/a.ts"),
            ("", "/home/dev/projet", None),
        ]
        for path, root, expected in cases:
            self.assertEqual(expected, module.relative_to(path, root), (path, root))


@unittest.skipUnless(BASH, "bash indisponible (sous Windows : ENGSTD_TEST_BASH) : lanceur run-hook.sh NOT_RUN")
class LauncherTest(HookTestCase):
    def test_launcher_runs_the_hook_like_the_settings_command(self):
        payload = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                              "tool_input": {"command": "git reset --hard"}}).encode("utf-8")
        # Même forme que la commande proposée dans settings.fragment.json : sh "<projet>/…/run-hook.sh" pre-tool-use.
        command = 'sh "${CLAUDE_PROJECT_DIR}/engineering-framework/integrations/claude-code/hooks/run-hook.sh" pre-tool-use'
        env = dict(os.environ, CLAUDE_PROJECT_DIR=os.path.dirname(FRAMEWORK_ROOT))
        result = subprocess.run([BASH, "-c", command], input=payload, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env=env, timeout=60)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("ask", json.loads(result.stdout.decode("utf-8"))["hookSpecificOutput"]["permissionDecision"])

    def test_launcher_without_python_reports_not_run(self):
        empty = os.path.join(self.tmp, "vide")
        os.makedirs(empty)
        result = subprocess.run([BASH, LAUNCHER, "pre-tool-use"], input=b"{}", stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, env=dict(os.environ, PATH=empty), timeout=60)
        self.assertEqual(1, result.returncode)
        self.assertEqual(b"", result.stdout)
        self.assertIn("NOT_RUN", result.stderr.decode("utf-8", "replace"))


if __name__ == "__main__":
    unittest.main()
