"""Profil (formats 1.x et 2), calcul du risque et sélection explicable des contrôles."""

import os
import unittest

from support import IsolatedTestCase

from engstd.facts import UNKNOWN
from engstd.profile import Profile
from engstd.session import Session

V2_LOW_RISK = """profile_version: 2
project:
  name: "outil-interne"
  application_type: "internal-tool"
  business_criticality: "low"
  data_classification: "internal"
  network_exposure: "internal"
  availability_target: "best-effort"
  multi_tenant: false
  regulated_or_contractual_requirements: []
  features: []
architecture:
  style: "monolith"
ownership:
  technical_owner: "a"
  security_approver: "b"
  release_approver: "c"
"""


class ProfileTest(IsolatedTestCase):
    def test_v2_profile_facts(self):
        root = self.project("java-spring-maven")
        profile = Profile(os.path.join(root, "engineering-framework", "project", "project-profile.yml"))
        self.assertEqual(2, profile.version)
        self.assertEqual("confidential", profile.fact("project.data_classification"))
        self.assertIs(False, profile.fact("project.multi_tenant"))
        self.assertEqual([], profile.missing_required())

    def test_replace_me_is_unknown_never_a_value(self):
        root = self.empty_project()
        path = os.path.join(root, "p.yml")
        self.write(path, 'profile_version: 2\nproject:\n  business_criticality: "REPLACE_ME"\n  features: "REPLACE_ME"\n')
        profile = Profile(path)
        self.assertIs(UNKNOWN, profile.fact("project.business_criticality"))
        self.assertIs(UNKNOWN, profile.fact("project.features"))

    def test_invalid_value_is_reported(self):
        root = self.empty_project()
        path = os.path.join(root, "p.yml")
        self.write(path, 'profile_version: 2\nproject:\n  data_classification: "secret-ish"\n')
        profile = Profile(path)
        self.assertIs(UNKNOWN, profile.fact("project.data_classification"))
        self.assertTrue(any(level == "error" and "data_classification" in m for level, m in profile.issues))

    def test_v1_profile_is_read_without_modification(self):
        root = self.project("multi-stack")
        path = os.path.join(root, "engineering-framework", "project", "project-profile.yml")
        with open(path, encoding="utf-8") as handle:
            before = handle.read()
        profile = Profile(path)
        self.assertEqual(1, profile.version)
        self.assertEqual("internet", profile.fact("project.network_exposure"))
        self.assertIs(UNKNOWN, profile.fact("architecture.style"), "layered n'est pas un style de déploiement")
        self.assertEqual("layered", profile.fact("architecture.internal_structure"))
        self.assertTrue(any("modèle 1.x par défaut" in note for note in profile.notes))
        with open(path, encoding="utf-8") as handle:
            self.assertEqual(before, handle.read())

    def test_profile_migrate_writes_a_new_file_only(self):
        root = self.project("multi-stack")
        target = os.path.join(self.tmp, "profil-v2.yml")
        code, out, err = self.engstd("profile", "migrate", "--project", root, "--output", target)
        self.assertEqual(0, code, err)
        migrated = Profile(target)
        self.assertEqual(2, migrated.version)
        self.assertEqual("multi-stack-demo", migrated.name)
        code, out, err = self.engstd("profile", "migrate", "--project", root, "--output", target)
        self.assertEqual(2, code, "écrasement refusé sans --force")
        self.assertIn("existe déjà", err)

    def test_profile_check_exit_codes(self):
        self.assertEqual(0, self.engstd("profile", "check", "--project", self.project("java-spring-maven"))[0])
        self.assertEqual(1, self.engstd("profile", "check", "--project", self.project("multi-stack"))[0])


