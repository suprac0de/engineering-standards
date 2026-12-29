"""Routage du développement : table core/development/routing.yml, cohérence avec la matrice de risque, les workflows
et les skills distribuées, sélection (`engstd route`) et validation des erreurs."""

import glob
import json
import os
import re
import shutil
import unittest

from support import FRAMEWORK_ROOT, REPO_ROOT, IsolatedTestCase

from engstd.catalog import load_catalog
from engstd.errors import ConfigError
from engstd.routing import SIZES, route
from engstd.yamlio import load_yaml

ROUTING = os.path.join(FRAMEWORK_ROOT, "core", "development", "routing.yml")
MATRIX = os.path.join(FRAMEWORK_ROOT, "core", "audits", "change-risk-matrix.md")
WORKFLOWS = os.path.join(FRAMEWORK_ROOT, "core", "development", "workflows")
CHALLENGES = os.path.join(FRAMEWORK_ROOT, "core", "development", "challenges")
ANGLES_SENTENCE = "Angles de challenge (`engineering-challenge`) :"
WORKFLOW_SECTIONS = ["Déclenchement", "Informations nécessaires", "Étapes", "Skills sollicitées", "Validations",
                     "Livrables", "Conditions de sortie", "Intervention humaine"]
STEP_LEVELS = {"tous": "trivial", "small+": "small", "standard+": "standard", "complex": "complex"}


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def sections(text):
    """Sections de niveau 2 d'un document Markdown : {titre: contenu}, dans l'ordre."""
    result = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            result[current] = []
        elif current is not None:
            result[current].append(line)
    return dict((title, "\n".join(lines)) for title, lines in result.items())


def workflow_angles(text):
    """Angles par taille annoncés dans la section « Skills sollicitées » d'un workflow : {taille: [angles]}."""
    paragraph = []
    for line in text.splitlines():
        if line.startswith(ANGLES_SENTENCE) or (paragraph and line.strip()):
            paragraph.append(line.strip())
        elif paragraph:
            break
    sentence = " ".join(paragraph)[len(ANGLES_SENTENCE):].split(".")[0]
    result = {}
    for part in sentence.split(" ; "):
        match = re.match(r"^\s*`([a-z]+)` : (.+)$", part)
        if match:
            result[match.group(1)] = re.findall(r"`([a-z-]+)`", match.group(2))
    return paragraph != [], result


def matrix_rows():
    rows = {}
    for line in read(MATRIX).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0] not in ("Type de changement", "---"):
            rows[cells[0]] = re.findall(r"`([A-Z][A-Z0-9-]+-[0-9]{3})`", cells[2])
    return rows


class ShippedRoutingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog(FRAMEWORK_ROOT)
        cls.routing = cls.catalog.routing
        cls.integration = load_yaml(os.path.join(FRAMEWORK_ROOT, "integrations", "claude-code", "integration.yml"))

    def test_routing_is_loaded_without_error(self):
        self.assertIsNotNone(self.routing)
        routing_issues = [i for i in self.catalog.issues if "routing" in i.location]
        self.assertEqual([], routing_issues)

    def test_signals_mirror_the_change_risk_matrix(self):
        rows = matrix_rows()
        self.assertTrue(rows)
        by_row = dict((s["matrix_row"], s) for s in self.routing["signals"])
        self.assertEqual(sorted(rows), sorted(by_row), "une ligne de la matrice par signal, et inversement")
        for row, controls in rows.items():
            self.assertEqual(controls, by_row[row]["controls"], "contrôles du signal %s" % by_row[row]["id"])

    def test_skills_and_audits_are_distributed_skills(self):
        distributed = set(self.integration["skills"])
        named = set(self.routing["skills"]) | set(self.routing["audits"]) | {self.routing["challenges"]["skill"]}
        named |= set(t["skill"] for t in self.routing["technologies"])
        self.assertEqual([], sorted(named - distributed), "skills de la table absentes de integration.yml")

    def test_optional_skills_are_carried_by_a_distributed_rule(self):
        never_optional = {"api-designer", "database-engineer", "secure-coding-guardian"}
        entries = [(size, e) for size, items in (self.routing.get("optional_skills") or {}).items() for e in items]
        self.assertTrue(entries)
        for size, entry in entries:
            self.assertNotIn(entry["skill"], never_optional, "skill de contrat, de données ou de sécurité (%s)" % size)
            self.assertIn(entry["rule"], self.integration["rules"], "rule non distribuée (%s)" % size)
            rule = read(os.path.join(REPO_ROOT, ".claude", "rules", "engineering-framework", entry["rule"] + ".md"))
            self.assertIn("`%s`" % entry["skill"], rule, "la rule %s ne cite pas la skill" % entry["rule"])

    def test_every_workflow_file_is_routed_once(self):
        files = sorted(os.path.relpath(p, FRAMEWORK_ROOT).replace(os.sep, "/")
                       for p in glob.glob(os.path.join(WORKFLOWS, "*.md")) if not p.endswith("README.md"))
        routed = sorted(t["workflow"] for t in self.routing["task_types"])
        self.assertEqual(files, routed)

    def test_workflows_have_the_mandatory_sections_in_order(self):
        for task in self.routing["task_types"]:
            titles = list(sections(read(os.path.join(FRAMEWORK_ROOT, task["workflow"]))))
            self.assertEqual(WORKFLOW_SECTIONS, titles, task["workflow"])

    def test_workflow_steps_are_annotated_by_size(self):
        for task in self.routing["task_types"]:
            steps = sections(read(os.path.join(FRAMEWORK_ROOT, task["workflow"])))["Étapes"]
            numbered = [l for l in steps.splitlines() if re.match(r"^[0-9]+\. ", l)]
            self.assertTrue(numbered, task["workflow"])
            minimum = SIZES.index(task.get("min_size", "trivial"))
            for line in numbered:
                match = re.match(r"^[0-9]+\. `\[(tous|small\+|standard\+|complex)\]` \*\*", line)
                self.assertIsNotNone(match, "%s : étape non annotée : %s" % (task["workflow"], line))
                level = SIZES.index(STEP_LEVELS[match.group(1)])
                if task.get("code_change") is not False:
                    self.assertGreaterEqual(level, max(minimum, 1), "%s : %s" % (task["workflow"], line))

    def test_workflows_name_the_routed_skills(self):
        for task in self.routing["task_types"]:
            text = sections(read(os.path.join(FRAMEWORK_ROOT, task["workflow"])))["Skills sollicitées"]
            for size, names in task["skills"].items():
                for name in names:
                    self.assertIn("`%s`" % name, text, "%s (%s)" % (task["workflow"], size))
                for line in text.splitlines():
                    if line.startswith("| `%s` |" % size):
                        self.assertEqual(sorted(names), sorted(re.findall(r"`([a-z-]+)`", line.split("|")[2])),
                                         "%s : ligne %s" % (task["workflow"], size))

    def test_each_angle_has_its_file_and_every_file_is_an_angle(self):
        files = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(CHALLENGES, "*.md"))
                       if not p.endswith("README.md"))
        self.assertEqual(sorted(self.routing["challenges"]["angles"]), files)
        index = read(os.path.join(CHALLENGES, "README.md"))
        for angle in files:
            self.assertIn("| `%s` |" % angle, index)

    def test_workflows_name_the_routed_challenges(self):
        for task in self.routing["task_types"]:
            text = sections(read(os.path.join(FRAMEWORK_ROOT, task["workflow"])))
            present, announced = workflow_angles(text["Skills sollicitées"])
            if task.get("code_change") is False:
                self.assertFalse(present, task["workflow"])
                continue
            self.assertTrue(present, "%s : angles de challenge non annoncés" % task["workflow"])
            self.assertEqual(task.get("challenges") or {}, announced, task["workflow"])
            self.assertIn("**Challenger**", text["Étapes"], task["workflow"])

    def test_development_skills_reference_existing_guides(self):
        for name in self.routing["skills"]:
            path = os.path.join(REPO_ROOT, ".claude", "skills", name, "SKILL.md")
            self.assertTrue(os.path.isfile(path), name)

    def test_reference_validator_agrees(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema non installé (dépendance de test facultative)")
        schema = json.loads(read(os.path.join(FRAMEWORK_ROOT, "core", "schemas", "routing.schema.json")))
        errors = list(jsonschema.Draft202012Validator(schema).iter_errors(load_yaml(ROUTING)))
        self.assertEqual([], [e.message for e in errors])


class RouteSelectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routing = load_catalog(FRAMEWORK_ROOT).routing

    def ids(self, entries):
        return [e["id"] for e in entries]

    def test_trivial_task_does_not_follow_a_workflow(self):
        result = route(self.routing, "feature", "trivial", ["ui-text"])
        self.assertFalse(result["workflow"]["follow"])
        self.assertEqual([], result["skills"])
        self.assertEqual(["CQ-BUILD-001", "NG-I18N-001", "NG-A11Y-001"], self.ids(result["controls"]))

    def test_type_minimum_size_raises_the_size(self):
        result = route(self.routing, "api", "trivial")
        self.assertEqual("small", result["classification"]["size"])
        self.assertTrue(result["classification"]["size_reasons"])
        self.assertIn("api-designer", self.ids(result["skills"]))

    def test_signal_minimum_size_raises_the_size(self):
        result = route(self.routing, "feature", "small", ["authentication"])
        self.assertEqual("standard", result["classification"]["size"])
        self.assertEqual("small", result["classification"]["size_requested"])
        self.assertIn("security-audit", self.ids(result["audits"]))
        self.assertTrue(any("authentification" in c for c in result["human_checkpoints"]))

    def test_skills_follow_the_declared_order_and_completion_comes_last(self):
        result = route(self.routing, "feature", "standard", ["api-endpoint", "database-migration"])
        names = self.ids(result["skills"])
        self.assertEqual(sorted(names, key=self.routing["skills"].index), names)
        self.assertEqual("feature-completion", names[-1])
        self.assertEqual(len(names), len(set(names)))
        test_engineer = [e for e in result["skills"] if e["id"] == "test-engineer"][0]
        self.assertEqual(3, len(test_engineer["reasons"]))

    def test_skill_invocation_depends_on_the_size(self):
        small = route(self.routing, "feature", "small", ["ai-generated"])
        self.assertEqual([{"id": "test-engineer", "reasons": ["type feature, taille small"], "invocation": "optional",
                           "rule": "tests"}], small["skills"])
        standard = route(self.routing, "feature", "standard")
        self.assertTrue(standard["skills"])
        self.assertEqual({"required"}, set(e["invocation"] for e in standard["skills"]))
        self.assertTrue(all("rule" not in e for e in standard["skills"]))
        migration = route(self.routing, "bug-fix", "small", ["database-migration"])
        by_id = dict((e["id"], e["invocation"]) for e in migration["skills"])
        self.assertEqual({"database-engineer": "required", "test-engineer": "optional"}, by_id)

    def test_backend_feature_case(self):
        result = route(self.routing, "feature", "standard", ["api-endpoint"], components=["backend"])
        names = self.ids(result["skills"])
        for expected in ("requirements-engineer", "feature-architect", "api-designer", "secure-coding-guardian",
                         "test-engineer", "feature-completion"):
            self.assertIn(expected, names)
        self.assertEqual(["spring-boot-baseline"], self.ids(result["technology_skills"]))
        self.assertEqual("yes", result["technology_skills"][0]["applies"])

    def test_challenge_angles_by_case(self):
        cases = [
            (("bug-fix", "small"), []),
            (("feature", "standard", ["api-endpoint"]), ["security"]),
            (("feature", "standard", ["frontend-feature"]), []),
            (("feature", "complex", ["authentication"]), ["architecture", "security", "design", "tests"]),
            (("refactoring", "complex"), ["architecture", "design"]),
            (("feature", "trivial", ["ai-generated", "ui-text"]), []),
        ]
        for args, expected in cases:
            result = route(self.routing, *args)
            self.assertEqual(expected, self.ids(result["challenges"]), args)
            self.assertEqual("engineering-challenge", result["challenge_skill"])
        result = route(self.routing, "feature", "complex", ["payment"])
        names = self.ids(result["challenges"])
        self.assertEqual(sorted(names, key=self.routing["challenges"]["angles"].index), names)
        tests = [c for c in result["challenges"] if c["id"] == "tests"][0]
        self.assertEqual(["type feature, taille complex", "signal payment"], tests["reasons"])
        self.assertEqual("core/development/challenges/tests.md", tests["file"])

    def test_agents_by_case(self):
        cases = [
            (("bug-fix", "small"), []),
            (("feature", "trivial", ["ai-generated"]), []),
            (("feature", "standard", ["api-endpoint"]), ["verification-runner"]),
            (("feature", "complex", ["authentication"]), ["engineering-challenger", "verification-runner"]),
            # Taille complex sans angle retenu : pas de challenger.
            (("review", "complex"), ["verification-runner"]),
        ]
        for args, expected in cases:
            self.assertEqual(expected, self.ids(route(self.routing, *args)["agents"]), args)
        challenger = route(self.routing, "refactoring", "complex")["agents"][0]
        self.assertEqual(["taille complex (proposé à partir de complex), angles de challenge retenus"],
                         challenger["reasons"])
        self.assertIn("lecture seule", challenger["usage"])

    def test_review_and_completion_select_no_technology_skill(self):
        for task_type in ("review", "completion"):
            result = route(self.routing, task_type, "standard", components=["backend"])
            self.assertEqual([], result["technology_skills"])
        self.assertEqual(["code-review"], self.ids(route(self.routing, "review", "trivial")["skills"]))

    def test_unknown_components_make_technology_skills_conditional(self):
        result = route(self.routing, "bug-fix", "small")
        self.assertEqual({"spring-boot-baseline", "angular-baseline"}, set(self.ids(result["technology_skills"])))
        self.assertTrue(all(t["applies"] == "if-touched" for t in result["technology_skills"]))

    def test_detection_resolves_paths_and_reports_planned_packs(self):
        detection = {"components": [
            {"path": "api", "component": "backend", "pack": "java/spring-boot", "pack_status": "implemented"},
            {"path": "legacy", "component": "backend", "pack": "python/django", "pack_status": "planned"},
        ]}
        result = route(self.routing, "bug-fix", "small", detection=detection)
        self.assertEqual(["spring-boot-baseline"], self.ids(result["technology_skills"]))
        self.assertEqual(["api"], result["technology_skills"][0]["paths"])
        self.assertTrue(any("python/django" in w for w in result["warnings"]))

    def test_touched_component_without_its_pack_is_reported(self):
        detection = {"components": [{"path": "web", "component": "frontend", "pack": "typescript/react",
                                     "pack_status": "planned"}]}
        result = route(self.routing, "feature", "small", components=["frontend"], detection=detection)
        self.assertTrue(any("typescript/angular" in w and "non détecté" in w for w in result["warnings"]))
        result = route(self.routing, "feature", "small", components=["mobile"])
        self.assertEqual([], result["technology_skills"])
        self.assertTrue(result["warnings"])

    def test_control_applicability_comes_from_the_selection(self):
        selection = [{"id": "SEC-FILE-001", "title": "t", "applicable": False}]
        result = route(self.routing, "feature", "standard", ["file-transfer"], selection=selection)
        by_id = dict((c["id"], c) for c in result["controls"])
        self.assertIs(False, by_id["SEC-FILE-001"]["applicable"])
        self.assertIsNone(by_id["PERF-RES-001"]["applicable"])

    def test_invalid_classification_is_a_configuration_error(self):
        for args in (("nope", "small"), ("feature", "huge"), ("feature", "small", ["nope"])):
            with self.assertRaises(ConfigError):
                route(self.routing, *args)
        with self.assertRaises(ConfigError):
            route(self.routing, "feature", "small", components=["database"])


class RouteCliTest(IsolatedTestCase):
    def test_list(self):
        code, out, err = self.engstd("route", "--list")
        self.assertEqual(0, code, err)
        self.assertIn("legacy-modernization", out)
        self.assertIn("database-migration", out)
        self.assertIn("Angles de challenge (skill engineering-challenge) : architecture, security", out)

    def test_route_on_a_demo_project(self):
        project = self.project("java-spring-maven")
        code, out, err = self.engstd("route", "--project", project, "--type", "feature", "--size", "small",
                                     "--signal", "api-endpoint,authentication", "--explain")
        self.assertEqual(0, code, err)
        self.assertIn("taille standard (demandée : small)", out)
        self.assertIn("spring-boot-baseline", out)
        self.assertIn("security-audit", out)
        self.assertIn("SEC-AUTHZ-002 [applicable]", out)
        self.assertIn("Angles de challenge pendant le développement (skill engineering-challenge) :\n  - security", out)
        self.assertIn("Skills à invoquer (outil Skill), chacune à l'étape du workflow qui la cite :\n"
                      "  - requirements-engineer — type feature, taille standard", out)
        self.assertNotIn("facultative", out)
        self.assertIn("Une skill de cette liste non invoquée est signalée dans le compte rendu", out)

    def test_route_marks_an_optional_skill(self):
        project = self.project("angular-app")
        code, out, err = self.engstd("route", "--project", project, "--type", "feature", "--size", "small")
        self.assertEqual(0, code, err)
        self.assertIn("  - test-engineer (facultative à cette taille : la rule tests en porte l'essentiel)\n", out)

    def test_route_json(self):
        project = self.project("angular-app")
        code, out, err = self.engstd("route", "--project", project, "--type", "bug-fix", "--size", "small", "--json")
        self.assertEqual(0, code, err)
        data = json.loads(out)
        self.assertEqual("core/development/workflows/bug-fixing.md", data["workflow"]["file"])
        self.assertEqual(["angular-baseline"], [t["id"] for t in data["technology_skills"]])

    def test_usage_errors(self):
        project = self.project("angular-app")
        self.assertEqual(2, self.engstd("route", "--project", project)[0])
        self.assertEqual(2, self.engstd("route", "--project", project, "--type", "feature", "--size", "small",
                                        "--signal", "inconnu")[0])
        self.assertEqual(2, self.engstd("route", "--project", project, "--type", "feature", "--size", "énorme")[0])


class MutatedRoutingTest(IsolatedTestCase):
    """Chaque test altère une copie de la table et vérifie que l'erreur est détectée."""

    def setUp(self):
        super().setUp()
        self.root = os.path.join(self.tmp, "engineering-framework")
        for name in ("core", "technology-packs", "architecture-profiles"):
            shutil.copytree(os.path.join(FRAMEWORK_ROOT, name), os.path.join(self.root, name))
        self.path = os.path.join(self.root, "core", "development", "routing.yml")

    def replace(self, old, new):
        text = read(self.path)
        self.assertIn(old, text)
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new, 1))

    def assertError(self, fragment):
        errors = [i.message for i in load_catalog(self.root).errors]
        self.assertTrue(any(fragment in e for e in errors), "erreur « %s » attendue, obtenu : %s" % (fragment, errors[:10]))

    def test_missing_table(self):
        os.remove(self.path)
        self.assertError("table de routage du développement absente")

    def test_unknown_control(self):
        self.replace("controls: [SEC-FILE-001,", "controls: [SEC-FILE-999,")
        self.assertError("contrôle inconnu SEC-FILE-999")

    def test_missing_workflow(self):
        os.remove(os.path.join(self.root, "core", "development", "workflows", "refactoring.md"))
        self.assertError("workflow introuvable")

    def test_sizes_out_of_order(self):
        self.replace("  - id: trivial\n", "  - id: TEMP\n")
        self.replace("  - id: small\n", "  - id: trivial\n")
        self.replace("  - id: TEMP\n", "  - id: small\n")
        self.assertError("tailles attendues")

    def test_undeclared_skill(self):
        self.replace("small: [api-designer, test-engineer]", "small: [api-designer, test-writer]")
        self.assertError("test-writer absente de la liste")

    def test_undeclared_optional_skill(self):
        self.replace("    - skill: test-engineer\n      rule: tests\n", "    - skill: test-writer\n      rule: tests\n")
        self.assertError("optional_skills (small) : skills test-writer absente de la liste")

    def test_duplicate_signal(self):
        self.replace("  - id: multi-tenant\n", "  - id: authentication\n")
        self.assertError("identifiant dupliqué authentication")

    def test_skills_below_minimum_size(self):
        self.replace("    min_size: standard\n    skills:\n      standard: [feature-architect",
                     "    min_size: standard\n    skills:\n      small: [test-engineer]\n      standard: [feature-architect")
        self.assertError("sous la taille minimale")

    def test_technology_with_planned_pack(self):
        self.replace("pack: typescript/angular", "pack: typescript/react")
        self.assertError("n'est pas implémenté")

    def test_missing_angle_file(self):
        os.remove(os.path.join(self.root, "core", "development", "challenges", "design.md"))
        self.assertError("angle de challenge design : fichier introuvable")

    def test_undeclared_angle_file(self):
        with open(os.path.join(self.root, "core", "development", "challenges", "usability.md"), "w") as handle:
            handle.write("# Angle\n")
        self.assertError("angle de challenge absent de la table : core/development/challenges/usability.md")

    def test_unknown_angle(self):
        self.replace("    challenges: [architecture]\n", "    challenges: [scalability]\n")
        self.assertError("angles scalability absente de la liste")

    def test_angle_for_a_trivial_task(self):
        self.replace("    challenges:\n      complex: [tests]\n", "    challenges:\n      trivial: [tests]\n")
        self.assertError("angles de challenge déclarés pour une tâche triviale")

    def test_agent_for_a_trivial_task(self):
        self.replace("  - id: verification-runner\n    min_size: standard\n",
                     "  - id: verification-runner\n    min_size: trivial\n")
        self.assertError("agent verification-runner : jamais proposé pour une tâche triviale")

    def test_duplicate_agent(self):
        self.replace("  - id: verification-runner\n", "  - id: engineering-challenger\n")
        self.assertError("agents : identifiant dupliqué engineering-challenger")

    def test_angles_below_minimum_size(self):
        self.replace("    challenges:\n      small: [security]\n", "    challenges:\n      trivial: [design]\n      small: [security]\n")
        self.assertError("challenges déclarés sous la taille minimale")

    def test_control_with_an_unknown_prefix_is_a_warning(self):
        self.replace("controls: [SEC-FILE-001,", "controls: [XYZ-FILE-001,")
        catalog = load_catalog(self.root)
        self.assertEqual([], [i.message for i in catalog.errors])
        self.assertTrue(any("XYZ-FILE-001" in i.message for i in catalog.warnings))

    def test_subset_of_packs_is_not_an_error(self):
        # Installation avec --packs java/spring-boot : le pack Angular et ses contrôles NG-* sont absents.
        shutil.rmtree(os.path.join(self.root, "technology-packs", "typescript", "angular"))
        catalog = load_catalog(self.root)
        self.assertEqual([], [i.message for i in catalog.errors if "routing" in i.location])
        warnings = " ".join(i.message for i in catalog.warnings if "routing" in i.location)
        self.assertIn("NG-I18N-001", warnings)
        self.assertIn("typescript/angular non installé", warnings)
        result = route(catalog.routing, "feature", "trivial", ["ui-text"])
        self.assertEqual(["CQ-BUILD-001"], [c["id"] for c in result["controls"]])
        result = route(catalog.routing, "feature", "small")
        self.assertEqual(["spring-boot-baseline"], [t["id"] for t in result["technology_skills"]])


if __name__ == "__main__":
    unittest.main()
