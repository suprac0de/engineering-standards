"""Catalogue : validité du catalogue livré et détection des erreurs par mutation d'une copie isolée."""

import glob
import os
import re
import shutil
import unittest

from support import FRAMEWORK_ROOT, IsolatedTestCase

from engstd.catalog import load_catalog
from engstd.yamlio import load_yaml


class ShippedCatalogTest(unittest.TestCase):
    def test_catalog_has_no_error_and_no_warning(self):
        catalog = load_catalog(FRAMEWORK_ROOT)
        self.assertEqual([], [tuple(i) for i in catalog.issues])
        self.assertGreaterEqual(len(catalog.controls), 140)

    def test_every_control_has_the_required_fields(self):
        catalog = load_catalog(FRAMEWORK_ROOT)
        required = ("id", "title", "description", "domain", "severity", "applicability", "requirement",
                    "verification", "references", "remediation", "status")
        for control in catalog.controls.values():
            for field in required:
                self.assertIn(field, control, "%s sans %s" % (control["id"], field))
            self.assertRegex(control["id"], r"^[A-Z][A-Z0-9]*(-[A-Z0-9]+)*-[0-9]{3}$")

    def test_planned_packs_claim_nothing(self):
        catalog = load_catalog(FRAMEWORK_ROOT)
        planned = [p for p in catalog.packs.values() if p["status"] == "planned"]
        self.assertEqual({"python/django", "dart/flutter", "typescript/react", "javascript/nodejs"}, set(p["id"] for p in planned))
        for pack in planned:
            self.assertFalse(pack.get("controls_files"))
            self.assertFalse(pack.get("checks_files"))
            self.assertFalse([c for c in catalog.controls.values() if c["_source"] == "pack:" + pack["id"]])

    def test_profile_template_copy_is_in_sync(self):
        with open(os.path.join(FRAMEWORK_ROOT, "project", "project-profile.yml"), encoding="utf-8") as a, \
                open(os.path.join(FRAMEWORK_ROOT, "core", "templates", "project-profile.yml"), encoding="utf-8") as b:
            self.assertEqual(a.read(), b.read(), "project/project-profile.yml et core/templates/project-profile.yml divergent")

    def test_template_examples_are_valid_and_reference_existing_ids(self):
        from engstd.projectfiles import load_validated
        catalog = load_catalog(FRAMEWORK_ROOT)
        templates = os.path.join(FRAMEWORK_ROOT, "core", "templates")
        examples = {"findings.example.yml": "finding.schema.json", "evaluations.example.yml": "evaluations.schema.json",
                    "exceptions.example.yml": "exceptions.schema.json", "approvals.example.yml": "approvals.schema.json",
                    "quality-gates.example.yml": "project-quality-gates.schema.json"}
        for name, schema in examples.items():
            data = load_validated(os.path.join(templates, name), FRAMEWORK_ROOT, schema)
            text = repr(data)
            for control_id in re.findall(r"'([A-Z]+(?:-[A-Z0-9]+)+-[0-9]{3})'", text):
                if not re.match(r"^(EXC|SEC-20)", control_id):
                    self.assertIn(control_id, catalog.controls, "%s cite %s" % (name, control_id))
        gates = load_yaml(os.path.join(templates, "quality-gates.example.yml"))
        for entry in gates.get("disabled", []):
            self.assertIn(entry["check"], catalog.checks)
        for check_id in gates.get("overrides", {}):
            self.assertIn(check_id, catalog.checks)

    def test_legacy_paths_are_redirection_stubs_to_existing_files(self):
        legacy = ["policies/security-policy.md", "policies/quality-policy.md", "standards/README.md",
                  "standards/source-register.md", "templates/adr.md", "templates/audit-report.md", "templates/finding.md",
                  "audits/code-review.md", "audits/security-audit.md", "audits/release-audit.md",
                  "audits/change-risk-matrix.md", "quality-gates/pipeline-policy.md", "quality-gates/commands.example.md",
                  "checklists/production.md", "checklists/backend.md", "checklists/frontend.md",
                  "backend-spring/README.md", "frontend-angular/README.md", "architecture/decision-guide.md"]
        for relative in legacy:
            path = os.path.join(FRAMEWORK_ROOT, relative)
            self.assertTrue(os.path.isfile(path), "chemin 1.x supprimé : %s" % relative)
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("redirection", text.lower(), relative)
            target = re.search(r"\]\(([^)]+)\)", text).group(1)
            self.assertTrue(os.path.exists(os.path.normpath(os.path.join(os.path.dirname(path), target))),
                            "%s pointe vers %s, introuvable" % (relative, target))


