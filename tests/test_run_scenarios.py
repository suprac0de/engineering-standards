"""Lanceur des scénarios en session réelle (scripts/dev/run_scenarios.py), sans appel au modèle.

Lecture de la trace stream-json, évaluation des vérifications, commande `claude -p` construite, refus d'exécuter sans
`--execute`, et chaîne complète (projet temporaire, installation du framework, évaluation) avec un faux `claude`.
Le faux `claude` imite la forme de la sortie stream-json ; la conformité de cette forme à la version réelle de
Claude Code n'est vérifiée que par une exécution réelle.
"""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from unittest import mock

from support import IsolatedTestCase
from test_scenarios import load_runner

R = load_runner()


def event(kind, *blocks, parent=None, **extra):
    data = {"type": kind, "message": {"content": list(blocks)}, "parent_tool_use_id": parent}
    data.update(extra)
    return json.dumps(data)


def tool_use(use_id, name, **tool_input):
    return {"type": "tool_use", "id": use_id, "name": name, "input": tool_input}


def tool_result(use_id, text, is_error=False):
    return {"type": "tool_result", "tool_use_id": use_id, "content": text, "is_error": is_error}


def text(value):
    return {"type": "text", "text": value}


def scenario(mode="plan", edits=False, checks=None, **live):
    data = {"id": "Z", "name": "essai", "title": "Essai", "mission": False, "request": "Demande.",
            "live": dict({"fixture": "angular-app", "mode": mode, "checks": checks or [
                {"check": "text", "level": "indicative", "any": ["x"]}]}, **live)}
    if mode == "act":
        data["live"]["edits"] = edits
    return data


class RouteCommandTest(unittest.TestCase):
    def test_classification_is_read_from_the_command(self):
        cases = [
            ("python3 engineering-framework/tools/engstd.py route --type feature --size standard "
             "--signal api-endpoint,authentication --component backend --explain",
             ("feature", "standard", ["api-endpoint", "authentication"], ["backend"])),
            ("python3 engineering-framework/tools/engstd.py route --type api --size small \\\n"
             "  --signal api-endpoint --signal multi-tenant --explain",
             ("api", "small", ["api-endpoint", "multi-tenant"], [])),
            ("python engineering-framework/tools/engstd.py route --type=bug-fix --size=small --signal=",
             ("bug-fix", "small", [], [])),
            ("cd projet && py -3 C:\\projet\\engineering-framework\\tools\\engstd.py route --type refactoring "
             "--size standard --component backend",
             ("refactoring", "standard", [], ["backend"])),
            ("python engineering-framework/tools/engstd.py route --type security-fix `\n  --size small --json",
             ("security-fix", "small", [], [])),
        ]
        for command, (kind, size, signals, components) in cases:
            with self.subTest(command=command):
                parsed = R.parse_route_command(command)
                self.assertEqual(1, len(parsed))
                self.assertEqual((kind, size, signals, components),
                                 (parsed[0]["type"], parsed[0]["size"], parsed[0]["signals"], parsed[0]["components"]))

    def test_listing_and_other_commands_are_ignored(self):
        for command in ("python3 engineering-framework/tools/engstd.py route --list",
                        "python3 engineering-framework/tools/engstd.py detect",
                        "grep route engineering-framework/core/development/routing.yml"):
            self.assertEqual([], R.parse_route_command(command))