class RiskAndSelectionTest(IsolatedTestCase):
    def session(self, root, **kwargs):
        return Session(project=root, **kwargs)

    def entry(self, session, control_id):
        return next(e for e in session.selection if e["id"] == control_id)

    def test_risk_is_explained(self):
        session = self.session(self.project("java-spring-maven"))
        self.assertEqual("high", session.risk["tier"])
        self.assertTrue(any("Classification des données = confidential → high" == r for r in session.risk["reasons"]))
        self.assertEqual("default", session.policy["id"])
        self.assertEqual("niveau de risque high", session.policy_source)

    def test_unknown_profile_is_treated_conservatively(self):
        session = self.session(self.project("unknown-stack"))
        self.assertEqual("high", session.risk["tier"])
        self.assertTrue(session.risk["assumptions"])
        upload = self.entry(session, "SEC-FILE-001")
        self.assertTrue(upload["applicable"], "fonctionnalités inconnues : contrôle conditionnel retenu")
        self.assertTrue(upload["assumptions"])

    def test_low_risk_profile_selects_internal_policy_and_skips_risk_based_controls(self):
        root = self.project("java-spring-maven")
        self.write(os.path.join(root, "engineering-framework", "project", "project-profile.yml"), V2_LOW_RISK)
        session = self.session(root)
        self.assertEqual("low", session.risk["tier"])
        self.assertEqual("internal", session.policy["id"])
        runbook = self.entry(session, "OBS-RUNBOOK-001")
        self.assertFalse(runbook["applicable"])
        self.assertIn("niveau de risque low", runbook["justification"])
        self.assertFalse(self.entry(session, "SEC-FILE-001")["applicable"], "features: [] → contrôle conditionnel écarté")

    def test_escalation_to_critical_selects_strict(self):
        root = self.project("java-spring-maven")
        path = os.path.join(root, "engineering-framework", "project", "project-profile.yml")
        with open(path, encoding="utf-8") as handle:
            text = handle.read().replace('data_classification: "confidential"', 'data_classification: "restricted"')
        self.write(path, text)
        session = self.session(root)
        self.assertEqual("critical", session.risk["tier"])
        self.assertEqual("strict", session.policy["id"])

    def test_architecture_profile_and_pack_selection(self):
        session = self.session(self.project("java-spring-maven"))
        self.assertTrue(self.entry(session, "MODMONO-BOUND-001")["applicable"])
        self.assertFalse(self.entry(session, "MSVC-AUTH-001")["applicable"])
        self.assertTrue(self.entry(session, "SPRING-SEC-001")["applicable"])
        self.assertFalse(self.entry(session, "NG-SEC-001")["applicable"])
        self.assertIn("pack typescript/angular non détecté", self.entry(session, "NG-SEC-001")["justification"])

    def test_forced_not_applicable_is_justified(self):
        session = self.session(self.project("java-spring-maven"))
        entry = self.entry(session, "SEC-AUTHN-002")
        self.assertFalse(entry["applicable"])
        self.assertEqual("not_applicable", entry["forced"])
        self.assertIn("fournisseur d'identité", entry["justification"])

    def test_unknown_style_adds_no_profile_control(self):
        session = self.session(self.project("multi-stack"))
        profile_controls = [e for e in session.selection if e["source"].startswith("profile:") and e["applicable"]]
        self.assertEqual([], profile_controls)
        self.assertTrue(any("architecture.style non renseigné" in w for w in session.selection_warnings))

    def test_detected_feature_is_added_to_declared_features(self):
        root = self.project("java-spring-maven")
        self.write(os.path.join(root, "Dockerfile"), "FROM scratch\n")
        session = self.session(root)
        self.assertTrue(self.entry(session, "DSO-CONTAINER-001")["applicable"])
        self.assertTrue(any("containers" in w and "détectée" in w for w in session.selection_warnings))

    def test_controls_command_explains(self):
        code, out, err = self.engstd("controls", "--project", self.project("java-spring-maven"), "--explain", "--domain", "architecture")
        self.assertEqual(0, code, err)
        self.assertIn("pourquoi :", out)
        self.assertIn("MODMONO-BOUND-001", out)


if __name__ == "__main__":
    unittest.main()