class MutatedCatalogTest(IsolatedTestCase):
    """Chaque test altère une copie du framework et vérifie que l'erreur est détectée."""

    def setUp(self):
        super().setUp()
        self.root = os.path.join(self.tmp, "engineering-framework")
        for name in ("core", "technology-packs", "architecture-profiles"):
            shutil.copytree(os.path.join(FRAMEWORK_ROOT, name), os.path.join(self.root, name))

    def replace(self, relative, old, new, count=1):
        path = os.path.join(self.root, relative)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn(old, text, "motif absent de %s" % relative)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new, count))

    def errors(self):
        return [i.message for i in load_catalog(self.root).errors]

    def assertError(self, fragment):
        errors = self.errors()
        self.assertTrue(any(fragment in e for e in errors), "erreur « %s » attendue, obtenu : %s" % (fragment, errors[:10]))

    def test_duplicate_id(self):
        self.replace("core/controls/architecture/controls.yml", "id: ARC-DEP-001", "id: ARC-BOUND-001")
        self.assertError("identifiant dupliqué")

    def test_missing_field(self):
        path = "core/controls/architecture/controls.yml"
        with open(os.path.join(self.root, path), encoding="utf-8") as handle:
            text = handle.read()
        first_remediation = re.search(r"\n    remediation:[^\n]*", text).group(0)
        self.replace(path, first_remediation, "")
        self.assertError("champ obligatoire manquant « remediation »")

    def test_bad_reference(self):
        self.replace("technology-packs/typescript/angular/controls/controls.yml", "id: V3.2.2}", "id: V99.9.9}")
        self.assertError("absente de la liste officielle")

    def test_unknown_reference_source(self):
        self.replace("technology-packs/typescript/angular/controls/controls.yml", "{source: CWE, id: CWE-79}", "{source: INVENTED, id: X-1}")
        self.assertError("source de référence inconnue")

    def test_invalid_severity(self):
        self.replace("architecture-profiles/monolith/controls/controls.yml", "severity: medium", "severity: severe")
        self.assertError("hors de")

    def test_unknown_status(self):
        self.replace("architecture-profiles/monolith/controls/controls.yml", "status: implemented", "status: done")
        self.assertError("'done' hors de")

    def test_check_with_unknown_control(self):
        self.replace("core/quality-gates/checks.yml", "controls: [DOC-README-001]", "controls: [DOC-NOPE-001]")
        self.assertError("contrôle inconnu : DOC-NOPE-001")

    def test_planned_pack_cannot_declare_controls(self):
        self.replace("technology-packs/python/django/pack.yml", "documents: [README.md]", "documents: [README.md]\ncontrols_files: [controls/controls.yml]")
        self.assertError("un pack planifié ne doit déclarer ni contrôles ni checks")

    def test_refines_must_target_core(self):
        self.replace("technology-packs/typescript/angular/controls/controls.yml", "refines: [SEC-XSS-001]", "refines: [SPRING-SEC-001]")
        self.assertError("hors Core")

    def test_conditional_without_condition(self):
        self.replace("technology-packs/typescript/angular/controls/controls.yml",
                     "applicability: {level: conditional, components: [frontend], features_any: [payments]}",
                     "applicability: {level: conditional, components: [frontend]}")
        self.assertError("niveau `conditional` sans")

    def test_unknown_feature(self):
        self.replace("technology-packs/typescript/angular/controls/controls.yml", "features_any: [payments]", "features_any: [teleportation]")
        self.assertError("fonctionnalité inconnue")

    def test_profile_control_must_name_its_style(self):
        self.replace("architecture-profiles/monolith/controls/controls.yml", "architectures: [monolith]}", "architectures: [microservices]}")
        self.assertError("doit lister son style")

    def test_non_reciprocal_check_link(self):
        self.replace("core/quality-gates/checks.yml", "controls: [DSO-EXC-001]", "controls: [DSO-EXC-001, DOC-README-001]")
        errors = self.errors()
        self.assertFalse(errors, errors)  # un check peut prouver un contrôle qui ne le cite pas…
        self.replace("core/controls/devsecops/controls.yml", "checks: [core.exceptions.valid]", "checks: [core.ci.present]")
        self.assertError("lien non réciproque")  # …mais un contrôle ne cite que des checks qui le visent


class SchemaCrossCheckTest(unittest.TestCase):
    """Le validateur intégré et la bibliothèque jsonschema (si installée) donnent le même verdict."""

    def test_control_files_with_reference_validator(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema non installé (dépendance de test facultative)")
        import json
        with open(os.path.join(FRAMEWORK_ROOT, "core", "schemas", "control.schema.json"), encoding="utf-8") as handle:
            schema = json.load(handle)
        validator = jsonschema.Draft202012Validator(schema)
        files = glob.glob(os.path.join(FRAMEWORK_ROOT, "core", "controls", "*", "*.yml"))
        files += glob.glob(os.path.join(FRAMEWORK_ROOT, "technology-packs", "*", "*", "controls", "*.yml"))
        files += glob.glob(os.path.join(FRAMEWORK_ROOT, "architecture-profiles", "*", "controls", "*.yml"))
        self.assertTrue(files)
        for path in files:
            errors = list(validator.iter_errors(load_yaml(path)))
            self.assertEqual([], [e.message for e in errors], path)


if __name__ == "__main__":
    unittest.main()