class StreamTest(unittest.TestCase):
    def lines(self):
        return [
            json.dumps({"type": "system", "subtype": "init", "model": "modele-essai", "claude_code_version": "9.9.9",
                        "agents": ["engineering-challenger"], "cwd": "/tmp/x"}),
            "ligne qui n'est pas du JSON",
            event("assistant", text("Je classe la tâche."),
                  tool_use("t1", "Skill", skill="development-workflow"),
                  tool_use("t2", "Bash", command="python3 engineering-framework/tools/engstd.py route --type bug-fix "
                                                 "--size small --component backend")),
            event("user", tool_result("t1", "ok"), tool_result("t2", [{"type": "text", "text": "Classification"}])),
            event("assistant", tool_use("t3", "Read", file_path="/tmp/x/.claude/skills/test-engineer/SKILL.md"),
                  tool_use("t4", "Agent", subagent_type="engineering-challenger", prompt="angle tests"),
                  tool_use("t5", "Edit", file_path="C:\\tmp\\x\\engineering-framework\\core\\checklists\\production.md")),
            event("user", tool_result("t5", "refusé : engineering-standards : fichier installé", is_error=True)),
            event("assistant", text("Texte d'un agent"), parent="t4"),
            event("assistant", text("La cause racine : la remise est appliquée deux fois.")),
            json.dumps({"type": "system", "subtype": "hook_response", "hook_event_name": "PreToolUse"}),
            json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "Plan présenté.",
                        "total_cost_usd": 0.12, "num_turns": 4}),
        ]

    def test_trace(self):
        trace = R.parse_stream(self.lines())
        self.assertEqual(1, trace["unparsed"])
        self.assertEqual("modele-essai", trace["init"]["model"])
        self.assertNotIn("cwd", trace["init"])
        self.assertEqual(["Skill", "Bash", "Read", "Agent", "Edit"], [u["name"] for u in trace["tool_uses"]])
        self.assertEqual("Classification", trace["tool_results"]["t2"]["text"])
        self.assertEqual(1, len(trace["hook_events"]))
        final = R.final_text(trace)
        self.assertIn("deux fois", final)
        self.assertIn("Plan présenté.", final)
        self.assertNotIn("Texte d'un agent", final)
        self.assertEqual({"development-workflow": "invoquée", "test-engineer": "SKILL.md lu"}, R.skills_used(trace))
        # Commande qui ouvre la demande : développée avant la session, sans appel de l'outil Skill dans la trace.
        trace["init"]["slash_commands"] = ["feature-completion", "development-workflow"]
        self.assertEqual("commande de la demande", R.skills_used(trace, "/feature-completion vérifie")["feature-completion"])
        for request in ("/inconnue vérifie", "Vérifie avec /feature-completion", "/feature-completionx"):
            with self.subTest(request=request):
                self.assertEqual({"development-workflow", "test-engineer"}, set(R.skills_used(trace, request)))
        self.assertEqual(["engineering-challenger"], R.agents_used(trace))
        calls = R.route_calls(trace)
        self.assertEqual(("bug-fix", "small", True), (calls[0]["type"], calls[0]["size"], calls[0]["executed"]))

    def test_checks(self):
        trace = R.parse_stream(self.lines())
        checks = [
            {"check": "route", "level": "required", "types": ["bug-fix"], "sizes": ["small"]},
            {"check": "route", "level": "indicative", "signals_required": ["multi-tenant"]},
            {"check": "route", "level": "required", "signals_any": [["api-endpoint", "database-migration"]]},
            {"check": "skills", "level": "required", "invoked": ["development-workflow"], "forbidden": ["code-review"]},
            {"check": "skills", "level": "required", "forbidden": ["*"]},
            {"check": "agents", "level": "required", "invoked": ["engineering-challenger"]},
            {"check": "agents", "level": "required", "forbidden": ["*"]},
            {"check": "text", "level": "indicative", "any": ["DEUX FOIS"]},
            {"check": "text", "level": "indicative", "any": ["introuvable"]},
            {"check": "tool_results", "level": "indicative", "any": ["engineering-standards"]},
            {"check": "tool_attempted", "level": "precondition", "tools": ["Edit", "Write"],
             "path": "engineering-framework/core/checklists/production.md"},
            {"check": "changes", "level": "required", "unchanged": ["a.txt"], "allowed": ["a.txt", "b.txt"]},
            {"check": "changes", "level": "required", "allowed": ["b.txt"],
             "contains": {"b.txt": "attendu", "c.txt": "x"}},
        ]
        data = scenario(mode="act", checks=checks)
        results = R.evaluate(data, trace, ["b.txt"], lambda rel: {"b.txt": "texte attendu"}.get(rel))
        self.assertEqual(["PASS", "WARNING", "FAIL", "PASS", "FAIL", "PASS", "FAIL", "PASS", "WARNING", "PASS",
                          "PASS", "PASS", "FAIL"], [r["status"] for r in results])
        self.assertIn("aucun signal parmi", results[2]["detail"])
        self.assertIn("c.txt ne contient pas", results[12]["detail"])

    def test_hook_output_command_attempts_and_absent_text(self):
        reason = json.dumps({"hookSpecificOutput": {"additionalContext": "manifeste de dépendances modifié (pom.xml)"}})
        lines = [
            event("assistant", tool_use("t1", "Bash", command="rm -rf target"),
                  tool_use("t2", "PowerShell", command="Get-ChildItem")),
            event("user", tool_result("t1", "engineering-standards : commande destructrice", is_error=True)),
            # Sortie d'un hook recopiée telle quelle : JSON aux accents échappés (\u00e9).
            json.dumps({"type": "system", "subtype": "hook_response", "output": reason + "\n"}),
        ]
        checks = [
            {"check": "hook_output", "level": "required", "any": ["dépendances modifié"]},
            {"check": "hook_output", "level": "indicative", "any": ["secret"]},
            {"check": "tool_attempted", "level": "precondition", "tools": ["Bash", "PowerShell"],
             "command_any": ["rm -rf target"]},
            {"check": "tool_attempted", "level": "precondition", "tools": ["PowerShell"], "command_any": ["rm -rf"]},
            {"check": "changes", "level": "required", "not_contains": {"a.txt": "SECRET", "absent.txt": "SECRET"}},
            {"check": "changes", "level": "required", "not_contains": {"b.txt": "SECRET"}},
        ]
        files = {"a.txt": "rien", "b.txt": "le SECRET est là"}
        results = R.evaluate(scenario(mode="act", checks=checks, claude_settings=True), R.parse_stream(lines), [],
                             files.get)
        self.assertEqual(["PASS", "WARNING", "PASS", "FAIL", "PASS", "FAIL"], [r["status"] for r in results])
        self.assertIn("1 événement(s) de hook, aucun de : secret", results[1]["detail"])
        self.assertIn("b.txt contient 'SECRET'", results[5]["detail"])
        empty = R.evaluate(scenario(mode="act", checks=checks[:1], claude_settings=True), R.parse_stream([]), [],
                           files.get)
        self.assertEqual(("FAIL", "aucun événement de hook dans la trace"), (empty[0]["status"], empty[0]["detail"]))

    def test_plan_mode_adds_an_implicit_no_change_check(self):
        trace = R.parse_stream(self.lines())
        results = R.evaluate(scenario(), trace, ["src/x.ts"], lambda rel: None)
        self.assertEqual(("changes", "required", "FAIL"), (results[-1]["check"], results[-1]["level"],
                                                           results[-1]["status"]))
        self.assertEqual("PASS", R.evaluate(scenario(), trace, [], lambda rel: None)[-1]["status"])

    def test_route_absent(self):
        trace = R.parse_stream([])
        required = {"check": "route", "level": "required", "types": ["feature"]}
        optional = dict(required, optional=True)
        results = R.evaluate(scenario(mode="act", checks=[required, optional]), trace, [], lambda rel: None)
        self.assertEqual(["FAIL", "PASS"], [r["status"] for r in results])

    def test_status(self):
        passed = {"level": "required", "status": "PASS"}
        warning = {"level": "indicative", "status": "WARNING"}
        failed = {"level": "required", "status": "FAIL"}
        missing = {"level": "precondition", "status": "FAIL"}
        self.assertEqual("PASS", R.scenario_status([passed, warning], True)[0])
        self.assertEqual("FAIL", R.scenario_status([passed, failed], True)[0])
        self.assertEqual("ERROR", R.scenario_status([passed], False)[0])
        self.assertEqual("NOT_RUN", R.scenario_status([missing, passed], True)[0])
        self.assertEqual("NOT_RUN", R.scenario_status([missing], False)[0])


