"""Fitness functions, codes retour de la CLI, masquage des secrets."""

import os
import unittest

from support import IsolatedTestCase

from engstd import ENGINE_VERSION
from engstd.cli import build_parser
from engstd.fitness import FitnessConfigError, run_fitness
from engstd.redact import Redactor


class FitnessTest(IsolatedTestCase):
    def config(self, modules, rules, **extra):
        data = {"schema_version": 1, "modules": modules, "rules": rules}
        data.update(extra)
        return data

    def test_typescript_relative_and_alias_imports(self):
        root = self.empty_project()
        self.write(os.path.join(root, "src/app/core/api.ts"), "import { Order } from '@app/features/orders/order';\nexport class Api {}\n")
        self.write(os.path.join(root, "src/app/features/orders/order.ts"), "import { Api } from '../../core/api';\nexport interface Order {}\n")
        config = self.config(
            [{"name": "core", "paths": ["src/app/core"]}, {"name": "features", "paths": ["src/app/features"]}],
            [{"id": "core-no-features", "type": "forbidden", "from": ["core"], "to": ["features"]},
             {"id": "no-cycles", "type": "no_cycles"}],
            source_roots=["src"], aliases={"@app/": "src/app/"})
        outcome = run_fitness(root, config)
        rules = sorted(v["rule_id"] for v in outcome["violations"])
        self.assertEqual(["core-no-features", "no-cycles"], rules)
        forbidden = next(v for v in outcome["violations"] if v["rule_id"] == "core-no-features")
        self.assertEqual(("src/app/core/api.ts", 1, "ARC-BOUND-001"), (forbidden["file"], forbidden["line"], forbidden["control"]))
        cycle = next(v for v in outcome["violations"] if v["rule_id"] == "no-cycles")
        self.assertEqual("ARC-DEP-001", cycle["control"])

    def test_naming_and_allowed_only(self):
        root = self.empty_project()
        self.write(os.path.join(root, "src/a/Bad_Name.ts"), "import x from '../b/ok';\n")
        self.write(os.path.join(root, "src/b/ok.ts"), "export default 1;\n")
        config = self.config(
            [{"name": "a", "paths": ["src/a"]}, {"name": "b", "paths": ["src/b"]}],
            [{"id": "kebab", "type": "naming", "module": ["*"], "pattern": "^[a-z0-9-]+\\.ts$"},
             {"id": "a-isolated", "type": "allowed_only", "from": ["a"], "to": []}],
            source_roots=["src"])
        outcome = run_fitness(root, config)
        self.assertEqual({"kebab", "a-isolated"}, set(v["rule_id"] for v in outcome["violations"]))

    def test_unknown_module_in_rule_is_a_configuration_error(self):
        config = self.config([{"name": "a", "paths": ["src"]}], [{"id": "r", "type": "forbidden", "from": ["a"], "to": ["typo"]}])
        with self.assertRaises(FitnessConfigError):
            run_fitness(self.empty_project(), config)

    def test_fitness_command(self):
        root = self.project("java-spring-maven")
        code, out, err = self.engstd("fitness", "--project", root)
        self.assertEqual(1, code, err)
        self.assertIn("InvoiceService.java:4", out)


class CliTest(IsolatedTestCase):
    def test_validate_and_version(self):
        self.assertEqual(0, self.engstd("validate")[0])
        code, out, err = self.engstd("version")
        self.assertEqual(0, code)
        self.assertIn("engstd " + ENGINE_VERSION, out)

    def test_common_options_before_or_after_the_command(self):
        root = self.project("angular-app")
        for arguments in (("--project", root, "detect", "--json"), ("detect", "--project", root, "--json")):
            with self.subTest(arguments=arguments):
                code, out, err = self.engstd(*arguments)
                self.assertEqual(0, code, err)
                self.assertIn('"typescript/angular"', out)

    def test_common_options_given_before_the_command_are_kept(self):
        values = ["--project", "P", "--framework", "F", "--lang", "en"]
        for arguments in (values + ["detect"], ["detect"] + values, values[:2] + ["detect"] + values[2:]):
            with self.subTest(arguments=arguments):
                args = build_parser().parse_args(arguments)
                self.assertEqual(("P", "F", "en"), (args.project, args.framework, args.lang))
        args = build_parser().parse_args(["detect"])
        self.assertEqual((None, None, None), (args.project, args.framework, args.lang))
        # Donnée des deux côtés, l'option la plus proche de la commande l'emporte.
        self.assertEqual("B", build_parser().parse_args(["--project", "A", "detect", "--project", "B"]).project)

    def test_unknown_policy_is_a_configuration_error(self):
        code, out, err = self.engstd("controls", "--project", self.project("angular-app"))
        self.assertEqual(0, code)
        code, out, err = self.engstd("gate", "--project", self.project("unknown-stack"), "--policy", "laxiste")
        self.assertEqual(2, code)
        self.assertIn("politique inconnue", err)

    def test_invalid_input_file_is_a_configuration_error(self):
        root = self.project("angular-app")
        path = os.path.join(self.tmp, "evaluations.yml")
        self.write(path, "schema_version: 1\nevaluations: []\n")
        code, out, err = self.engstd("report", "--project", root, "--kind", "code-review", "--evaluations", path)
        self.assertEqual(2, code)
        self.assertIn("evaluator", err)

    def test_missing_project_folder(self):
        code, out, err = self.engstd("detect", "--project", os.path.join(self.tmp, "absent"))
        self.assertEqual(2, code)

    def test_unknown_stack_gate_reports_limitation(self):
        self.isolate_path()
        root = self.project("unknown-stack")
        code, out, err = self.engstd("gate", "--project", root)
        report, _ = self.report_from_output(root, out)
        self.assertIn("aucune technologie reconnue : seuls les contrôles du Core sont évalués", report["limitations"])
        # Aucune CI : DSO-CI-001 (high) échoue, ce qui bloque sous la politique par défaut.
        self.assertEqual("NO_GO", report["verdict"]["decision"])
        self.assertTrue(any(b.startswith("DSO-CI-001") for b in report["verdict"]["blocking"]))
        self.assertEqual(1, code)


class RedactionTest(unittest.TestCase):
    def test_patterns(self):
        redact = Redactor(environ={"MY_API_TOKEN": "tok-1234567890abcdef"})
        cases = {
            "password=hunter2": "hunter2",
            '"client_secret": "abc123def"': "abc123def",
            "Authorization: Bearer abcdefghijklmnop": "abcdefghijklmnop",
            "https://user:s3cret@example.org/repo": "s3cret",
            "-Dsonar.token=sqp_xyz": "sqp_xyz",
            "valeur tok-1234567890abcdef ici": "tok-1234567890abcdef",
            "-----BEGIN RSA PRIVATE KEY-----\nMIIB\n-----END RSA PRIVATE KEY-----": "MIIB",
            "AKIAABCDEFGHIJKLMNOP": "AKIAABCDEFGHIJKLMNOP",
        }
        for text, secret in cases.items():
            self.assertNotIn(secret, redact(text), text)

    def test_french_prose_is_left_alone(self):
        redact = Redactor(environ={})
        text = "Gestion des secrets : non bloquant ; core.secrets.gitleaks : outil introuvable"
        self.assertEqual(text, redact(text))


if __name__ == "__main__":
    unittest.main()
