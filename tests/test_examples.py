"""Application de démonstration et tutoriels (examples/) : structure, versions annoncées, défauts volontaires toujours
présents, sorties du moteur citées par les tutoriels. Le build réel de la boutique (Maven, npm) ne s'exécute qu'avec
ENGSTD_TEST_EXAMPLES_BUILD=1 : il télécharge Maven et les paquets npm et dure plusieurs minutes."""

import json
import os
import re
import shutil
import subprocess
import unittest

from support import FRAMEWORK_ROOT, REPO_ROOT, IsolatedTestCase

from engstd.catalog import load_catalog

EXAMPLES = os.path.join(REPO_ROOT, "examples")
DEMO = os.path.join(EXAMPLES, "demo-shop")
TUTORIALS = os.path.join(EXAMPLES, "tutorials")
JAVA = os.path.join(DEMO, "backend", "src", "main", "java", "com", "example", "demoshop")
BUILD = os.environ.get("ENGSTD_TEST_EXAMPLES_BUILD") == "1"
BUILD_SKIPPED = "build réel de la boutique non demandé (ENGSTD_TEST_EXAMPLES_BUILD=1) : NOT_RUN"

# Défauts volontaires : (identifiant, fichier relatif à la boutique, extrait qui doit rester présent, contrôle).
DEFECTS = [
    ("D1", "backend/src/main/java/com/example/demoshop/orders/OrderService.java",
     "return orders.findById(id).map(OrderResponse::from).orElseThrow(OrderNotFoundException::new);", "SEC-AUTHZ-002"),
    ("D2", "backend/src/main/java/com/example/demoshop/catalog/ProductSearch.java",
     "\"select p from Product p where lower(p.name) like '%\" + text.toLowerCase(Locale.ROOT)", "SEC-INJ-001"),
    ("D3", "frontend/src/app/features/products/product-list.ts",
     "return this.sanitizer.bypassSecurityTrustHtml(product.description);", "NG-SEC-001"),
    ("D4", "backend/src/main/java/com/example/demoshop/orders/OrderPricing.java",
     "long shipping = (afterDiscount > FREE_SHIPPING_THRESHOLD_CENTS) ? 0 : SHIPPING_FEE_CENTS;", "TST-REG-001"),
]


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def code_block_after(text, heading):
    """Premier bloc ```text qui suit un titre donné."""
    start = text.index(heading)
    match = re.search(r"```text\n(.*?)```", text[start:], flags=re.S)
    return match.group(1).strip().splitlines()


class ExamplesStructureTest(unittest.TestCase):
    def test_index_lists_every_tutorial(self):
        index = read(os.path.join(EXAMPLES, "README.md"))
        listed = re.findall(r"\(tutorials/([0-9]{2}-[a-z-]+\.md)\)", index)
        files = sorted(n for n in os.listdir(TUTORIALS) if re.match(r"^[0-9]{2}-", n))
        self.assertEqual(files, listed, "index et tutoriels, dans l'ordre")

    def test_each_tutorial_links_to_the_next(self):
        files = sorted(n for n in os.listdir(TUTORIALS) if re.match(r"^[0-9]{2}-", n))
        for current, following in zip(files, files[1:]):
            self.assertIn("(%s)" % following, read(os.path.join(TUTORIALS, current)), current)

    def test_announced_versions_match_the_build_files(self):
        pom = read(os.path.join(DEMO, "backend", "pom.xml"))
        boot = re.search(r"spring-boot-starter-parent</artifactId>\s*<version>([0-9.]+)<", pom).group(1)
        java = re.search(r"<java\.version>([0-9]+)<", pom).group(1)
        package = json.loads(read(os.path.join(DEMO, "frontend", "package.json")))
        angular = package["dependencies"]["@angular/core"].lstrip("^~")
        major_minor = ".".join(boot.split(".")[:2])
        for path in (os.path.join(DEMO, "README.md"), os.path.join(EXAMPLES, "README.md")):
            text = read(path)
            self.assertIn("Spring Boot %s" % major_minor, text, path)
            self.assertIn("Java %s" % java, text, path)
            self.assertIn("Angular %s" % angular.split(".")[0], text, path)
        profile = read(os.path.join(DEMO, "engineering-framework", "project", "project-profile.yml"))
        self.assertIn('spring_boot_version: "%s"' % boot, profile)
        self.assertIn('java_version: "%s"' % java, profile)

    def test_maven_wrapper_is_complete(self):
        for name in ("mvnw", "mvnw.cmd", os.path.join(".mvn", "wrapper", "maven-wrapper.properties")):
            self.assertTrue(os.path.isfile(os.path.join(DEMO, "backend", name)), name)
        attributes = read(os.path.join(DEMO, ".gitattributes"))
        self.assertIn("backend/mvnw text eol=lf", attributes)

    def test_line_endings_are_lf_in_every_working_copy(self):
        # Sous Windows avec core.autocrlf=true, des copies en CRLF font échouer Prettier (check angular.format).
        lines = read(os.path.join(DEMO, ".gitattributes")).splitlines()
        self.assertIn("* text=auto eol=lf", lines)
        self.assertIn("*.cmd text eol=crlf", lines)
        self.assertLess(lines.index("* text=auto eol=lf"), lines.index("*.cmd text eol=crlf"))

    def test_no_build_output_is_versioned(self):
        for name in ("backend/target", "frontend/node_modules", "frontend/dist", "frontend/.angular"):
            self.assertFalse(os.path.exists(os.path.join(DEMO, *name.split("/"))), name)