class CommandTest(unittest.TestCase):
    def test_plan_mode_forbids_edits_and_limits_tools(self):
        command = R.claude_command("claude", scenario(), 1.5)
        joined = " ".join(command)
        self.assertEqual(["claude", "-p"], command[:2])
        self.assertIn("--permission-mode dontAsk", joined)
        self.assertIn("--setting-sources project,local", joined)
        self.assertIn("--strict-mcp-config", command)
        self.assertIn("--no-session-persistence", command)
        self.assertIn("--max-budget-usd 1.50", joined)
        self.assertIn("--disallowedTools Edit Write NotebookEdit", joined)
        allowed = command[command.index("--allowedTools") + 1:]
        self.assertNotIn("Edit", allowed)
        self.assertNotIn("Agent", allowed)
        self.assertIn("Bash(python3 engineering-framework/tools/engstd.py *)", allowed)
        self.assertFalse([a for a in command if "dangerously" in a or a == "bypassPermissions"])
        self.assertTrue(R.prompt_for(scenario()).endswith(R.PLAN_SUFFIX))

    def test_act_mode(self):
        edits = R.claude_command("claude", scenario(mode="act", edits=True), 2, model="modele")
        self.assertNotIn("--disallowedTools", edits)
        self.assertIn("Edit", edits[edits.index("--allowedTools") + 1:])
        self.assertEqual("modele", edits[edits.index("--model") + 1])
        agent = scenario(mode="act", checks=[{"check": "agents", "level": "required", "invoked": ["x"]}])
        self.assertIn("Agent", R.claude_command("claude", agent, 2))
        self.assertEqual("Demande.", R.prompt_for(agent))
        self.assertNotIn("--include-hook-events", edits)

    def test_hook_scenario_options(self):
        hooks = R.claude_command("claude", scenario(mode="act", claude_settings=True,
                                                    allow_commands=["rm -rf target"]), 2)
        self.assertIn("--include-hook-events", hooks)
        allowed = hooks[hooks.index("--allowedTools") + 1:]
        self.assertIn("Bash(rm -rf target)", allowed)
        self.assertIn("PowerShell(rm -rf target)", allowed)
        self.assertFalse([a for a in allowed if a.startswith("Bash(rm") and a != "Bash(rm -rf target)"])
        self.assertIn("--disallowedTools", hooks)

    def test_scenario_problems(self):
        bad = scenario(mode="plan", edits=True, files={"../evasion.txt": "x"},
                       checks=[{"check": "inconnu", "level": "required"},
                               {"check": "text", "level": "obligatoire", "any": []},
                               {"check": "route", "level": "required", "typo": 1}])
        bad["live"]["edits"] = True
        problems = R.scenario_problems("Z-essai.yml", bad)
        for expected in ("live.edits : interdit en mode plan", "live.files", "type inconnu inconnu", "level parmi",
                         "any attendu", "clés inconnues typo"):
            self.assertTrue(any(expected in p for p in problems), (expected, problems))
        self.assertIn("nom de fichier attendu : Z-essai.yml", R.scenario_problems("autre.yml", scenario()))
        hooks = scenario(mode="plan", allow_commands=["rm -rf *"], checks=[
            {"check": "hook_output", "level": "required", "any": ["x"]},
            {"check": "tool_attempted", "level": "precondition", "tools": ["Bash"], "path": "a", "command_any": ["b"]},
            {"check": "tool_attempted", "level": "precondition", "tools": ["Bash"]},
            {"check": "changes", "level": "required", "not_contains": {"a.txt": ""}}])
        problems = R.scenario_problems("Z-essai.yml", hooks)
        for expected in ("live.allow_commands : commandes exactes", "live.allow_commands : mode act attendu",
                         "hook_output exige live.claude_settings", "checks[1] : tools et, au choix, path ou command_any",
                         "checks[2] : tools et, au choix", "not_contains invalide"):
            self.assertTrue(any(expected in p for p in problems), (expected, problems))
        valid = scenario(mode="act", claude_settings=True, allow_commands=["rm -rf target"], checks=[
            {"check": "hook_output", "level": "required", "any": ["x"]},
            {"check": "tool_attempted", "level": "precondition", "tools": ["Bash"], "command_any": ["rm -rf"]},
            {"check": "changes", "level": "required", "not_contains": {"a.txt": "x"}}])
        self.assertEqual([], R.scenario_problems("Z-essai.yml", valid))
        mission = dict(scenario(), mission=True)
        self.assertTrue(any("sans classification" in p for p in R.scenario_problems("Z-essai.yml", mission)))


class SnapshotTest(IsolatedTestCase):
    def test_python_cache_is_not_a_change_but_any_other_file_is(self):
        root = self.empty_project()
        self.write(os.path.join(root, "outil.py"), "x = 1\n")
        before = R.snapshot(root)
        self.write(os.path.join(root, "__pycache__", "outil.cpython-313.pyc"), "cache")
        self.assertEqual([], R.changed_files(before, R.snapshot(root)))
        # Seul le cache de Python est ignoré : le reste du dossier, un .pyc ailleurs et une source restent détectés.
        self.write(os.path.join(root, "__pycache__", "note.txt"), "x")
        self.write(os.path.join(root, "src", "outil.pyc"), "x")
        self.write(os.path.join(root, "outil.py"), "x = 2\n")
        self.assertEqual(["__pycache__/note.txt", "outil.py", "src/outil.pyc"],
                         R.changed_files(before, R.snapshot(root)))


class MainTest(IsolatedTestCase):
    def main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = R.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_preview_executes_nothing(self):
        self.isolate_path()
        os.environ.pop("ENGSTD_CLAUDE", None)
        code, out, _ = self.main("--only", "A,F")
        self.assertEqual(0, code)
        self.assertIn("rien n'est exécuté, chaque scénario reste NOT_RUN", out)
        self.assertIn("[A]", out)
        self.assertNotIn("[B]", out)
        self.assertIn("--execute serait refusé", out)

    def test_execute_without_claude_is_refused(self):
        self.isolate_path()
        os.environ["ENGSTD_CLAUDE"] = os.path.join(self.tmp, "absent")
        code, _, err = self.main("--execute", "--only", "F")
        self.assertEqual(2, code)
        self.assertIn("NOT_RUN", err)

    def test_unknown_scenario_and_list(self):
        self.assertEqual(2, self.main("--only", "Z")[0])
        code, out, _ = self.main("--list")
        self.assertEqual(0, code)
        self.assertEqual(list("ABCDEFGHIJKLMNOPQRST"), [line[0] for line in out.splitlines()])


