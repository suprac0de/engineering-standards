"""Scénarios de développement (tests/scenarios/, scénarios A à F de la mission et scénarios d'intégration).

Exécution statique : le moteur de routage est réellement exécuté sur la classification de chaque scénario et doit
produire la sélection attendue (composants obligatoires et interdits) ; chaque point que la mission demande de
vérifier est rattaché à un texte existant d'un composant sélectionné. Ce qui dépend du modèle (classer la demande,
suivre le workflow) ne se vérifie qu'en session réelle : scripts/dev/run_scenarios.py.
"""

import importlib.util
import json
import os
import re
import shutil
import unittest

from support import FRAMEWORK_ROOT, REPO_ROOT, IsolatedTestCase

from engstd.catalog import load_catalog
from engstd.routing import SIZES, route

RUNNER = os.path.join(REPO_ROOT, "scripts", "dev", "run_scenarios.py")
MISSION_IDS = ["A", "B", "C", "D", "E", "F"]
SELECTION_KEYS = ("skills", "technology_skills", "challenges", "agents", "audits")


def load_runner():
    spec = importlib.util.spec_from_file_location("run_scenarios", RUNNER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def normalized(text):
    return re.sub(r"\s+", " ", text).strip()


def read(rel):
    with open(os.path.join(REPO_ROOT, *rel.split("/")), encoding="utf-8") as handle:
        return handle.read()


def routed(routing, scenario, **kwargs):
    cls = scenario["classification"]
    return route(routing, cls["type"], cls["size"], cls["signals"], components=cls.get("components") or None,
                 **kwargs)


def selected_ids(result):
    return dict((key, [item["id"] for item in result[key]]) for key in SELECTION_KEYS)


class ScenarioDefinitionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner = load_runner()
        cls.scenarios = cls.runner.load_scenarios()
        catalog = load_catalog(FRAMEWORK_ROOT)
        assert not catalog.errors, catalog.errors
        cls.routing = catalog.routing
        cls.controls = catalog.controls

    def mission(self):
        return [data for _, data in self.scenarios if data.get("mission")]

    def test_scenarios_are_well_formed(self):
        self.assertTrue(self.scenarios)
        for path, data in self.scenarios:
            with self.subTest(scenario=os.path.basename(path)):
                self.assertEqual([], self.runner.scenario_problems(path, data))

    def test_mission_scenarios_a_to_f_are_defined_once(self):
        ids = [data["id"] for _, data in self.scenarios]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(MISSION_IDS, [data["id"] for data in self.mission()])

    def test_routing_produces_the_expected_selection(self):
        for scenario in self.mission():
            with self.subTest(scenario=scenario["id"]):
                expected = scenario["expected"]
                result = routed(self.routing, scenario)
                self.assertEqual(expected["size"], result["classification"]["size"])
                self.assertEqual(expected["follow_workflow"], result["workflow"]["follow"])
                self.assertEqual(expected["workflow"], result["workflow"]["file"])
                ids = selected_ids(result)
                for key in SELECTION_KEYS:
                    required, forbidden = expected[key]["required"], expected[key]["forbidden"]
                    self.assertEqual([], [i for i in required if i not in ids[key]], "%s manquants" % key)
                    unwanted = ids[key] if "*" in forbidden else [i for i in ids[key] if i in forbidden]
                    self.assertEqual([], unwanted, "%s interdits" % key)
                controls = [c["id"] for c in result["controls"]]
                self.assertEqual([], [c for c in expected["controls"]["required"] if c not in controls])
                self.assertGreaterEqual(len(result["human_checkpoints"]), expected["human_checkpoints"]["min"])

    def test_expected_identifiers_exist(self):
        known = {
            "skills": set(self.routing["skills"]),
            "technology_skills": set(t["skill"] for t in self.routing["technologies"]),
            "challenges": set(self.routing["challenges"]["angles"]),
            "agents": set(a["id"] for a in self.routing["agents"]),
            "audits": set(a for t in self.routing["task_types"] for v in (t.get("audits") or {}).values() for a in v)
            | set(a for s in self.routing["signals"] for a in s["audits"]),
        }
        for scenario in self.mission():
            with self.subTest(scenario=scenario["id"]):
                expected = scenario["expected"]
                for key in SELECTION_KEYS:
                    names = [n for n in expected[key]["required"] + expected[key]["forbidden"] if n != "*"]
                    self.assertEqual([], [n for n in names if n not in known[key]], key)
                self.assertEqual([], [c for c in expected["controls"]["required"] if c not in self.controls])
                cls = scenario["classification"]
                self.assertIn(cls["size"], SIZES)

    def test_mission_points_are_covered_by_selected_components(self):
        for scenario in self.mission():
            result = routed(self.routing, scenario)
            chosen = set(i for ids in selected_ids(result).values() for i in ids)
            for item in scenario["coverage"]:
                with self.subTest(scenario=scenario["id"], need=item["need"]):
                    self.assertTrue(os.path.isfile(os.path.join(REPO_ROOT, *item["file"].split("/"))), item["file"])
                    self.assertIn(normalized(item["text"]), normalized(read(item["file"])))
                    if item.get("selected"):
                        self.assertIn(item["selected"], chosen)

    def test_live_checks_accept_the_expected_classification(self):
        for scenario in self.mission():
            cls = scenario["classification"]
            for check in scenario["live"]["checks"]:
                if check["check"] != "route" or check["level"] != "required":
                    continue
                with self.subTest(scenario=scenario["id"]):
                    if check.get("types"):
                        self.assertIn(cls["type"], check["types"])
                    if check.get("sizes"):
                        self.assertIn(cls["size"], check["sizes"])
                    self.assertEqual([], [s for s in check.get("signals_required", []) if s not in cls["signals"]])
                    for group in check.get("signals_any", []):
                        self.assertTrue(set(group) & set(cls["signals"]), group)

    def test_live_skills_and_agents_exist(self):
        skills = set(os.listdir(os.path.join(REPO_ROOT, ".claude", "skills")))
        agents = set(a["id"] for a in self.routing["agents"])
        for _, scenario in self.scenarios:
            for check in scenario["live"]["checks"]:
                names = [n for n in check.get("invoked", []) + check.get("forbidden", []) if n != "*"]
                if check["check"] == "skills":
                    self.assertEqual([], [n for n in names if n not in skills], scenario["id"])
                elif check["check"] == "agents":
                    self.assertEqual([], [n for n in names if n not in agents], scenario["id"])

    def test_small_change_triggers_nothing_heavy(self):
        """Scénario F : ni workflow, ni skill de développement, ni angle, ni agent, ni audit lourd."""
        scenario = [s for s in self.mission() if s["id"] == "F"][0]
        result = routed(self.routing, scenario)
        self.assertFalse(result["workflow"]["follow"])
        self.assertEqual([], result["skills"])
        self.assertEqual([], result["challenges"])
        self.assertEqual([], result["agents"])
        self.assertEqual(["code-review"], [a["id"] for a in result["audits"]])


class ScenarioOnDemoProjectTest(IsolatedTestCase):
    """`engstd route` en ligne de commande, sur le projet de démonstration de chaque scénario avec ses fichiers."""

    def test_route_on_each_scenario_project(self):
        runner = load_runner()
        for _, scenario in runner.load_scenarios():
            if not scenario.get("mission"):
                continue
            with self.subTest(scenario=scenario["id"]):
                project = os.path.join(self.tmp, scenario["id"])
                shutil.copytree(os.path.join(REPO_ROOT, "tests", "fixtures", scenario["live"]["fixture"]), project)
                for rel, content in (scenario["live"].get("files") or {}).items():
                    self.write(os.path.join(project, *rel.split("/")), content)
                cls = scenario["classification"]
                args = ["route", "--project", project, "--type", cls["type"], "--size", cls["size"], "--json"]
                if cls["signals"]:
                    args += ["--signal", ",".join(cls["signals"])]
                if cls.get("components"):
                    args += ["--component", ",".join(cls["components"])]
                code, out, err = self.engstd(*args)
                self.assertEqual(0, code, err)
                result = json.loads(out)
                self.assertEqual([], result["warnings"])
                for tech in result["technology_skills"]:
                    self.assertEqual("yes", tech["applies"])
                    self.assertTrue(tech["paths"], tech)
                # Sur un projet, l'applicabilité de chaque contrôle désigné est résolue par son profil (par exemple
                # SEC-AUTHN-001, stockage des mots de passe, non applicable quand l'authentification est déléguée).
                unresolved = [c["id"] for c in result["controls"] if c["applicable"] is None]
                self.assertEqual([], unresolved)


if __name__ == "__main__":
    unittest.main()
