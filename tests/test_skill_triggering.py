"""Mesure du déclenchement automatique des skills (scripts/dev/measure_skill_triggering.py), sans appel au modèle.

Corpus (demandes neutres, toutes les skills distribuées visées), lecture de la trace au fil de l'eau, classement des
choix, synthèse, refus d'exécuter sans `--execute`, et session arrêtée dès la décision avec un faux `claude`. La
conformité de la forme stream-json à la version réelle de Claude Code n'est vérifiée que par une exécution réelle.
"""

import contextlib
import importlib.util
import io
import json
import os
import sys
import time
import unittest
from unittest import mock

from support import IsolatedTestCase

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SCRIPT = os.path.join(REPO_ROOT, "scripts", "dev", "measure_skill_triggering.py")


def load_measure():
    spec = importlib.util.spec_from_file_location("measure_skill_triggering", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


M = load_measure()
SKILLS = M.distributed_skills()


def assistant(*blocks, parent=None, message_id="m1", usage=None):
    message = {"id": message_id, "content": list(blocks)}
    if usage:
        message["usage"] = usage
    return json.dumps({"type": "assistant", "message": message, "parent_tool_use_id": parent})


def use(name, **data):
    return {"type": "tool_use", "id": "t-" + name, "name": name, "input": data}


INIT = json.dumps({"type": "system", "subtype": "init", "model": "faux-modele", "claude_code_version": "0.0.0",
                   "skills": SKILLS})


def case(expected, acceptable=(), request="Une demande neutre.", case_id="CAS"):
    return {"id": case_id, "request": request, "expected": list(expected), "acceptable": list(acceptable)}


class CorpusTest(unittest.TestCase):
    def test_the_corpus_is_valid_and_targets_every_distributed_skill(self):
        data = M.load_cases()
        self.assertEqual([], M.corpus_problems(data, SKILLS))
        targeted = set(s for c in data["cases"] for s in c["expected"])
        self.assertEqual(set(SKILLS) | {M.NONE}, targeted)
        self.assertEqual(22, len(SKILLS))

    def test_a_request_that_names_or_calls_a_skill_is_refused(self):
        data = {"example": "demo-shop", "cases": [
            case(["code-review"], request="/code-review du module orders", case_id="A"),
            case(["code-review"], request="Lance code-review sur le module orders.", case_id="B"),
            case(["inconnue"], case_id="C"),
            case(["code-review"], ["code-review"], case_id="D"),
            case([M.NONE], case_id="D"),
        ]}
        problems = "\n".join(M.corpus_problems(data, SKILLS))
        self.assertIn("A : la demande ne doit pas commencer par une commande", problems)
        self.assertIn("B : la demande nomme une skill (code-review)", problems)
        self.assertIn("C : expected doit lister des skills distribuées", problems)
        self.assertIn("D : une skill est à la fois expected et acceptable", problems)
        self.assertIn("id en double D", problems)
        self.assertIn("skills visées par aucune demande : development-workflow", problems)

    def test_a_skill_name_inside_another_word_is_not_a_mention(self):
        data = {"example": "demo-shop", "cases": [case([s], case_id="S%d" % i) for i, s in enumerate(SKILLS)]
                + [case([M.NONE], request="Relis le full-audit-report.md et le code-reviewer.", case_id="N")]}
        self.assertEqual([], M.corpus_problems(data, SKILLS))

    def test_a_corpus_without_a_case_expecting_no_skill_is_refused(self):
        data = {"example": "demo-shop", "cases": [case([s], case_id="S%d" % i) for i, s in enumerate(SKILLS)]}
        self.assertEqual(["aucune demande où aucune skill n'est attendue"], M.corpus_problems(data, SKILLS))


class WatcherTest(unittest.TestCase):
    def feed(self, *lines, max_tools=8):
        watcher = M.Watcher(max_tools)
        decided_at = None
        for index, line in enumerate(lines):
            if watcher.feed(line) and decided_at is None:
                decided_at = index
        return watcher, decided_at

    def test_the_first_skill_invoked_decides(self):
        watcher, at = self.feed(INIT, assistant(use("Read", file_path="README.md")),
                                assistant(use("Skill", skill="development-workflow"), message_id="m2"),
                                assistant(use("Skill", skill="test-engineer"), message_id="m3"))
        self.assertEqual(2, at)
        self.assertEqual({"skill": "development-workflow", "how": "invoquée", "tools_before": 1}, watcher.decision)
        self.assertEqual(["Read"], watcher.tools)
        self.assertEqual("faux-modele", watcher.init["model"])

    def test_reading_a_skill_file_counts_as_choosing_it(self):
        watcher, _ = self.feed(INIT, assistant(use("Read", file_path="C:\\p\\.claude\\skills\\code-review\\SKILL.md")))
        self.assertEqual(("code-review", "SKILL.md lu"), (watcher.decision["skill"], watcher.decision["how"]))

    def test_a_plugin_prefix_and_a_slash_are_removed(self):
        watcher, _ = self.feed(INIT, assistant(use("Skill", command="/plugin:security-audit")))
        self.assertEqual("security-audit", watcher.decision["skill"])

    def test_a_subagent_skill_is_not_the_session_choice(self):
        watcher, at = self.feed(INIT, assistant(use("Skill", skill="code-review"), parent="t-Agent"))
        self.assertIsNone(at)
        self.assertIsNone(watcher.decision)

    def test_too_many_tools_without_a_skill_means_none(self):
        lines = [INIT] + [assistant(use("Grep", pattern="x"), message_id="m%d" % i) for i in range(5)]
        watcher, at = self.feed(*lines, max_tools=3)
        self.assertEqual(3, at)
        self.assertEqual({"skill": M.NONE, "how": "3 appels d'outils sans skill", "tools_before": 3},
                         watcher.decision)

    def test_a_session_that_ends_without_a_skill_means_none(self):
        watcher, _ = self.feed(INIT, json.dumps({"type": "result", "subtype": "success", "is_error": False}))
        self.assertEqual(M.NONE, watcher.decision["skill"])
        self.assertEqual("session terminée sans skill", watcher.decision["how"])

    def test_a_session_stopped_by_its_budget_decides_nothing(self):
        watcher, _ = self.feed(INIT, json.dumps({"type": "result", "subtype": "error_max_budget_usd",
                                                 "is_error": True}))
        self.assertIsNone(watcher.decision)
        self.assertEqual("error_max_budget_usd", watcher.result["subtype"])

    def test_tokens_are_counted_once_per_message_and_bad_lines_are_counted(self):
        usage = {"input_tokens": 2, "cache_read_input_tokens": 100, "output_tokens": 7}
        watcher, _ = self.feed(INIT, "pas du JSON", assistant(use("Read", file_path="a"), usage=usage),
                               assistant(use("Read", file_path="b"), usage=usage))
        self.assertEqual({"input_tokens": 2, "cache_read_input_tokens": 100, "output_tokens": 7}, watcher.tokens())
        self.assertEqual(1, watcher.unparsed)


class OutcomeTest(unittest.TestCase):
    def test_outcomes(self):
        target = case(["requirements-engineer"], ["development-workflow"])
        self.assertEqual("ATTENDUE", M.outcome_of(target, "requirements-engineer"))
        self.assertEqual("ACCEPTABLE", M.outcome_of(target, "development-workflow"))
        self.assertEqual("AUTRE", M.outcome_of(target, "code-review"))
        self.assertEqual("AUCUNE", M.outcome_of(target, M.NONE))
        self.assertEqual("ATTENDUE", M.outcome_of(case([M.NONE]), M.NONE))
        self.assertEqual("AUTRE", M.outcome_of(case([M.NONE]), "development-workflow"))

    def test_summary_counts_decided_runs_only(self):
        cases = [case(["code-review"], case_id="R"), case([M.NONE], ["development-workflow"], case_id="N")]
        runs = [{"case": "R", "attempt": 1, "status": "PASS", "skill": "code-review", "outcome": "ATTENDUE"},
                {"case": "R", "attempt": 2, "status": "FAIL", "skill": M.NONE, "outcome": "AUCUNE"},
                {"case": "N", "attempt": 1, "status": "PASS", "skill": "development-workflow",
                 "outcome": "ACCEPTABLE"},
                {"case": "N", "attempt": 2, "status": "NOT_RUN", "reason": "délai dépassé"}]
        summary = M.summarize(runs, cases)
        self.assertEqual({"ATTENDUE": 1, "ACCEPTABLE": 1, "AUTRE": 0, "AUCUNE": 1, "runs": 4, "decided": 3,
                          "not_decided": 1}, summary["totals"])
        self.assertEqual(["code-review", M.NONE], summary["by_case"]["R"]["choices"])
        self.assertEqual(1, summary["by_case"]["N"]["not_decided"])
        self.assertEqual({"ATTENDUE": 1, "ACCEPTABLE": 0, "AUTRE": 0, "AUCUNE": 1, "cases": 1},
                         summary["by_skill"]["code-review"])
        results = {"generated_at": "2026-12-30T10:00:00", "claude": {"version": "0.0.0"},
                   "repository": {"commit": "abc", "dirty": False}, "options": {"repeat": 2},
                   "runs": runs, "summary": summary}
        text = M.markdown_summary(results)
        self.assertIn("| Skill visée | 1 / 3 (33 %) |", text)
        self.assertIn("| Sans décision (NOT_RUN ou ERROR) | 1 / 4 |", text)
        self.assertIn("| `code-review` | 1 | 1 | 0 | 0 | 1 |", text)


class CommandTest(unittest.TestCase):
    def test_the_session_is_read_only_and_capped(self):
        command = M.trigger_command("claude", 0.5)
        self.assertEqual(["claude", "-p"], command[:2])
        for flag, value in (("--permission-mode", "dontAsk"), ("--setting-sources", "project,local"),
                            ("--max-budget-usd", "0.50")):
            self.assertEqual(value, command[command.index(flag) + 1])
        disallowed = command[command.index("--disallowedTools") + 1:command.index("--allowedTools")]
        self.assertEqual(["Edit", "Write", "NotebookEdit"], disallowed)
        allowed = command[command.index("--allowedTools") + 1:]
        self.assertIn("Skill", allowed)
        self.assertNotIn("Agent", allowed)
        self.assertNotIn("Edit", allowed)


class MainTest(IsolatedTestCase):
    def main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = M.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_nothing_runs_without_execute(self):
        with mock.patch.object(M, "run_case") as run_case:
            code, out, _ = self.main("--only", "DW-BUG,NONE-VERSION")
        self.assertEqual(0, code)
        run_case.assert_not_called()
        self.assertIn("rien n'est exécuté, chaque mesure reste NOT_RUN", out)
        self.assertIn("[DW-BUG] visée : development-workflow ; acceptable : spring-boot-baseline", out)
        self.assertIn("[NONE-VERSION] visée : aucune", out)
        self.assertNotIn("[TESTS]", out)

    def test_invalid_corpus_unknown_case_and_missing_claude(self):
        bad = os.path.join(self.tmp, "cases.yml")
        self.write(bad, "schema_version: 1\nexample: demo-shop\ncases:\n  - id: X\n    request: /code-review\n"
                        "    expected: [code-review]\n")
        code, _, err = self.main("--cases", bad)
        self.assertEqual(2, code)
        self.assertIn("la demande ne doit pas commencer par une commande", err)
        self.assertEqual(2, self.main("--only", "INCONNUE")[0])
        with mock.patch.object(M.R, "find_claude", return_value=None):
            code, _, err = self.main("--execute", "--only", "DW-BUG")
        self.assertEqual(2, code)
        self.assertIn("mesures NOT_RUN", err)


FAKE_CLAUDE = r'''
import json, os, sys, time
if "--version" in sys.argv:
    print("0.0.0 (faux claude)")
    sys.exit(0)
prompt = sys.stdin.buffer.read().decode("utf-8")
with open(os.environ["FAKE_CLAUDE_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps({"argv": sys.argv[1:], "prompt": prompt, "cwd": os.getcwd(),
                          "files": sorted(os.listdir(os.getcwd()))}) + "\n")
behaviour = os.environ["FAKE_CLAUDE_BEHAVIOUR"]
if behaviour == "crash":
    sys.stderr.write("panne simulée")
    sys.exit(3)
def emit(event):
    sys.stdout.write(json.dumps(event) + "\n")
    sys.stdout.flush()
emit({"type": "system", "subtype": "init", "model": "faux-modele", "claude_code_version": "0.0.0",
      "skills": ["development-workflow"]})
if behaviour == "skill":
    emit({"type": "assistant", "parent_tool_use_id": None, "message": {"id": "m1", "content": [
        {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "README.md"}}]}})
    emit({"type": "assistant", "parent_tool_use_id": None, "message": {"id": "m2", "content": [
        {"type": "tool_use", "id": "t2", "name": "Skill", "input": {"skill": "development-workflow"}}]}})
    time.sleep(120)
elif behaviour == "answer":
    emit({"type": "result", "subtype": "success", "is_error": False, "total_cost_usd": 0.01, "num_turns": 1})
elif behaviour == "slow":
    time.sleep(120)
'''


class FakeClaudeRunTest(IsolatedTestCase):
    """Sessions d'un faux `claude` sur un projet minimal (installation du framework remplacée)."""

    def setUp(self):
        super().setUp()
        script = os.path.join(self.tmp, "fake_claude.py")
        self.write(script, FAKE_CLAUDE)
        if os.name == "nt":
            self.claude = os.path.join(self.tmp, "claude.cmd")
            self.write(self.claude, '@"%s" "%s" %%*\r\n' % (sys.executable, script))
        else:
            self.claude = os.path.join(self.tmp, "claude")
            self.write(self.claude, '#!/bin/sh\nexec "%s" "%s" "$@"\n' % (sys.executable, script))
            os.chmod(self.claude, 0o755)
        self.log = os.path.join(self.tmp, "fake-claude.jsonl")
        os.environ["FAKE_CLAUDE_LOG"] = self.log
        self.base = os.path.join(self.tmp, "base", "demo-shop")
        self.write(os.path.join(self.base, "README.md"), "Boutique\n")
        self.output = os.path.join(self.tmp, "resultats")
        os.makedirs(self.output)
        self.args = M.argparse.Namespace(budget_usd=0.5, model=None, timeout=60, keep=False, max_tools=8,
                                         skills=["development-workflow", "code-review"])

    def run_one(self, behaviour, target, attempt=1):
        os.environ["FAKE_CLAUDE_BEHAVIOUR"] = behaviour
        return M.run_case(target, attempt, self.base, self.claude, self.args, self.output)

    def calls(self):
        with open(self.log, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle]

    def test_the_session_is_stopped_at_the_first_skill(self):
        target = case(["development-workflow"], request="Corrige le total.", case_id="DW")
        target["files"] = {"audits/findings.yml": "findings: []\n"}
        started = time.time()
        record = self.run_one("skill", target)
        self.assertLess(time.time() - started, 60, "la session n'a pas été arrêtée")
        self.assertEqual("PASS", record["status"], record)
        self.assertEqual(("development-workflow", "ATTENDUE", 1), (record["skill"], record["outcome"],
                                                                   record["tools_before"]))
        self.assertTrue(record["stopped_early"])
        self.assertIn("skills absentes de la session : code-review", record["notes"])
        call = self.calls()[0]
        self.assertEqual("Corrige le total.", call["prompt"])
        self.assertIn("audits", call["files"])
        self.assertFalse(os.path.exists(call["cwd"]))
        self.assertTrue(os.path.isfile(os.path.join(self.output, "DW-1", "transcript.jsonl")))
        self.assertTrue(os.path.isfile(os.path.join(self.base, "README.md")))

    def test_an_answer_without_a_skill_is_none(self):
        record = self.run_one("answer", case([M.NONE], case_id="N"))
        self.assertEqual(("PASS", M.NONE, "ATTENDUE"), (record["status"], record["skill"], record["outcome"]))
        self.assertEqual(0.01, record["cost_usd"])
        record = self.run_one("answer", case(["code-review"], case_id="R"))
        self.assertEqual(("FAIL", "AUCUNE"), (record["status"], record["outcome"]))

    def test_a_session_that_does_not_start_is_an_error(self):
        record = self.run_one("crash", case(["code-review"], case_id="R"))
        self.assertEqual("ERROR", record["status"], record)
        self.assertIn("panne simulée", record["reason"])

    def test_a_session_without_decision_before_the_timeout_is_not_run(self):
        self.args.timeout = 3
        started = time.time()
        record = self.run_one("slow", case(["code-review"], case_id="R"))
        self.assertLess(time.time() - started, 60)
        self.assertEqual("NOT_RUN", record["status"], record)
        self.assertIn("délai dépassé (3 s)", record["reason"])

    def test_main_writes_the_results(self):
        os.environ["FAKE_CLAUDE_BEHAVIOUR"] = "answer"
        with mock.patch.object(M, "prepare_base", return_value=(self.base, [])):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = M.main(["--execute", "--claude", self.claude, "--only", "NONE-VERSION,CODE-REVIEW",
                               "--repeat", "2", "--output", self.output])
        self.assertEqual(0, code, err.getvalue())
        with open(os.path.join(self.output, "results.json"), encoding="utf-8") as handle:
            results = json.load(handle)
        self.assertEqual(["CODE-REVIEW", "NONE-VERSION", "CODE-REVIEW", "NONE-VERSION"],
                         [r["case"] for r in results["runs"]])
        self.assertEqual({"ATTENDUE": 2, "ACCEPTABLE": 0, "AUTRE": 0, "AUCUNE": 2, "runs": 4, "decided": 4,
                          "not_decided": 0}, results["summary"]["totals"])
        with open(os.path.join(self.output, "results.md"), encoding="utf-8") as handle:
            self.assertIn("| Skill visée | 2 / 4 (50 %) |", handle.read())


if __name__ == "__main__":
    unittest.main()