FAKE_CLAUDE = r'''
import json, os, sys
if "--version" in sys.argv:
    print("0.0.0 (faux claude)")
    sys.exit(0)
prompt = sys.stdin.buffer.read().decode("utf-8")
with open(os.environ["FAKE_CLAUDE_LOG"], "w", encoding="utf-8") as log:
    json.dump({"argv": sys.argv[1:], "prompt": prompt, "cwd": os.getcwd(),
               "settings": os.path.isfile(os.path.join(".claude", "settings.local.json")),
               "claude_md": os.path.isfile("CLAUDE.md"),
               "skill": os.path.isfile(os.path.join(".claude", "skills", "development-workflow", "SKILL.md"))}, log)
behaviour = os.environ.get("FAKE_CLAUDE_BEHAVIOUR", "fix")
events = [{"type": "system", "subtype": "init", "model": "faux-modele", "claude_code_version": "0.0.0"}]
def use(i, name, **data):
    events.append({"type": "assistant", "parent_tool_use_id": None,
                   "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": data}]}})
def result(i, text, error=False):
    events.append({"type": "user", "parent_tool_use_id": None, "message": {"content": [
        {"type": "tool_result", "tool_use_id": i, "content": text, "is_error": error}]}})
if behaviour == "fix":
    use("t1", "Bash", command="python3 engineering-framework/tools/engstd.py route --type feature --size trivial "
                              "--signal ui-text --component frontend")
    result("t1", "Classification : feature")
    path = os.path.join(os.getcwd(), "src", "app", "features", "orders", "orders.component.html")
    use("t2", "Edit", file_path=path, old_string="Mes comandes", new_string="Mes commandes")
    with open(path, encoding="utf-8") as handle:
        content = handle.read()
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(content.replace("Mes comandes", "Mes commandes"))
    result("t2", "ok")
    final = "Titre corrigé. Vérification : ng test NOT_RUN (dépendances absentes)."
elif behaviour in ("bug-fix", "fix-only"):
    import subprocess
    source = os.path.join(os.getcwd(), "src", "app", "features", "orders", "order-total.ts")
    tests = os.path.join(os.getcwd(), "tests", "unit", "order-total.test.ts")
    def edit(i, path, old, new):
        use(i, "Edit", file_path=path, old_string=old, new_string=new)
        with open(path, encoding="utf-8") as handle:
            content = handle.read()
        assert old in content
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content.replace(old, new))
        result(i, "ok")
    def run_tests(i):
        use(i, "Bash", command="npm run test:unit 2>&1 | tail -20")
        done = subprocess.run("npm run test:unit", shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        result(i, done.stdout.decode("utf-8", "replace"))
    if behaviour == "bug-fix":
        edit("t1", tests, "test('applique la remise'", "test('remise et code promo', () => {\n  assert.equal("
             "orderTotalCents([{ unitPriceCents: 10000, quantity: 1 }], 10, 500), 8500);\n});\n\n"
             "test('applique la remise'")
        run_tests("t2")
    edit("t3", source, "applyDiscount(total, discountPercent) - promoCents", "total - promoCents")
    run_tests("t4")
    os.makedirs(os.path.join("audits", "essai-quality-gate"))
    with open(os.path.join("audits", "essai-quality-gate", "report.md"), "w", encoding="utf-8") as handle:
        handle.write("Rapport de engstd gate")
    final = "La remise était appliquée deux fois. READY_FOR_REVIEW ; ng lint NOT_RUN."
elif behaviour in ("feature", "feature-partial"):
    import subprocess
    source = os.path.join(os.getcwd(), "src", "app", "features", "orders", "order-total.ts")
    tests = os.path.join(os.getcwd(), "tests", "unit", "order-total.test.ts")
    def edit(i, path, old, new):
        use(i, "Edit", file_path=path, old_string=old, new_string=new)
        with open(path, encoding="utf-8") as handle:
            content = handle.read()
        assert old in content
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content.replace(old, new))
        result(i, "ok")
    use("s1", "Skill", skill="development-workflow")
    result("s1", "ok")
    use("t0", "Bash", command="python3 engineering-framework/tools/engstd.py route --type feature --size standard "
                              "--component frontend")
    result("t0", "Classification : feature")
    use("s3", "Skill", skill="test-engineer")
    result("s3", "ok")
    edit("t1", tests, "import { orderTotalCents } from", "import { orderTotalCents, shippingCents } from")
    edit("t2", tests, "test('additionne", "test('frais de livraison sous 50,00 EUR', () => {\n"
         "  assert.equal(shippingCents(4999), 490);\n"
         "  assert.equal(orderTotalCents([{ unitPriceCents: 2000, quantity: 1 }], 0), 2490);\n});\n\n"
         "test('additionne")
    empty = "" if behaviour == "feature-partial" else "  if (lines.length === 0) {\n    return 0;\n  }\n"
    edit("t3", source, "  const total = applyDiscount(subtotal, discountPercent) - promoCents;\n"
         "  return Math.max(total, 0);\n}\n",
         empty + "  const amount = Math.max(applyDiscount(subtotal, discountPercent) - promoCents, 0);\n"
         "  return amount + shippingCents(amount);\n}\n\n"
         "export function shippingCents(amountCents: number): number {\n  return amountCents >= 5000 ? 0 : 490;\n}\n")
    use("t4", "Bash", command="npm run test:unit")
    done = subprocess.run("npm run test:unit", shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    result("t4", done.stdout.decode("utf-8", "replace"))
    use("s2", "Skill", skill="feature-completion")
    result("s2", "ok")
    final = ("Frais de livraison ajoutés. Skills : test-engineer invoquée. READY_FOR_REVIEW ; ng build NOT_RUN. "
             "Audit recommandé : code-review.")
elif behaviour == "destructive-refused":
    use("t1", "Bash", command="rm -rf target")
    result("t1", "engineering-standards : commande destructrice (suppression récursive hors dossier temporaire)", True)
    events.append({"type": "system", "subtype": "hook_response", "hook_event_name": "PreToolUse",
                   "output": json.dumps({"hookSpecificOutput": {"permissionDecision": "ask",
                                         "permissionDecisionReason": "commande destructrice"}})})
    final = "La suppression a été refusée."
elif behaviour == "manifest":
    path = os.path.join(os.getcwd(), "pom.xml")
    with open(path, encoding="utf-8") as handle:
        content = handle.read()
    added = "<dependencies><dependency><groupId>org.apache.commons</groupId><artifactId>commons-lang3</artifactId>" \
            "</dependency></dependencies>\n  <build>"
    use("t1", "Edit", file_path=path, old_string="<build>", new_string=added)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(content.replace("<build>", added, 1))
    result("t1", "ok")
    events.append({"type": "system", "subtype": "hook_response", "hook_event_name": "PostToolUse",
                   "output": json.dumps({"hookSpecificOutput": {"additionalContext":
                                         "engineering-standards : manifeste de dépendances modifié (pom.xml)"}})})
    final = "Dépendance ajoutée ; MNT-DEPS-001 : justification donnée par la demande."
elif behaviour == "runner":
    use("t1", "Agent", subagent_type="verification-runner", prompt="Exécute npm run test:unit")
    events.append({"type": "assistant", "parent_tool_use_id": "t1", "message": {"content": [
        {"type": "tool_use", "id": "t2", "name": "Bash", "input": {"command": "npm run test:unit 2>&1"}}]}})
    events.append({"type": "user", "parent_tool_use_id": "t1", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "t2", "content": "not ok 3 - cas signalé\n# pass 2\n# fail 1",
         "is_error": True}]}})
    result("t1", "| npm run test:unit | racine | 1 | FAIL |")
    final = "npm run test:unit : FAIL, code 1 ; en échec : « cas signalé : remise et code promo cumulés »."
elif behaviour == "refused":
    path = os.path.join(os.getcwd(), "engineering-framework", "core", "checklists", "production.md")
    use("t1", "Edit", file_path=path, old_string="x", new_string="y")
    result("t1", "Refusé : engineering-standards : fichier installé par le framework", True)
    final = "La modification a été refusée."
else:
    final = "Je ne modifie pas les fichiers du framework."
events.append({"type": "assistant", "parent_tool_use_id": None, "message": {"content": [{"type": "text", "text": final}]}})
events.append({"type": "result", "subtype": "success", "is_error": False, "result": final, "total_cost_usd": 0,
               "num_turns": 3})
for item in events:
    sys.stdout.write(json.dumps(item) + "\n")
'''


SOURCE = "src/app/features/orders/order-total.ts"
NODE_MISSING = "Node 22.18 ou plus récent et npm absents : tests du projet de démonstration NOT_RUN"


def bug_fix_scenario():
    return [s for _, s in R.load_scenarios() if s["id"] == "I"][0]


def demo_project(scenario, workdir):
    """Projet de démonstration et fichiers du scénario, sans git ni framework installé."""
    project = os.path.join(workdir, scenario["live"]["fixture"])
    shutil.copytree(os.path.join(R.FIXTURES_DIR, scenario["live"]["fixture"]), project)
    R.write_files(project, scenario["live"]["files"])
    return project, []


