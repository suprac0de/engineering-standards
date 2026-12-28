"""Quality gate avec outils simulés : PASS, FAIL, WARNING, NOT_RUN, ERROR, exceptions, masquage, --only, --dry-run."""

import os
import shutil
import time
import unittest

from support import IsolatedTestCase

ALL_TOOLS = ("gitleaks", "semgrep", "trivy", "mvn")


class GateTest(IsolatedTestCase):
    def setUp(self):
        super().setUp()
        self.isolate_path()

    def clean_project(self):
        """Projet Spring sans violation d'architecture (la violation de la démo est retirée de la copie)."""
        root = self.project("java-spring-maven")
        path = os.path.join(root, "src", "main", "java", "com", "example", "shop", "billing", "internal", "InvoiceService.java")
        self.write(path, "package com.example.shop.billing.internal;\n\nimport com.example.shop.orders.api.OrderApi;\n\n"
                         "public class InvoiceService {\n    private OrderApi orders;\n}\n")
        return root

    def gate(self, root, *extra):
        code, out, err = self.engstd("gate", "--project", root, *extra)
        self.assertNotEqual(2, code, err)
        report, directory = self.report_from_output(root, out)
        return code, report, directory

    def check(self, report, check_id):
        return next(c for c in report["checks"] if c["id"] == check_id or c["id"].startswith(check_id + "@"))

    def control(self, report, control_id):
        return next(c for c in report["controls"] if c["id"] == control_id)

    def exceptions_file(self, root, body):
        self.write(os.path.join(root, "engineering-framework", "project", "exceptions.yml"), "schema_version: 1\nexceptions:\n" + body)

    # -- verdicts -------------------------------------------------------------------------------
    def test_all_tools_pass_gives_go(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS)
        code, report, _ = self.gate(root)
        self.assertEqual("GO", report["verdict"]["decision"], report["verdict"])
        self.assertEqual(0, code)
        self.assertEqual("PASS", self.check(report, "core.secrets.gitleaks")["status"])
        self.assertEqual("PASS", self.check(report, "java.maven.verify")["status"])
        self.assertEqual("PASS", self.control(report, "TST-UNIT-001")["status"])
        self.assertEqual("PASS", self.control(report, "MODMONO-BOUND-001")["status"])

    def test_missing_tools_are_not_run_and_give_insufficient_evidence(self):
        root = self.clean_project()
        code, report, _ = self.gate(root)
        self.assertEqual(3, code)
        self.assertEqual("INSUFFICIENT_EVIDENCE", report["verdict"]["decision"])
        gitleaks = self.check(report, "core.secrets.gitleaks")
        self.assertEqual("NOT_RUN", gitleaks["status"])
        self.assertIn("outil introuvable", gitleaks["reason"])
        self.assertEqual("NOT_RUN", self.control(report, "SEC-SECRET-001")["status"])
        self.assertNotIn("PASS", [self.control(report, c)["status"] for c in ("SEC-SECRET-001", "DSO-SCA-001", "CQ-BUILD-001")])

    def test_secret_found_gives_no_go_without_reproducing_the_secret(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS, gitleaks="fail")
        code, report, directory = self.gate(root)
        self.assertEqual(1, code)
        self.assertEqual("NO_GO", report["verdict"]["decision"])
        self.assertEqual("FAIL", self.control(report, "SEC-SECRET-001")["status"])
        finding = next(f for f in report["findings"] if f["tool"] == "gitleaks")
        self.assertEqual(("critical", "config/app.properties", 3), (finding["severity"], finding["location"]["file"], finding["location"]["line"]))
        self.assertNotIn("REDACTED", finding["description"], "ni Secret ni Match ne sont repris")

    def test_findings_below_threshold_give_warning_and_conditions(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS, semgrep="warn", trivy="warn")
        code, report, _ = self.gate(root)
        self.assertEqual("WARNING", self.check(report, "core.sast.semgrep")["status"])
        self.assertEqual("WARNING", self.check(report, "core.deps.trivy")["status"])
        self.assertEqual("GO_WITH_CONDITIONS", report["verdict"]["decision"])
        self.assertEqual(0, code)

    def test_multiple_findings_map_to_primary_control(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS, semgrep="fail")
        code, report, _ = self.gate(root)
        semgrep = self.check(report, "core.sast.semgrep")
        self.assertEqual("FAIL", semgrep["status"])
        self.assertEqual(2, len([f for f in report["findings"] if f["tool"] == "semgrep"]))
        self.assertEqual("FAIL", semgrep["control_statuses"]["DSO-SAST-001"])
        self.assertEqual("WARNING", semgrep["control_statuses"]["SEC-INJ-001"], "rattachement non déterminé : à trier")
        self.assertEqual("NO_GO", report["verdict"]["decision"])

    def test_architecture_violation_blocks_once_per_control(self):
        root = self.project("java-spring-maven")
        self.fake_tools(*ALL_TOOLS)
        code, report, _ = self.gate(root)
        self.assertEqual("NO_GO", report["verdict"]["decision"])
        blocking = report["verdict"]["blocking"]
        self.assertEqual(2, len(blocking), blocking)  # ARC-BOUND-001 et MODMONO-BOUND-001, pas le finding en double
        finding = next(f for f in report["findings"] if f["tool"] == "engstd-fitness")
        self.assertTrue(finding["location"]["file"].endswith("InvoiceService.java"))

    # -- erreurs d'exécution ----------------------------------------------------------------------
    def test_unexpected_exit_code_is_error(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS, trivy="crash")
        _, report, _ = self.gate(root)
        trivy = self.check(report, "core.deps.trivy")
        self.assertEqual("ERROR", trivy["status"])
        self.assertIn("code de sortie inattendu 7", trivy["reason"])

    def test_unreadable_report_is_error_never_pass(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS, semgrep="garbage")
        _, report, _ = self.gate(root)
        self.assertEqual("ERROR", self.check(report, "core.sast.semgrep")["status"])
        self.assertEqual("INSUFFICIENT_EVIDENCE", report["verdict"]["decision"])

    def test_timeout_kills_the_tool(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS, gitleaks="timeout")
        self.write(os.path.join(root, "engineering-framework", "project", "quality-gates.yml"),
                   "schema_version: 1\noverrides:\n  core.secrets.gitleaks:\n    timeout_seconds: 2\n")
        started = time.monotonic()
        _, report, _ = self.gate(root, "--only", "core.secrets.gitleaks")
        self.assertLess(time.monotonic() - started, 40)
        gitleaks = self.check(report, "core.secrets.gitleaks")
        self.assertEqual("ERROR", gitleaks["status"])
        self.assertIn("délai dépassé", gitleaks["reason"])

    def test_tool_too_old_is_not_run(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS, semgrep="old")
        _, report, _ = self.gate(root)
        semgrep = self.check(report, "core.sast.semgrep")
        self.assertEqual("NOT_RUN", semgrep["status"])
        self.assertIn("antérieur au minimum", semgrep["reason"])

    def test_disabled_check_is_not_run_with_justification(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS)
        self.write(os.path.join(root, "engineering-framework", "project", "quality-gates.yml"),
                   "schema_version: 1\ndisabled:\n  - check: core.sbom.trivy\n    justification: SBOM produite par le pipeline de livraison central\n")
        _, report, _ = self.gate(root)
        sbom = self.check(report, "core.sbom.trivy")
        self.assertEqual("NOT_RUN", sbom["status"])
        self.assertIn("pipeline de livraison central", sbom["reason"])

    def test_only_and_dry_run(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS, gitleaks="fail")
        code, out, err = self.engstd("gate", "--project", root, "--only", "core.secrets.*", "--dry-run")
        self.assertEqual(0, code, err)
        self.assertIn("--dry-run", out)
        self.assertIn("Commandes que le gate lancerait (1)", out)
        line = next(l for l in out.splitlines() if l.startswith("  - "))
        self.assertIn("core.secrets.gitleaks", line)
        self.assertIn("detect --source .", line, "la commande complète est affichée")

    def test_dry_run_gives_neither_verdict_nor_report(self):
        root = self.clean_project()
        self.fake_tools("gitleaks", "mvn")
        code, out, err = self.engstd("gate", "--project", root, "--dry-run")
        self.assertEqual(0, code, err)
        for word in ("GO", "INSUFFICIENT_EVIDENCE", "Verdict", "Rapport :", "PASS", "FAIL"):
            self.assertNotIn(word, out.replace("GOOGLE", ""))
        self.assertIn("core.sast.semgrep : outil introuvable (semgrep)", out)
        self.assertIn("java.maven.verify", out)
        self.assertFalse(os.path.exists(os.path.join(root, "audits")), "aucun dossier de rapport créé")

    # -- pack Angular : gestionnaire de paquets ---------------------------------------------------
    def angular_project(self, lockfile="package-lock.json"):
        root = self.project("angular-app")
        os.makedirs(os.path.join(root, "node_modules"))
        if lockfile != "package-lock.json":
            os.remove(os.path.join(root, "package-lock.json"))
            self.write(os.path.join(root, lockfile), "")
        return root

    def test_angular_scripts_run_with_the_detected_package_manager(self):
        for manager, lockfile in (("npm", "package-lock.json"), ("pnpm", "pnpm-lock.yaml"), ("yarn", "yarn.lock")):
            with self.subTest(manager):
                root = self.angular_project(lockfile)
                self.fake_tools(manager)
                _, report, _ = self.gate(root, "--only", "angular.*")
                for check_id in ("angular.lint", "angular.test", "angular.build"):
                    check = self.check(report, check_id)
                    self.assertEqual("PASS", check["status"], check)
                    self.assertEqual(manager, os.path.basename(check["command"][0]).split(".")[0])
                # Seul npm attend « -- » : pnpm le transmettrait au script, qui ignorerait --watch=false.
                expected = ["run", "test", "--", "--watch=false"] if manager == "npm" else ["run", "test", "--watch=false"]
                self.assertEqual(expected, self.check(report, "angular.test")["command"][1:])
                shutil.rmtree(root)

    def test_angular_script_failure_is_fail(self):
        root = self.angular_project()
        self.fake_tools("npm", npm="fail")
        code, report, _ = self.gate(root, "--only", "angular.test")
        self.assertEqual("FAIL", self.check(report, "angular.test")["status"])
        self.assertEqual("NO_GO", report["verdict"]["decision"])
        self.assertEqual(1, code)

    def test_missing_package_manager_is_named(self):
        _, report, _ = self.gate(self.angular_project(), "--only", "angular.lint")
        lint = self.check(report, "angular.lint")
        self.assertEqual(("NOT_RUN", "outil introuvable (npm)"), (lint["status"], lint["reason"]))

    def test_only_without_match_is_a_usage_error(self):
        code, out, err = self.engstd("gate", "--project", self.clean_project(), "--only", "nothing.*")
        self.assertEqual(2, code)

    # -- exceptions -------------------------------------------------------------------------------
    def test_active_exception_turns_block_into_condition_but_never_into_pass(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS, gitleaks="fail")
        self.exceptions_file(root, """  - id: EXC-001
    targets: {control_ids: [SEC-SECRET-001]}
    reason: Clé de test révoquée, retrait de l'historique planifié
    scope: config/app.properties
    compensating_controls: Clé révoquée côté fournisseur
    risk_owner: responsable-produit-démo
    approved_by: référent-sécurité-démo
    approved_at: 2026-11-20
    expires_at: 2026-12-31
    ticket: DEMO-1
""")
        code, report, _ = self.gate(root, "--as-of", "2026-12-04")
        self.assertEqual("FAIL", self.control(report, "SEC-SECRET-001")["status"], "une exception ne change pas le statut")
        self.assertEqual("GO_WITH_CONDITIONS", report["verdict"]["decision"])
        self.assertIn("EXC-001", report["verdict"]["exceptions_used"])
        self.assertTrue(any("EXC-001" in r for r in report["residual_risks"]))

    def test_expired_exception_covers_nothing(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS, gitleaks="fail")
        self.exceptions_file(root, """  - id: EXC-002
    targets: {control_ids: [SEC-SECRET-001]}
    reason: Exception arrivée à échéance
    scope: tout le dépôt
    compensating_controls: aucun
    risk_owner: responsable
    approved_by: approbateur
    approved_at: 2026-09-01
    expires_at: 2026-10-01
    ticket: DEMO-2
""")
        code, report, _ = self.gate(root, "--as-of", "2026-12-04")
        self.assertEqual("NO_GO", report["verdict"]["decision"])
        self.assertEqual("expired", report["exceptions"][0]["state"])
        self.assertEqual("FAIL", self.check(report, "core.exceptions.valid")["status"])

    def test_strict_policy_rejects_exception_on_critical_control(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS, gitleaks="fail")
        self.exceptions_file(root, """  - id: EXC-003
    targets: {control_ids: [SEC-SECRET-001]}
    reason: Demande refusée par la politique stricte
    scope: tout le dépôt
    compensating_controls: aucun
    risk_owner: responsable
    approved_by: approbateur
    approved_at: 2026-12-01
    expires_at: 2026-12-20
    ticket: DEMO-3
""")
        _, report, _ = self.gate(root, "--policy", "strict", "--as-of", "2026-12-04")
        self.assertEqual("invalid", report["exceptions"][0]["state"])
        self.assertTrue(any("n'autorise pas" in p for p in report["exceptions"][0]["problems"]))
        self.assertEqual("NO_GO", report["verdict"]["decision"])

    # -- sécurité des journaux ---------------------------------------------------------------------
    def test_logs_are_redacted(self):
        root = self.clean_project()
        self.fake_tools(*ALL_TOOLS)
        os.environ["SONAR_TOKEN"] = "sqp-ceci-est-un-jeton-simule-1234"
        os.environ["ENGSTD_FAKE_ECHO"] = "SONAR_TOKEN"
        _, report, directory = self.gate(root, "--only", "core.secrets.gitleaks")
        log = os.path.join(root, self.check(report, "core.secrets.gitleaks")["log"])
        with open(log, encoding="utf-8") as handle:
            text = handle.read()
        self.assertNotIn("sqp-ceci-est-un-jeton-simule-1234", text)
        self.assertNotIn("hunter2-simule", text)
        self.assertIn("[MASQUÉ]", text)

    def test_parameter_injection_is_refused(self):
        root = self.clean_project()
        self.write(os.path.join(root, "engineering-framework", "project", "quality-gates.yml"),
                   "schema_version: 1\nparams:\n  dast_target_url: \"--help\"\n")
        code, out, err = self.engstd("gate", "--project", root)
        self.assertEqual(2, code)
        self.assertIn("refusé", err)


