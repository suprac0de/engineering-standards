"""Détection : Java, Angular, multi-stack, inconnue, plusieurs fichiers de build, pack planifié, multi-modules."""

import os
import unittest

from support import FRAMEWORK_ROOT, IsolatedTestCase

from engstd.catalog import load_catalog
from engstd.detect import detect

CATALOG = load_catalog(FRAMEWORK_ROOT)


class DetectionTest(IsolatedTestCase):
    def detect(self, name):
        return detect(self.project(name), CATALOG)

    def test_java_spring_maven(self):
        result = self.detect("java-spring-maven")
        self.assertEqual(1, len(result["components"]))
        component = result["components"][0]
        self.assertEqual(("java/spring-boot", ".", "backend"), (component["pack"], component["path"], component["component"]))
        self.assertEqual({"java": "17", "spring_boot": "3.3.4"}, component["versions"])
        self.assertEqual({"java": "supported", "spring_boot": "supported"}, component["version_support"])
        self.assertEqual([{"system": "github-actions", "file": ".github/workflows/ci.yml"}], result["ci"])
        self.assertFalse(result["unknown_stack"])

    def test_angular_with_npm_lockfile(self):
        result = self.detect("angular-app")
        component = result["components"][0]
        self.assertEqual("typescript/angular", component["pack"])
        self.assertEqual("npm", component["package_manager"])
        self.assertEqual({"angular": "17.3.0", "typescript": "5.4.2"}, component["versions"])
        self.assertEqual([], result["warnings"], "angular.json + package.json ne sont pas des builds concurrents")

    def test_multi_stack(self):
        result = self.detect("multi-stack")
        packs = sorted((c["pack"], c["path"]) for c in result["components"])
        self.assertEqual([("java/spring-boot", "backend"), ("typescript/angular", "frontend")], packs)
        frontend = next(c for c in result["components"] if c["pack"] == "typescript/angular")
        self.assertEqual("pnpm", frontend["package_manager"])
        backend = next(c for c in result["components"] if c["pack"] == "java/spring-boot")
        self.assertEqual("unsupported", backend["version_support"]["spring_boot"])
        self.assertTrue(any("hors de la plage supportée" in w for w in result["warnings"]))
        self.assertEqual(["Dockerfile"], result["feature_hints"]["containers"])
        self.assertEqual("gitlab-ci", result["ci"][0]["system"])

    def test_unknown_stack(self):
        result = self.detect("unknown-stack")
        self.assertEqual([], result["components"])
        self.assertTrue(result["unknown_stack"])

    def test_two_build_systems_in_one_folder(self):
        result = self.detect("multi-config")
        self.assertEqual(1, len(result["components"]))
        self.assertEqual("21", result["components"][0]["versions"]["java"])
        self.assertTrue(any("plusieurs systèmes de build" in w for w in result["warnings"]))

    def test_planned_pack_is_detected_but_not_validated(self):
        result = self.detect("planned-django")
        component = result["components"][0]
        self.assertEqual(("python/django", "planned"), (component["pack"], component["pack_status"]))
        self.assertEqual("unvalidated", component["version_support"]["django"])
        self.assertTrue(any("planifié" in w for w in result["warnings"]))

    def test_nested_modules_are_merged_into_the_build_root(self):
        root = self.empty_project()
        parent = '<project><parent><artifactId>spring-boot-starter-parent</artifactId><version>3.3.0</version></parent>' \
                 '<groupId>org.springframework.boot</groupId><modules><module>api</module></modules></project>'
        self.write(os.path.join(root, "pom.xml"), parent)
        self.write(os.path.join(root, "api", "pom.xml"), "<project><groupId>org.springframework.boot</groupId></project>")
        result = detect(root, CATALOG)
        self.assertEqual(1, len(result["components"]))
        self.assertEqual(["api"], result["components"][0]["submodules"])

    def test_generated_and_dependency_folders_are_ignored(self):
        root = self.empty_project()
        self.write(os.path.join(root, "node_modules", "lib", "package.json"), '{"dependencies": {"@angular/core": "17.0.0"}}')
        self.write(os.path.join(root, "target", "pom.xml"), "<project>org.springframework.boot</project>")
        self.assertEqual([], detect(root, CATALOG)["components"])

    def test_depth_limit(self):
        root = self.empty_project()
        self.write(os.path.join(root, "a", "b", "c", "d", "angular.json"), "{}")
        self.assertEqual([], detect(root, CATALOG)["components"])
        self.write(os.path.join(root, "a", "b", "c", "angular.json"), "{}")
        self.assertEqual(["a/b/c"], [c["path"] for c in detect(root, CATALOG)["components"]])


if __name__ == "__main__":
    unittest.main()