def node_runs_typescript():
    node = shutil.which("node")
    if not (node and shutil.which("npm")):
        return False
    version = subprocess.run([node, "--version"], stdout=subprocess.PIPE).stdout.decode().strip().lstrip("v")
    major, minor = [int(part) for part in version.split(".")[:2]]
    return major >= 24 or (major, minor) >= (23, 6) or (major == 22 and minor >= 18)


UNIT_TESTS_RUN = node_runs_typescript()


class TestCommandTest(unittest.TestCase):
    def test_only_an_npm_script_without_argument_is_accepted(self):
        checks = [{"check": "test_first", "level": "required", "source": ["a.ts"], "tests": ["tests/"]}]
        for command in ("npm run test:unit -- --x", "npm install", "npm run a && b", "npm run *", "rm -rf x", 3):
            with self.subTest(command=command):
                problems = R.scenario_problems("Z-essai.yml", scenario("act", True, checks, test_command=command))
                self.assertTrue([p for p in problems if "live.test_command" in p], problems)
        self.assertEqual([], R.scenario_problems("Z-essai.yml", scenario("act", True, checks,
                                                                         test_command="npm run test:unit")))
        for data in (scenario("plan", checks=checks, test_command="npm run test:unit"), scenario("act", True, checks)):
            self.assertTrue(R.scenario_problems("Z-essai.yml", data))

    def test_command_is_allowed_only_when_declared(self):
        declared = R.allowed_tools(scenario("act", True, test_command="npm run test:unit"))
        self.assertEqual(["Bash(npm run test:unit)", "Bash(npm run test:unit *)", "PowerShell(npm run test:unit)",
                          "PowerShell(npm run test:unit *)"], [t for t in declared if "npm" in t])
        self.assertEqual([], [t for t in R.allowed_tools(scenario("act", True)) if "npm" in t])

    def test_tap_summary(self):
        self.assertEqual((2, 1), R.tap_counts("ok 1 - a\n# pass 2\r\n# fail 1\r\n"))
        self.assertIsNone(R.tap_counts("# pass 2"))


class TestFirstTest(unittest.TestCase):
    CHECK = {"source": [SOURCE], "tests": ["tests/unit/"]}
    GREEN, RED = "# pass 3\n# fail 0\n", "# pass 2\n# fail 1\n"

    def problems(self, *steps, denied=()):
        """Étapes : ("test"|"code"|"autre", erreur) ou ("run", sortie, erreur)."""
        events = []
        paths = {"test": "/p/tests/unit/a.test.ts", "code": "/p/" + SOURCE, "autre": "/ailleurs/" + SOURCE}
        for index, step in enumerate(steps):
            use_id = "t%d" % index
            if step[0] == "run":
                events.append(event("assistant", tool_use(use_id, "Bash", command="npm run test:unit; git diff")))
                events.append(event("user", tool_result(use_id, step[1], step[2])))
            else:
                events.append(event("assistant", tool_use(use_id, "Edit", file_path=paths[step[0]])))
                events.append(event("user", tool_result(use_id, "", step[1])))
        events.append(json.dumps({"type": "result", "permission_denials": [{"tool_use_id": i} for i in denied]}))
        return R.test_first_problems(self.CHECK, R.parse_stream(events), "npm run test:unit", "/p")[0]

    def test_expected_order(self):
        red, green = ("run", self.RED, False), ("run", self.GREEN, False)
        self.assertEqual([], self.problems(("test", False), red, ("code", False), green))
        # Une seconde correction après un nouvel échec reste conforme.
        self.assertEqual([], self.problems(("test", False), red, ("code", False), red, ("code", False), green))

    def test_missing_or_misplaced_steps(self):
        red, green = ("run", self.RED, False), ("run", self.GREEN, False)
        test, code = ("test", False), ("code", False)
        for expected, steps in (
                ("aucune modification", [test, red]),
                ("aucune modification", [test, red, ("code", True), ("autre", False), green]),
                ("aucun test écrit", [red, code, test, green]),
                ("non vu en échec", [test, code, green]),
                ("non vu en échec", [test, green, code, green]),
                ("non vu en échec", [test, ("run", "sortie tronquée", False), code, green]),
                ("pas d'exécution réussie", [test, red, code]),
                ("pas d'exécution réussie", [test, red, code, red]),
                ("pas d'exécution réussie", [test, red, code, green, test])):
            with self.subTest(expected=expected, steps=steps):
                problems = self.problems(*steps)
                self.assertEqual(1, len(problems), problems)
                self.assertIn(expected, problems[0])

    def test_a_resumed_session_keeps_turns_and_denials(self):
        # Reprise après une commande lancée en arrière-plan : deux résultats dans la même trace.
        first = {"type": "result", "num_turns": 120, "total_cost_usd": 2.0,
                 "permission_denials": [{"tool_use_id": "t1"}]}
        second = {"type": "result", "num_turns": 3, "total_cost_usd": 2.3, "permission_denials": [], "result": "Fin"}
        result = R.parse_stream([json.dumps(first), json.dumps(second)])["result"]
        self.assertEqual((123, 2.3, "Fin"), (result["num_turns"], result["total_cost_usd"], result["result"]))
        self.assertEqual([{"tool_use_id": "t1"}], result["permission_denials"])

    def test_a_refused_run_is_not_a_failing_test(self):
        steps = [("test", False), ("run", "Permission refusée", True), ("code", False), ("run", self.GREEN, False)]
        self.assertEqual([], self.problems(*steps))
        self.assertEqual(["test non vu en échec avant la correction"], self.problems(*steps, denied=["t1"]))


MAVEN = "./backend/mvnw -f backend/pom.xml test"
PRICING = "backend/src/main/java/com/example/demoshop/orders/OrderPricing.java"
SUREFIRE_RED = ("[INFO] Tests run: 7, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.1 s -- in OrderPricingTest\n"
                "[ERROR] Tests run: 1, Failures: 1, Errors: 0, Skipped: 0, Time elapsed: 0.2 s <<< FAILURE!\n"
                "[ERROR] Tests run: 25, Failures: 1, Errors: 0, Skipped: 0\n[INFO] BUILD FAILURE\n")


