"""Rapports d'audit : évaluations, findings, verdicts, validations humaines, maturité, formats JSON/Markdown/SARIF."""

import json
import os
import unittest

from support import FRAMEWORK_ROOT, IsolatedTestCase

from engstd.catalog import load_catalog
from engstd.report import validate_report

CATALOG = load_catalog(FRAMEWORK_ROOT)

EVALUATIONS_HEADER = "schema_version: 1\nevaluator: {type: agent, name: auditeur-test}\nevaluations:\n"
FINDINGS_HEADER = "schema_version: 1\nfindings:\n"


def finding(identifier, control, severity="high", confidence="high", status="OPEN", extra=""):
    return """  - id: %s
    control_id: %s
    title: Constat de test %s
    domain: security
    severity: %s
    confidence: %s
    location: {file: src/main/java/com/example/shop/orders/api/OrderApi.java, line: 4}
    description: Description factuelle du constat
    impact: Impact décrit pour le test
    evidence: [lecture de OrderApi.java ligne 4]
    recommendation: Corriger selon le contrôle
    status: %s
    source: agent
    created_at: 2026-12-04
%s""" % (identifier, control, identifier, severity, confidence, status, extra)


class AuditReportTest(IsolatedTestCase):
    def setUp(self):
        super().setUp()
        self.isolate_path()
        self.root = self.project("java-spring-maven")

    def files(self, evaluations="", findings=""):
        args = []
        if evaluations:
            path = os.path.join(self.tmp, "evaluations.yml")
            self.write(path, EVALUATIONS_HEADER + evaluations)
            args += ["--evaluations", path]
        if findings:
            path = os.path.join(self.tmp, "findings.yml")
            self.write(path, FINDINGS_HEADER + findings)
            args += ["--findings", path]
        return args

    def run_report(self, kind, *args):
        code, out, err = self.engstd("report", "--project", self.root, "--kind", kind, *args)
        self.assertNotEqual(2, code, err)
        report, directory = self.report_from_output(self.root, out)
        return code, report, directory

    def test_failed_evaluation_of_blocking_control_is_no_go(self):
        evaluations = """  - control_id: SEC-AUTHZ-002
    status: FAIL
    evidence: [{type: file, ref: "src/main/java/com/example/shop/orders/api/OrderApi.java:4"}]
    justification: Aucune vérification de propriétaire sur la lecture d'une commande
"""
        code, report, _ = self.run_report("security-audit", *self.files(evaluations=evaluations))
        self.assertEqual(1, code)
        self.assertEqual("NO_GO", report["verdict"]["decision"])
        control = next(c for c in report["controls"] if c["id"] == "SEC-AUTHZ-002")
        self.assertEqual(("FAIL", "moderate"), (control["status"], control["evidence_quality"]))

    def verdict_when_not_passing(self, control_id, policy, kind, status=None):
        """Verdict d'un audit dont tous les contrôles sont PASS, sauf `control_id` : sans évaluation, ou à `status`."""
        line = '  - {control_id: %s, status: %s, evidence: [{type: file, ref: pom.xml}], justification: preuve de test}\n'
        _, report, _ = self.run_report(kind, "--policy", policy)
        passed = [c["id"] for c in report["controls"] if c["in_scope"] and c["id"] != control_id]
        evaluations = "".join(line % (cid, "PASS") for cid in passed)
        if status:
            evaluations += line % (control_id, status)
        _, report, _ = self.run_report(kind, "--policy", policy, *self.files(evaluations=evaluations))
        control = next(c for c in report["controls"] if c["id"] == control_id)
        self.assertEqual((True, status or "NOT_RUN"), (control["in_scope"], control["status"]))
        return report["verdict"]["decision"]

    def test_effect_of_the_2_1_controls_on_verdicts(self):
        # Effet annoncé dans CHANGELOG.md (« Effet sur les verdicts » de la 2.1.0).
        expected = [
            ("TST-ACCEPT-001", "default", "testing-audit", None, "GO"),
            ("TST-ACCEPT-001", "default", "testing-audit", "FAIL", "GO_WITH_CONDITIONS"),
            ("TST-ACCEPT-001", "strict", "testing-audit", None, "INSUFFICIENT_EVIDENCE"),
            ("TST-ACCEPT-001", "strict", "testing-audit", "FAIL", "NO_GO"),
            ("MNT-COMMIT-001", "strict", "full-audit", None, "GO"),
            ("MNT-COMMIT-001", "strict", "full-audit", "FAIL", "GO_WITH_CONDITIONS"),
        ]
        for control_id, policy, kind, status, decision in expected:
            with self.subTest(control=control_id, policy=policy, status=status):
                self.assertEqual(decision, self.verdict_when_not_passing(control_id, policy, kind, status))

    def test_2_1_controls_are_outside_the_quality_gate(self):
        code, out, err = self.engstd("gate", "--project", self.root, "--policy", "strict")
        report, _ = self.report_from_output(self.root, out)
        scope = set(c["id"] for c in report["controls"] if c["in_scope"])
        self.assertTrue(scope)
        self.assertFalse(scope & {"TST-ACCEPT-001", "MNT-COMMIT-001"})

    def test_full_scope_without_evidence_is_insufficient(self):
        code, report, _ = self.run_report("security-audit")
        self.assertEqual(3, code)
        self.assertEqual("INSUFFICIENT_EVIDENCE", report["verdict"]["decision"])
        self.assertTrue(any("SEC-AUTHZ-001" in m for m in report["verdict"]["missing_evidence"]))

    def test_low_confidence_finding_is_a_hypothesis_not_a_block(self):
        findings = finding("F-001", "SEC-AUTHZ-001", severity="critical", confidence="low")
        _, report, _ = self.run_report("code-review", *self.files(findings=findings))
        self.assertFalse(any("F-001" in b for b in report["verdict"]["blocking"]))
        self.assertTrue(any("F-001" in c and "hypothèse" in c for c in report["verdict"]["conditions"]))

    def test_confirmed_finding_blocks_and_false_positive_needs_justification(self):
        findings = finding("F-002", "SEC-AUTHZ-002") + finding("F-003", "SEC-INJ-001", status="FALSE_POSITIVE")
        _, report, directory = self.run_report("security-audit", *self.files(findings=findings))
        self.assertTrue(any("F-002" in b for b in report["verdict"]["blocking"]))
        self.assertTrue(any("F-003" in c and "sans justification" in c for c in report["verdict"]["conditions"]))
        with open(os.path.join(directory, "report.sarif"), encoding="utf-8") as handle:
            sarif = json.load(handle)
        results = sarif["runs"][0]["results"]
        self.assertEqual(2, len(results))
        suppressed = [r for r in results if r.get("suppressions")]
        self.assertEqual(["F-003"], [r["properties"]["engstd-id"] for r in suppressed])
        self.assertEqual("SEC-AUTHZ-002", next(r for r in results if not r.get("suppressions"))["ruleId"])
        self.assertEqual("2.1.0", sarif["version"])

    def test_domain_audit_is_scoped_but_never_drops_supplied_evidence(self):
        evaluations = """  - control_id: PERF-DB-001
    status: FAIL
    evidence: [{type: file, ref: "src/main/java/com/example/shop/orders/OrderService.java:12"}]
    justification: Requête sans pagination sur une table non bornée
"""
        _, report, _ = self.run_report("security-audit", *self.files(evaluations=evaluations))
        in_scope = [c for c in report["controls"] if c["in_scope"]]
        self.assertTrue(all(c["domain"] in ("security", "devsecops") or c["id"] == "PERF-DB-001" for c in in_scope))
        self.assertIn("PERF-DB-001", [c["id"] for c in in_scope])
        self.assertFalse([c for c in in_scope if c["id"] == "PERF-SLO-001"])
        self.assertTrue(any("hors du périmètre" in item for item in report["limitations"]))

        _, report, _ = self.run_report("architecture-review")
        in_scope = set(c["id"] for c in report["controls"] if c["in_scope"])
        self.assertIn("MODMONO-DATA-001", in_scope)
        self.assertNotIn("SEC-AUTHZ-001", in_scope)

    def test_change_review_covers_only_examined_controls(self):
        code, report, _ = self.run_report("code-review")
        self.assertEqual(3, code)
        self.assertEqual([], [c for c in report["controls"] if c["in_scope"]])
        self.assertEqual("evidence", report["scope"]["evaluation_scope"])
        evaluations = """  - control_id: CQ-ERR-001
    status: PASS
    evidence: [{type: file, ref: "src/main/java/com/example/shop/orders/OrderService.java"}]
    justification: Erreurs propagées vers le gestionnaire global
"""
        code, report, _ = self.run_report("code-review", *self.files(evaluations=evaluations))
        self.assertEqual(["CQ-ERR-001"], [c["id"] for c in report["controls"] if c["in_scope"]])
        self.assertEqual("GO", report["verdict"]["decision"])
        self.assertTrue(any("revue limitée au changement" in item for item in report["limitations"]))

    def test_explicit_focus_is_validated(self):
        _, report, _ = self.run_report("full-audit", "--control", "SEC-AUTHZ-*", "--domain", "testing")
        in_scope = set(c["id"] for c in report["controls"] if c["in_scope"])
        self.assertTrue(in_scope and all(i.startswith("SEC-AUTHZ-") for i in in_scope))
        code, out, err = self.engstd("report", "--project", self.root, "--kind", "full-audit", "--domain", "inconnu")
        self.assertEqual(2, code)
        code, out, err = self.engstd("report", "--project", self.root, "--kind", "full-audit", "--control", "XYZ-*")
        self.assertEqual(2, code)

    def test_release_readiness_requires_a_human_approval(self):
        _, report, _ = self.run_report("release-readiness")
        self.assertTrue(any("validation humaine" in c for c in report["verdict"]["conditions"]))
        self.write(os.path.join(self.root, "engineering-framework", "project", "approvals.yml"),
                   "schema_version: 1\napprovals:\n  - role: release_approver\n    name: responsable-release-démo\n"
                   "    date: 2026-12-04\n    decision: rejected\n    scope: version 1.4.0\n")
        _, report, _ = self.run_report("release-readiness")
        self.assertEqual("NO_GO", report["verdict"]["decision"])

    def test_report_files_and_schema(self):
        _, report, directory = self.run_report("full-audit", "--maturity")
        self.assertEqual([], validate_report(report, FRAMEWORK_ROOT))
        for name in ("report.json", "report.md", "report.sarif"):
            self.assertTrue(os.path.isfile(os.path.join(directory, name)), name)
        with open(os.path.join(directory, "report.md"), encoding="utf-8") as handle:
            markdown = handle.read()
        for heading in ("## Verdict", "## Synthèse", "### Éléments bloquants", "## Contrôles", "## Limites", "## Maturité"):
            self.assertIn(heading, markdown)
        self.assertIn("ni une certification", markdown)
        try:
            import jsonschema
        except ImportError:
            return
        with open(os.path.join(FRAMEWORK_ROOT, "core", "schemas", "report.schema.json"), encoding="utf-8") as handle:
            schema = json.load(handle)
        errors = [e.message for e in jsonschema.Draft202012Validator(schema).iter_errors(report)
                  if e.validator != "format"]
        self.assertEqual([], errors)

    def test_english_rendering(self):
        code, out, err = self.engstd("report", "--project", self.root, "--kind", "code-review", "--lang", "en")
        report, directory = self.report_from_output(self.root, out)
        with open(os.path.join(directory, "report.md"), encoding="utf-8") as handle:
            self.assertIn("### Blocking items", handle.read())

    def test_render_refuses_to_overwrite(self):
        _, report, directory = self.run_report("code-review")
        target = os.path.join(self.tmp, "rendu.md")
        self.assertEqual(0, self.engstd("render", os.path.join(directory, "report.json"), "--output", target)[0])
        code, out, err = self.engstd("render", os.path.join(directory, "report.json"), "--output", target)
        self.assertEqual(2, code)
        self.assertEqual(0, self.engstd("render", os.path.join(directory, "report.json"), "--output", target, "--force")[0])

    def test_reports_are_never_overwritten(self):
        _, _, first = self.run_report("code-review")
        _, _, second = self.run_report("code-review")
        self.assertNotEqual(first, second)
        self.assertTrue(os.path.isdir(first) and os.path.isdir(second))

    def test_gate_result_can_be_reused_by_an_audit(self):
        self.fake_tools("gitleaks", "semgrep", "trivy", "mvn", gitleaks="fail")
        code, out, err = self.engstd("gate", "--project", self.root, "--only", "core.secrets.*")
        gate_report, gate_dir = self.report_from_output(self.root, out)
        code, report, _ = self.run_report("security-audit", "--gate-result", os.path.join(gate_dir, "report.json"))
        self.assertEqual("FAIL", next(c for c in report["controls"] if c["id"] == "SEC-SECRET-001")["status"])
        self.assertTrue(any(f["tool"] == "gitleaks" for f in report["findings"] if f.get("tool")))