class PlantedDefectsTest(unittest.TestCase):
    def test_defects_are_still_present(self):
        for defect, path, excerpt, _ in DEFECTS:
            self.assertIn(excerpt, read(os.path.join(DEMO, *path.split("/"))),
                          "%s : le défaut volontaire a disparu de %s ; mettre à jour solutions.md et ce test" % (defect, path))

    def test_solutions_describe_each_defect_with_its_control(self):
        solutions = read(os.path.join(TUTORIALS, "solutions.md"))
        catalog = load_catalog(FRAMEWORK_ROOT)
        for defect, path, _, control in DEFECTS:
            row = next((l for l in solutions.splitlines() if l.startswith("| %s " % defect)), None)
            self.assertIsNotNone(row, defect)
            self.assertIn("`%s`" % control, row, defect)
            self.assertIn(os.path.basename(path), row, defect)
            self.assertIn(control, catalog.controls, defect)

    def test_defects_are_not_announced_in_the_code(self):
        # Le code ne doit pas désigner ses défauts : les tutoriels mesurent ce que le framework trouve seul.
        for directory, _, files in os.walk(DEMO):
            for name in files:
                if name.endswith((".java", ".ts", ".html", ".sql", ".properties")):
                    text = read(os.path.join(directory, name)).lower()
                    for word in ("volontaire", "vulnérab", "faille", "vulnerab", "intentional", "planted"):
                        self.assertNotIn(word, text, os.path.join(directory, name))


class TutorialEngineOutputTest(IsolatedTestCase):
    """Les sorties du moteur citées par le tutoriel 1 sont celles du moteur sur la boutique."""

    def setUp(self):
        super().setUp()
        self.demo = os.path.join(self.tmp, "demo-shop")
        shutil.copytree(DEMO, self.demo)
        self.tutorial = read(os.path.join(TUTORIALS, "01-moteur.md"))

    def run_engine(self, *args):
        code, out, err = self.engstd(*args, "--project", self.demo, "--framework", FRAMEWORK_ROOT)
        self.assertEqual(0, code, err)
        return out

    def test_detection_output(self):
        out = self.run_engine("detect")
        for line in code_block_after(self.tutorial, "## 1. Détecter"):
            self.assertIn(line.strip(), out)

    def test_profile_is_complete(self):
        out = self.run_engine("profile", "check")
        self.assertIn("0 erreur(s), 0 champ(s) non renseigné(s)", out)
        self.assertIn("`0 erreur(s), 0 champ(s) non renseigné(s)`", self.tutorial)

    def test_applicable_controls(self):
        out = self.run_engine("controls")
        count = re.search(r"([0-9]+ contrôle\(s\) applicable\(s\) sur [0-9]+)", out).group(1)
        self.assertIn("`%s`" % count, self.tutorial, "nombre de contrôles du tutoriel 1 à mettre à jour")
        explained = self.run_engine("controls", "--explain")
        for line in code_block_after(self.tutorial, "## 3. Lister les contrôles applicables"):
            self.assertIn(line.strip(), explained)

    def test_gate_dry_run_commands(self):
        out = self.run_engine("gate", "--dry-run")
        self.assertIn("java.maven.verify@backend", out)
        self.assertIn("angular.npm-audit@frontend", out)
        self.assertIn("Resteraient NOT_RUN", out)


@unittest.skipUnless(BUILD, BUILD_SKIPPED)
class DemoShopBuildTest(IsolatedTestCase):
    """Build réel : tests du backend (Maven Wrapper) et du frontend (npm ci, tests, build de production)."""

    def run_in(self, directory, command, timeout=1800):
        result = subprocess.run(command, cwd=directory, capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=timeout)
        self.assertEqual(0, result.returncode, "%s\n%s\n%s" % (command, result.stdout[-3000:], result.stderr[-3000:]))
        return result.stdout

    def test_backend_tests_pass(self):
        backend = os.path.join(self.tmp, "backend")
        shutil.copytree(os.path.join(DEMO, "backend"), backend)
        if os.name == "nt":
            command = [os.path.join(backend, "mvnw.cmd"), "-B", "test"]
        else:
            os.chmod(os.path.join(backend, "mvnw"), 0o755)
            command = [os.path.join(backend, "mvnw"), "-B", "test"]
        out = self.run_in(backend, command)
        self.assertIn("Tests run: 24, Failures: 0, Errors: 0, Skipped: 0", out)

    def test_frontend_tests_and_build_pass(self):
        npm = shutil.which("npm")
        self.assertIsNotNone(npm, "npm introuvable")
        frontend = os.path.join(self.tmp, "frontend")
        shutil.copytree(os.path.join(DEMO, "frontend"), frontend)
        self.run_in(frontend, [npm, "ci", "--no-audit", "--no-fund"])
        out = self.run_in(frontend, [npm, "test", "--", "--watch=false"])
        # Vitest colore sa sortie même hors terminal : les codes ANSI sont retirés avant de lire le résumé.
        self.assertRegex(re.sub(r"\x1b\[[0-9;]*m", "", out), r"Tests\s+13 passed")
        self.run_in(frontend, [npm, "run", "build"])


if __name__ == "__main__":
    unittest.main()