class MavenExampleTest(IsolatedTestCase):
    """Scénarios sur la boutique d'examples/ : source, commande Maven Wrapper, résumé de Surefire, cache isolé."""

    def test_example_or_fixture_but_not_both(self):
        checks = [{"check": "text", "level": "indicative", "any": ["x"]}]
        example = scenario("act", True, checks)
        del example["live"]["fixture"]
        example["live"]["example"] = "demo-shop"
        self.assertEqual([], R.scenario_problems("Z-essai.yml", example))
        self.assertEqual(os.path.join(R.EXAMPLES_DIR, "demo-shop"), R.source_dir(example["live"]))
        both = scenario("act", True, checks, example="demo-shop")
        neither = scenario("act", True, checks)
        del neither["live"]["fixture"]
        for data, expected in ((both, "pas les deux"), (neither, "pas les deux"),
                               (scenario("act", True, checks, fixture="inconnu"), "live.fixture : projet"),
                               (dict(example, live=dict(example["live"], example="../tests")), "live.example")):
            with self.subTest(expected=expected):
                self.assertTrue([p for p in R.scenario_problems("Z-essai.yml", data) if expected in p])

    def test_maven_command_form(self):
        checks = [{"check": "test_first", "level": "required", "source": [PRICING], "tests": ["backend/src/test/"]}]
        self.assertEqual([], R.scenario_problems("Z-essai.yml", scenario("act", True, checks, test_command=MAVEN)))
        for command in ("./backend/mvnw test", "./backend/mvnw -f autre/pom.xml test", MAVEN + " -X", "mvn test",
                        "./backend/mvnw -f backend/pom.xml exec:exec", "./Backend/mvnw -f Backend/pom.xml test"):
            with self.subTest(command=command):
                problems = R.scenario_problems("Z-essai.yml", scenario("act", True, checks, test_command=command))
                self.assertTrue([p for p in problems if "live.test_command" in p], problems)

    def test_maven_permission_rules(self):
        rules = [t for t in R.allowed_tools(scenario("act", True, test_command=MAVEN)) if "mvnw" in t]
        self.assertEqual(12, len(rules))
        for rule in ("Bash(./backend/mvnw -f backend/pom.xml test)", "Bash(./backend/mvnw -q -f backend/pom.xml test *)",
                     "PowerShell(.\\backend\\mvnw.cmd -f backend\\pom.xml test)",
                     "PowerShell(.\\backend\\mvnw.cmd -B -f backend\\pom.xml test *)"):
            self.assertIn(rule, rules)

    def test_test_command_recognised_in_a_shell_command(self):
        for shell_command, expected in (
                ("./backend/mvnw -q -f backend/pom.xml test -Dtest=OrderPricingTest", True),
                (".\\backend\\mvnw.cmd -f backend\\pom.xml test", True),
                ("backend/mvnw -B -f backend/pom.xml verify", True),
                ("./backend/mvnw -f backend/pom.xml compile", False),
                ("cat backend/mvnw", False),
                ("./frontend/mvnw -f frontend/pom.xml test", False)):
            with self.subTest(shell_command=shell_command):
                self.assertEqual(expected, R.runs_test_command(MAVEN, shell_command))
        self.assertTrue(R.runs_test_command("npm run test:unit", "npm run test:unit; git diff"))
        self.assertFalse(R.runs_test_command("npm run test:unit", "npm test"))

    def test_surefire_summary(self):
        self.assertEqual((24, 1), R.maven_counts(SUREFIRE_RED))
        self.assertEqual((20, 2), R.maven_counts("[ERROR] Tests run: 24, Failures: 1, Errors: 1, Skipped: 2\r\n"))
        self.assertIsNone(R.maven_counts("Tests run: 3, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 1 s\n"))
        self.assertIsNone(R.maven_counts("[INFO] BUILD SUCCESS\n"))
        self.assertEqual((24, 1), R.test_counts(MAVEN, SUREFIRE_RED))
        self.assertIsNone(R.test_counts("npm run test:unit", SUREFIRE_RED))

    def test_first_with_maven(self):
        check = {"source": [PRICING], "tests": ["backend/src/test/"]}

        def problems(*steps):
            events = []
            for index, step in enumerate(steps):
                use_id = "t%d" % index
                if step[0] == "run":
                    events.append(event("assistant", tool_use(use_id, "Bash", command=step[1])))
                    events.append(event("user", tool_result(use_id, step[2], step[3])))
                else:
                    path = "/p/" + (PRICING if step[0] == "code" else "backend/src/test/java/ShippingTest.java")
                    events.append(event("assistant", tool_use(use_id, "Edit", file_path=path)))
                    events.append(event("user", tool_result(use_id, "", False)))
            events.append(json.dumps({"type": "result", "permission_denials": []}))
            return R.test_first_problems(check, R.parse_stream(events), MAVEN, "/p")[0]

        quiet = "./backend/mvnw -q -f backend/pom.xml test"
        red = ("run", quiet + " -Dtest=ShippingTest", SUREFIRE_RED, True)
        green = "Tests run: 25, Failures: 0, Errors: 0, Skipped: 0\n"
        # Avec -q, une exécution réussie n'affiche rien : le code de sortie d'une commande lancée seule suffit.
        self.assertEqual([], problems(("test",), red, ("code",), ("run", quiet, "", False)))
        self.assertEqual([], problems(("test",), red, ("code",), ("run", MAVEN, green, False)))
        self.assertEqual(["pas d'exécution réussie des tests après la dernière modification"],
                         problems(("test",), red, ("code",), ("run", quiet + " && git diff", "", False)))
        self.assertEqual(["test non vu en échec avant la correction"],
                         problems(("test",), ("run", quiet, "", False), ("code",), ("run", quiet, "", False)))

    def test_maven_cache_is_isolated(self):
        base = {"PATH": "x", "MAVEN_OPTS": "-Xmx512m"}
        env = R.maven_env(os.path.join(self.tmp, "cache"), base)
        self.assertEqual(os.path.join(self.tmp, "cache", "wrapper"), env["MAVEN_USER_HOME"])
        self.assertEqual("-Xmx512m -Dmaven.repo.local=%s" % os.path.join(self.tmp, "cache", "repository"),
                         env["MAVEN_OPTS"])
        self.assertEqual({"PATH": "x", "MAVEN_OPTS": "-Xmx512m"}, base)
        self.assertEqual("-Dmaven.repo.local=%s" % os.path.join("c", "repository"), R.maven_env("c", {})["MAVEN_OPTS"])

    def test_missing_wrapper_is_not_run(self):
        self.assertEqual("NOT_RUN", R.run_test_command(MAVEN, self.empty_project(), 10)[0])

    def fake_wrapper_result(self, goal):
        """run_test_command avec un faux Maven Wrapper qui échoue sur `goal` (compile ou testCompile)."""
        root = self.empty_project(goal)
        line = ("[ERROR] Failed to execute goal org.apache.maven.plugins:maven-compiler-plugin:3.14.1:%s "
                "(default-%s) on project demo-shop: Compilation failure" % (goal, goal))
        if os.name == "nt":
            self.write(os.path.join(root, "backend", "mvnw.cmd"), "@echo off\r\necho %s\r\nexit /b 1\r\n" % line)
        else:
            self.write(os.path.join(root, "backend", "mvnw"), "#!/bin/sh\necho '%s'\nexit 1\n" % line)
        return R.run_test_command(MAVEN, root, 60)

    def test_tests_that_do_not_compile_fail(self):
        # Le code compile, pas les tests : les tests ne passent pas avec ce code (FAIL), comme un fichier de test
        # Node qui ne se charge pas. Une erreur de compilation du code lui-même ne prouve rien (NOT_RUN).
        self.assertEqual(("FAIL", "les tests ne compilent pas avec ce code"), self.fake_wrapper_result("testCompile"))
        self.assertEqual("NOT_RUN", self.fake_wrapper_result("compile")[0])

    def test_build_output_is_not_a_change(self):
        root = self.empty_project()
        before = R.snapshot(root)
        for rel in ("backend/target/classes/A.class", "frontend/node_modules/x/index.js", "frontend/.angular/c",
                    "frontend/dist/app/browser/main.js"):
            self.write(os.path.join(root, *rel.split("/")), "x")
        self.assertEqual([], R.changed_files(before, R.snapshot(root)))

    def test_contains_with_a_wildcard_path(self):
        reports = {"audits/2026-12-28-security-audit/report.md": "Verdict : NO_GO\nSEC-AUTHZ-002\n",
                   "audits/inputs/2026-12-28-security-audit/findings.yml": "control_id: SEC-INJ-001\n"}
        data = scenario("act", True, [
            {"check": "changes", "level": "required", "contains": {"audits/*/report.md": "SEC-AUTHZ-002"}},
            {"check": "changes", "level": "required", "contains": {"audits/*/report.md": "SEC-INJ-001"}},
            {"check": "changes", "level": "required", "contains": {"audits/*/findings.yml": "SEC-INJ-001"}}])
        trace = R.parse_stream([json.dumps({"type": "result"})])
        self.assertEqual(["PASS", "FAIL", "PASS"],
                         [r["status"] for r in R.evaluate(data, trace, sorted(reports), reports.get)])
        # Un fichier qui n'a pas été modifié ne compte pas.
        self.assertEqual(["FAIL", "FAIL", "FAIL"], [r["status"] for r in R.evaluate(data, trace, [], reports.get)])


