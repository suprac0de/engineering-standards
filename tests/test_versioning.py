"""Versionnage : le numéro de VERSION est repris à l'identique par le moteur, les deux installateurs et le journal.

Voir docs/development/versioning.md (procédure de publication).
"""

import os
import re
import unittest

from support import FRAMEWORK_ROOT

from engstd import ENGINE_VERSION

REPO_ROOT = os.path.dirname(FRAMEWORK_ROOT)


def read(*parts):
    with open(os.path.join(REPO_ROOT, *parts), encoding="utf-8-sig") as handle:
        return handle.read()


class VersioningTest(unittest.TestCase):
    def setUp(self):
        self.version = read("VERSION").strip()

    def test_version_is_semantic(self):
        self.assertRegex(self.version, r"^[0-9]+\.[0-9]+\.[0-9]+$")

    def test_engine_and_installers_carry_the_same_version(self):
        self.assertEqual(self.version, ENGINE_VERSION, "ENGINE_VERSION (tools/lib/engstd/__init__.py)")
        sh = re.search(r'^INSTALLER_VERSION="([^"]+)"', read("scripts", "install.sh"), re.M)
        ps = re.search(r"^\$InstallerVersion = '([^']+)'", read("scripts", "install.ps1"), re.M)
        self.assertIsNotNone(sh, "INSTALLER_VERSION introuvable dans install.sh")
        self.assertIsNotNone(ps, "$InstallerVersion introuvable dans install.ps1")
        self.assertEqual(self.version, sh.group(1), "install.sh")
        self.assertEqual(self.version, ps.group(1), "install.ps1")

    def test_changelog_has_a_section_for_the_version(self):
        self.assertRegex(read("CHANGELOG.md"), r"(?m)^## \[%s\]" % re.escape(self.version))


if __name__ == "__main__":
    unittest.main()