class MaturityTest(IsolatedTestCase):
    def setUp(self):
        super().setUp()
        self.isolate_path()
        self.root = self.project("java-spring-maven")

    def test_unverified_critical_control_caps_the_score(self):
        from engstd.session import Session
        session = Session(project=self.root)
        applicable = [e for e in session.selection if e["applicable"]]
        lines = []
        for entry in applicable:
            if entry["id"] == "SEC-SECRET-001":
                continue  # critique, laissé NOT_RUN
            lines.append("  - control_id: %s\n    status: PASS\n    evidence: [{type: document, ref: preuve-test}]\n"
                         "    evidence_quality: strong\n" % entry["id"])
        path = os.path.join(self.tmp, "evaluations.yml")
        self.write(path, EVALUATIONS_HEADER + "".join(lines))
        code, out, err = self.engstd("assess", "--project", self.root, "--evaluations", path)
        report, _ = self.report_from_output(self.root, out)
        maturity = report["maturity"]
        self.assertGreater(maturity["global"]["raw_score"], 95)
        self.assertLessEqual(maturity["global"]["score"], 60, "un contrôle critique non vérifié plafonne le score")
        self.assertTrue(any(c["control"] == "SEC-SECRET-001" for c in maturity["caps_applied"]))
        self.assertIn("certification", maturity["disclaimer"])
        self.assertEqual("INSUFFICIENT_EVIDENCE", report["verdict"]["decision"])

    def test_low_coverage_gives_no_level(self):
        code, out, err = self.engstd("assess", "--project", self.root)
        report, _ = self.report_from_output(self.root, out)
        self.assertIsNone(report["maturity"]["global"]["level"])
        self.assertEqual("preuves insuffisantes", report["maturity"]["global"]["label"])


if __name__ == "__main__":
    unittest.main()