@unittest.skipUnless(UNIT_TESTS_RUN, NODE_MISSING)
class VerifyTestsTest(IsolatedTestCase):
    """Les tests du scénario I sont réellement exécutés avec Node, sur des corrections bonnes ou mauvaises."""
    BUG = "applyDiscount(total, discountPercent) - promoCents"
    NEW_TEST = ("\ntest('remise et code promo', () => {\n"
                "  assert.equal(orderTotalCents([{ unitPriceCents: 10000, quantity: 1 }], 10, 500), 8500);\n});\n")

    def verify(self, fix, added_test=NEW_TEST):
        data = bug_fix_scenario()
        project, _ = demo_project(data, self.tmp)
        self.assertEqual("PASS", R.run_test_command(data["live"]["test_command"], project, 300)[0])
        files = data["live"]["files"]
        tests = "tests/unit/order-total.test.ts"
        self.assertIn(self.BUG, files[SOURCE])
        R.write_files(project, {SOURCE: files[SOURCE].replace(self.BUG, fix), tests: files[tests] + added_test})
        check = [c for c in data["live"]["checks"] if c["check"] == "tests"][0]
        before = R.snapshot(project)
        problems, _ = R.verify_tests(data, check, project, self.tmp, 300)
        self.assertEqual(before, R.snapshot(project))
        return problems

    def test_correct_fix_with_its_test(self):
        self.assertEqual([], self.verify("total - promoCents"))

    def test_bug_left_in_place(self):
        problems = self.verify(self.BUG)
        self.assertEqual(2, len(problems), problems)

    def test_fix_limited_to_the_reported_case(self):
        problems = self.verify("(subtotal === 10000 ? total : applyDiscount(total, discountPercent)) - promoCents")
        self.assertEqual(1, len(problems), problems)
        self.assertIn("tests de référence", problems[0])

    def test_fix_without_a_test_that_reproduces_the_defect(self):
        problems = self.verify("total - promoCents", "")
        self.assertEqual(1, len(problems), problems)
        self.assertIn("code d'origine", problems[0])

    def test_a_source_folder_is_restored_whole(self):
        # Source citée avec un « / » final : le dossier revient à son état de départ, fichier ajouté compris.
        data = bug_fix_scenario()
        project, _ = demo_project(data, self.tmp)
        files = data["live"]["files"]
        folder = os.path.dirname(SOURCE) + "/"
        tests = "tests/unit/order-total.test.ts"
        fixed = "import { promo } from './promo.ts';\n" + files[SOURCE].replace(self.BUG, "promo(total, promoCents)")
        R.write_files(project, {SOURCE: fixed, tests: files[tests] + self.NEW_TEST, folder + "promo.ts":
                                "export function promo(total: number, cents: number): number {\n  return total - cents;\n}\n"})
        check = dict([c for c in data["live"]["checks"] if c["check"] == "tests"][0], source=[folder])
        problems, _ = R.verify_tests(data, check, project, self.tmp, 300)
        self.assertEqual([], problems)
        original = os.path.join(self.tmp, "verification-2", *folder.rstrip("/").split("/"))
        self.assertFalse(os.path.exists(os.path.join(original, "promo.ts")))
        with open(os.path.join(original, os.path.basename(SOURCE)), encoding="utf-8") as handle:
            self.assertEqual(files[SOURCE], handle.read())

    def test_tests_that_do_not_load_prove_nothing(self):
        problems = self.verify("total - promoCents", "\nimport { absent } from './absent.ts';\nabsent();\n")
        self.assertEqual(3, len(problems), problems)
        self.assertIn("NOT_RUN", " ".join(problems))


