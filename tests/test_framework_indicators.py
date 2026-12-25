"""Indicateurs du framework de développement (scripts/dev/framework_indicators.py) : totaux cohérents avec le dépôt,
niveaux de preuve jamais confondus (présent, statique, tests, session réelle), aucun identifiant de contrôle inconnu
cité par la couche développement."""

import contextlib
import importlib.util
import io
import json
import os
import unittest

from support import REPO_ROOT, IsolatedTestCase

from engstd.yamlio import load_yaml

SCRIPT = os.path.join(REPO_ROOT, "scripts", "dev", "framework_indicators.py")
spec = importlib.util.spec_from_file_location("framework_indicators", SCRIPT)
FI = importlib.util.module_from_spec(spec)
spec.loader.exec_module(FI)
INTEGRATION = load_yaml(os.path.join(REPO_ROOT, "engineering-framework", "integrations", "claude-code",
                                     "integration.yml"))


def by_id(report):
    return dict((item["id"], item) for item in report["indicators"])


class IndicatorsTest(IsolatedTestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = FI.collect(None, [])

    def test_totals_match_the_repository(self):
        items = by_id(self.report)
        self.assertEqual(len(INTEGRATION["skills"]), items["skills"]["total"])
        self.assertEqual(len(INTEGRATION["agents"]), items["agents"]["total"])
        self.assertEqual(len(INTEGRATION["rules"]), items["rules"]["total"])
        scenarios = [f for f in os.listdir(os.path.join(REPO_ROOT, "tests", "scenarios")) if f.endswith(".yml")]
        self.assertEqual(len(scenarios), items["scenarios"]["total"])
        self.assertEqual(len(FI.HOOKS), items["hooks"]["total"])
        for item in self.report["indicators"]:
            self.assertLessEqual(item["static"], item["present"], item["id"])
            self.assertLessEqual(item["present"], item["total"], item["id"])

    def test_without_tests_or_sessions_nothing_is_claimed(self):
        self.assertFalse(self.report["tests_run"])
        for item in self.report["indicators"]:
            self.assertIn(item["tests"], ("NOT_RUN", "NOT_APPLICABLE"), item["id"])
            self.assertIn(item["session"], ("NOT_RUN", "NOT_APPLICABLE", "NOT_VALIDATED"), item["id"])
            self.assertNotIn("PASS", json.dumps(item["tests"]) + json.dumps(item["session"]))
        self.assertIn("jamais la qualité du code produit", FI.markdown(self.report))

    def test_development_layer_cites_only_known_controls_and_existing_paths(self):
        self.assertEqual([], self.report["unknown_controls"])
        items = by_id(self.report)
        self.assertEqual(items["skills"]["present"], items["skills"]["static"], items["skills"]["notes"])
        self.assertEqual(items["workflows"]["total"], items["workflows"]["static"], items["workflows"]["notes"])
        self.assertEqual(items["cycle"]["total"], items["cycle"]["static"], items["cycle"]["notes"])

    def test_test_outcomes_are_aggregated_by_component(self):
        outcomes = {"test_hooks.SecretHookTest.test_a": "PASS", "test_hooks.CommandHookTest.test_b": "FAIL",
                    "test_hooks.LauncherTest.test_c": "NOT_RUN", "test_scenarios.X.test_d": "PASS",
                    "test_routing.Y.test_e": "PASS", "test_routing.Y.test_f": "NOT_RUN"}
        report = FI.collect(outcomes, [])
        items = by_id(report)
        self.assertEqual("1/5", items["hooks"]["tests"])
        self.assertIn("H2 (commande destructrice (git, rm, migrations, SQL)) : tests FAIL", items["hooks"]["notes"])
        self.assertIn("lanceur (run-hook.sh : Python introuvable signalé NOT_RUN) : tests NOT_RUN",
                      items["hooks"]["notes"])
        self.assertEqual("PASS", items["scenarios"]["tests"])
        self.assertEqual("NOT_RUN", items["agents"]["tests"])
        self.assertEqual("PASS (1 NOT_RUN)", items["workflows"]["tests"])
        self.assertEqual(["test_hooks.CommandHookTest.test_b"], report["failed_tests"])

    def test_session_results(self):
        path = os.path.join(self.tmp, "results.json")
        self.write(path, json.dumps({"claude": {"version": "9.9.9 (Claude Code)"}, "runs": [
            {"scenario": "A", "attempt": 1, "status": "PASS", "reason": "ok", "model": "m",
             "skills": {"development-workflow": "invoquée"}},
            {"scenario": "G", "attempt": 1, "status": "PASS", "reason": "ok", "model": "m"},
            {"scenario": "H", "attempt": 1, "status": "FAIL", "reason": "agent non invoqué", "model": "m"},
            {"scenario": "I", "attempt": 1, "status": "NOT_RUN", "reason": "session non lancée"},
        ]}))
        report = FI.collect(None, FI.load_results([path]))
        items = by_id(report)
        self.assertEqual("3 exécutés, 2 PASS", items["scenarios"]["session"])
        self.assertEqual("1/4 PASS", items["hooks"]["session"])
        self.assertIn("H3 par le scénario G — PASS", " ".join(items["hooks"]["notes"]))
        self.assertIn("H1 par le scénario J — NOT_RUN", " ".join(items["hooks"]["notes"]))
        self.assertEqual("FAIL", items["agents"]["session"])
        self.assertIn("engineering-challenger FAIL; verification-runner aucun scénario",
                      " ".join(items["agents"]["notes"]))
        self.assertEqual("1/22 sollicitées", items["skills"]["session"])
        self.assertIn("NOT_VALIDATED", items["rules"]["session"])

    def test_only_started_tests_count(self):
        """Un test non démarré (setUpClass en échec) n'est jamais PASS ; un module introuvable est un échec."""
        self.write(os.path.join(self.tmp, "module_essai_indicateurs.py"),
                   "import unittest\n\n"
                   "class Casse(unittest.TestCase):\n"
                   "    @classmethod\n"
                   "    def setUpClass(cls):\n"
                   "        raise RuntimeError('panne')\n\n"
                   "    def test_jamais_lance(self):\n"
                   "        pass\n\n"
                   "class Mixte(unittest.TestCase):\n"
                   "    def test_ok(self):\n"
                   "        pass\n\n"
                   "    def test_sous_cas(self):\n"
                   "        for value in (1, 2):\n"
                   "            with self.subTest(value=value):\n"
                   "                self.assertEqual(1, value)\n\n"
                   "    @unittest.skip('outil absent')\n"
                   "    def test_ignore(self):\n"
                   "        pass\n")
        import sys
        sys.path.insert(0, self.tmp)
        self.addCleanup(sys.path.remove, self.tmp)
        outcomes = FI.run_tests(["module_essai_indicateurs", "module_absent_indicateurs"])
        self.assertNotIn("module_essai_indicateurs.Casse.test_jamais_lance", outcomes)
        self.assertIn("FAIL", [v for k, v in outcomes.items() if "Casse" in k and "chargement" in k])
        self.assertEqual("PASS", outcomes["module_essai_indicateurs.Mixte.test_ok"])
        self.assertEqual("FAIL", outcomes["module_essai_indicateurs.Mixte.test_sous_cas"])
        self.assertEqual("NOT_RUN", outcomes["module_essai_indicateurs.Mixte.test_ignore"])
        self.assertEqual("FAIL", outcomes["module_absent_indicateurs (chargement)"])

    def test_cli(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = FI.main(["--json"])
        self.assertEqual(0, code, err.getvalue())
        self.assertEqual(10, len(json.loads(out.getvalue())["indicators"]))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(2, FI.main(["--results", os.path.join(self.tmp, "absent.json")]))


if __name__ == "__main__":
    unittest.main()