class PartialEvidenceTest(unittest.TestCase):
    """Un PASS obtenu sur un composant ne couvre pas un autre composant resté sans preuve (DSO-SCA-001 : npm audit
    du frontend réussi, analyse des dépendances Maven du backend non exécutée)."""

    ENTRY = {"id": "DSO-SCA-001", "applicable": True, "verification_mode": "automated", "domain": "devsecops",
             "severity": "high", "source": "core", "title": "Analyse des dépendances"}

    @staticmethod
    def result(check_id, component, status):
        return {"id": check_id if component is None else "%s@%s" % (check_id, component), "component": component,
                "reason": "raison de %s" % check_id, "control_statuses": {"DSO-SCA-001": status}}

    def evaluate(self, *results, evaluations=()):
        from engstd.evaluate import evaluate_controls
        return evaluate_controls([dict(self.ENTRY)], list(results), list(evaluations), [], "automated")[0]

    def test_pass_on_one_component_with_the_other_not_run_is_not_run(self):
        control = self.evaluate(self.result("angular.npm-audit", "frontend", "PASS"),
                                self.result("java.maven.dependency-check", "backend", "NOT_RUN"),
                                self.result("core.deps.trivy", None, "NOT_RUN"))
        self.assertEqual("NOT_RUN", control["status"])
        self.assertIsNone(control["evidence_quality"])
        self.assertTrue(any("preuve partielle" in n and "backend" in n for n in control["notes"]), control["notes"])
        # La preuve obtenue reste visible.
        self.assertIn("PASS", [e["status"] for e in control["evidence"]])

    def test_each_component_or_the_whole_project_covered_is_pass(self):
        for results in (
                [self.result("angular.npm-audit", "frontend", "PASS"),
                 self.result("java.maven.dependency-check", "backend", "PASS")],
                [self.result("angular.npm-audit", "frontend", "PASS"),
                 self.result("java.maven.dependency-check", "backend", "NOT_RUN"),
                 self.result("core.deps.trivy", None, "PASS")],
                [self.result("angular.npm-audit", "frontend", "PASS"), self.result("core.deps.trivy", None, "NOT_RUN")]):
            with self.subTest(results=[r["id"] for r in results]):
                self.assertEqual("PASS", self.evaluate(*results)["status"])

    def test_a_conclusive_evaluation_covers_the_control(self):
        evaluation = {"control_id": "DSO-SCA-001", "status": "PASS", "evaluator": {"name": "audit", "type": "human"},
                      "justification": "analyse des dépendances du backend menée à part", "evidence": ["rapport"]}
        control = self.evaluate(self.result("angular.npm-audit", "frontend", "PASS"),
                                self.result("java.maven.dependency-check", "backend", "NOT_RUN"),
                                evaluations=[evaluation])
        self.assertEqual("PASS", control["status"])

    def test_failure_and_warning_are_kept(self):
        fail = self.evaluate(self.result("angular.npm-audit", "frontend", "FAIL"),
                             self.result("java.maven.dependency-check", "backend", "NOT_RUN"))
        self.assertEqual("FAIL", fail["status"])
        warning = self.evaluate(self.result("angular.npm-audit", "frontend", "WARNING"),
                                self.result("java.maven.dependency-check", "backend", "ERROR"))
        self.assertEqual("WARNING", warning["status"])
        self.assertTrue(any("preuve partielle" in n for n in warning["notes"]))


if __name__ == "__main__":
    unittest.main()