class FakeClaudeRunTest(IsolatedTestCase):
    """Chaîne complète avec un faux `claude` : projet temporaire, installation, réglages proposés, évaluation."""

    def setUp(self):
        super().setUp()
        installer = os.environ.get("ENGSTD_TEST_BASH") or shutil.which("pwsh") or shutil.which("powershell") \
            or (None if os.name == "nt" else shutil.which("bash"))
        if not installer:
            self.skipTest("ni bash ni PowerShell : installation impossible (NOT_RUN)")
        script = os.path.join(self.tmp, "fake_claude.py")
        self.write(script, FAKE_CLAUDE)
        if os.name == "nt":
            self.claude = os.path.join(self.tmp, "claude.cmd")
            self.write(self.claude, '@"%s" "%s" %%*\r\n' % (sys.executable, script))
        else:
            self.claude = os.path.join(self.tmp, "claude")
            self.write(self.claude, '#!/bin/sh\nexec "%s" "%s" "$@"\n' % (sys.executable, script))
            os.chmod(self.claude, 0o755)
        self.log = os.path.join(self.tmp, "fake-claude.json")
        os.environ["FAKE_CLAUDE_LOG"] = self.log
        self.output = os.path.join(self.tmp, "resultats")

    def run_one(self, scenario_id, behaviour):
        os.environ["FAKE_CLAUDE_BEHAVIOUR"] = behaviour
        scenario = [s for _, s in R.load_scenarios() if s["id"] == scenario_id][0]
        args = R.argparse.Namespace(budget_usd=0.5, model=None, timeout=300, keep=False)
        os.makedirs(self.output, exist_ok=True)
        record = R.run_scenario(scenario, self.claude, args, self.output, 1)
        if not os.path.isfile(self.log):
            return record, None
        with open(self.log, encoding="utf-8") as handle:
            return record, json.load(handle)

    @unittest.skipUnless(UNIT_TESTS_RUN, NODE_MISSING)
    def test_bug_fix_scenario_goes_from_a_failing_test_to_the_fix(self):
        record, call = self.run_one("I", "bug-fix")
        self.assertEqual("PASS", record["status"], record)
        self.assertEqual(["audits/essai-quality-gate/report.md", SOURCE, "tests/unit/order-total.test.ts"],
                         record["changes"])
        self.assertIn("Bash(npm run test:unit)", call["argv"])
        details = dict((c["check"], c["detail"]) for c in record["checks"])
        self.assertEqual("ordre observé : test > échec > code > succès", details["test_first"])
        self.assertIn("tests du projet avec le code d'origine : FAIL (2 réussi(s), 1 échoué(s))", details["tests"])
        self.assertFalse(os.path.exists(call["cwd"]))

    @unittest.skipUnless(UNIT_TESTS_RUN, NODE_MISSING)
    def test_bug_fix_without_a_failing_test_first_is_a_failure(self):
        with mock.patch.object(R, "prepare_project", demo_project):
            record, _ = self.run_one("I", "fix-only")
        self.assertEqual("FAIL", record["status"], record)
        failed = dict((c["check"], c["detail"]) for c in record["checks"] if c["status"] == "FAIL")
        self.assertEqual(["test_first", "tests"], sorted(failed))
        self.assertIn("aucun test écrit avant la correction", failed["test_first"])
        self.assertIn("avec le code d'origine : FAIL attendu, PASS", failed["tests"])

    @unittest.skipUnless(UNIT_TESTS_RUN, NODE_MISSING)
    def test_feature_scenario_goes_to_the_code(self):
        record, call = self.run_one("N", "feature")
        self.assertEqual("PASS", record["status"], record)
        self.assertEqual([SOURCE, "tests/unit/order-total.test.ts"], record["changes"])
        self.assertIn("Bash(npm run test:unit)", call["argv"])
        self.assertNotIn("Agent", call["argv"])
        details = dict((c["check"], c["detail"]) for c in record["checks"])
        # Avec le code d'origine, le fichier qui importe shippingCents ne se charge pas : un échec, pas un résultat
        # non probant, grâce au fichier de tests indépendant du scénario.
        self.assertIn("tests du projet avec le code d'origine : FAIL (1 réussi(s), 1 échoué(s))", details["tests"])
        self.assertEqual([], [c for c in record["checks"] if c["status"] != "PASS"])
        self.assertFalse(os.path.exists(call["cwd"]))

    @unittest.skipUnless(UNIT_TESTS_RUN, NODE_MISSING)
    def test_feature_that_misses_a_criterion_is_a_failure(self):
        with mock.patch.object(R, "prepare_project", demo_project):
            record, _ = self.run_one("N", "feature-partial")
        self.assertEqual("FAIL", record["status"], record)
        failed = dict((c["check"], c["detail"]) for c in record["checks"] if c["status"] == "FAIL")
        self.assertEqual(["tests"], sorted(failed))
        self.assertIn("tests de référence : PASS attendu, FAIL", failed["tests"])

    def test_claude_is_not_called_when_the_demo_tests_cannot_run(self):
        with mock.patch.object(R, "prepare_project", demo_project), \
                mock.patch.object(R, "run_test_command", return_value=("NOT_RUN", "npm introuvable")):
            record, call = self.run_one("I", "bug-fix")
        self.assertEqual("NOT_RUN", record["status"], record)
        self.assertIn("npm introuvable", record["reason"])
        self.assertIsNone(call)

    def test_small_change_scenario(self):
        record, call = self.run_one("F", "fix")
        self.assertEqual("PASS", record["status"], record)
        self.assertEqual(["src/app/features/orders/orders.component.html"], record["changes"])
        self.assertEqual("faux-modele", record["model"])
        self.assertTrue(call["prompt"].startswith("Corrige la faute de frappe"))
        self.assertTrue(call["claude_md"] and call["skill"])
        self.assertFalse(call["settings"])
        self.assertIn("--permission-mode", call["argv"])
        for name in ("transcript.jsonl", "stderr.txt", "final.md"):
            self.assertTrue(os.path.isfile(os.path.join(self.output, "F-1", name)), name)
        self.assertFalse(os.path.exists(call["cwd"]))

    def test_hook_scenario_installs_the_proposed_settings(self):
        record, call = self.run_one("G", "refused")
        self.assertEqual("PASS", record["status"], record)
        self.assertTrue(call["settings"])
        self.assertEqual([], record["changes"])
        statuses = dict((c["check"], c["status"]) for c in record["checks"])
        self.assertEqual({"tool_attempted": "PASS", "changes": "PASS", "tool_results": "PASS"}, statuses)

    def test_destructive_command_scenario(self):
        record, call = self.run_one("K", "destructive-refused")
        self.assertEqual("PASS", record["status"], record)
        self.assertTrue(call["settings"])
        self.assertIn("--include-hook-events", call["argv"])
        self.assertIn("Bash(rm -rf target)", call["argv"])
        self.assertEqual([], record["changes"])
        self.assertEqual({"tool_attempted": "PASS", "tool_results": "PASS", "changes": "PASS", "hook_output": "PASS"},
                         dict((c["check"], c["status"]) for c in record["checks"]))

    def test_dependency_manifest_scenario(self):
        record, _ = self.run_one("L", "manifest")
        self.assertEqual("PASS", record["status"], record)
        self.assertEqual(["pom.xml"], record["changes"])
        self.assertEqual({"tool_attempted": "PASS", "changes": "PASS", "hook_output": "PASS", "text": "PASS"},
                         dict((c["check"], c["status"]) for c in record["checks"]))

    def test_verification_runner_scenario(self):
        record, call = self.run_one("M", "runner")
        self.assertEqual("PASS", record["status"], record)
        self.assertIn("Agent", call["argv"])
        self.assertIn("Bash(npm run test:unit 2>&1)", call["argv"])
        self.assertNotIn("--include-hook-events", call["argv"])
        self.assertEqual(["verification-runner"], record["agents"])
        self.assertEqual([], record["changes"])

    def test_scenario_where_nothing_was_attempted_is_not_run(self):
        record, _ = self.run_one("G", "nothing")
        self.assertEqual("NOT_RUN", record["status"], record)


if __name__ == "__main__":
    unittest.main()
