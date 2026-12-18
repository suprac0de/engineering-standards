"""Installateur PowerShell (scripts/install.ps1) : exécuté réellement, dans des dossiers temporaires uniquement.

Sans PowerShell (pwsh ou powershell) sur la machine, ces tests sont ignorés : ils sont NOT_RUN, pas réussis.
PowerShell à utiliser : ENGSTD_TEST_POWERSHELL, sinon pwsh, sinon powershell (Windows PowerShell 5.1).

Le test de parité exécute aussi install.sh (bash requis) et exige des deux installateurs des arborescences
identiques octet pour octet : mêmes fichiers, même manifeste, même profil, mêmes blocs, même commands.md.
Les messages affichés diffèrent (install.ps1 est en ASCII) : les assertions sur la sortie restent sommaires.
"""

import os
import shutil
import subprocess
import unittest

from installer_support import (BASH, GIT, INSTALL_PS1, INSTALL_SH, POWERSHELL, InstallerFixture, current_version,
                               git_env, history_available, installed_tree, snapshot, symlinks_supported)


@unittest.skipUnless(POWERSHELL, "PowerShell indisponible (pwsh ou powershell) : tests de install.ps1 NOT_RUN")
class PowerShellTestCase(InstallerFixture):
    def install(self, *args, source=True, env=None, target=None):
        command = [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", INSTALL_PS1,
                   "-TargetPath", target or self.target]
        if source:
            command += ["-Source", self.source if source is True else source]
        command += list(args)
        environment = git_env()
        environment.update(env or {})
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment)
        out = (result.stdout + result.stderr).decode("utf-8", "replace")
        return result.returncode, out

    def install_sh(self, target, *args, source=None):
        command = [BASH, INSTALL_SH, "--source", source or self.source] + list(args) + [target]
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=git_env())
        return result.returncode, result.stdout.decode("utf-8", "replace")


class PowerShellInstallTest(PowerShellTestCase):
    def test_fresh_install_then_idempotent_reinstall(self):
        self.write(os.path.join(self.target, "pom.xml"),
                   "<project><parent><artifactId>spring-boot-starter-parent</artifactId><version>3.3.4</version>"
                   "</parent><properties><java.version>21</java.version></properties></project>\n")
        out = self.assertInstalled()
        for rel in ("engineering-framework/tools/engstd.py", "engineering-framework/VERSION",
                    "engineering-framework/.install-manifest", "engineering-framework/project/framework.lock",
                    "engineering-framework/project/project-profile.yml", "engineering-framework/quality-gates/commands.md",
                    ".claude/skills/code-review/SKILL.md", ".claude/agents/engineering-framework/engineering-challenger.md",
                    ".claude/rules/engineering-framework/database.md", "CLAUDE.md", ".gitignore"):
            self.assertTrue(os.path.isfile(os.path.join(self.target, rel)), rel + "\n" + out)
        self.assertFalse(os.path.exists(os.path.join(self.target, ".claude", "skills", "standards-maintenance")))
        self.assertIn('java_version: "21"', self.read("engineering-framework/project/project-profile.yml"))
        self.assertEqual((current_version(), "local", "install.ps1 " + current_version()),
                         (self.lock("version"), self.lock("ref"), self.lock("installer")))
        before = installed_tree(self.target)
        out = self.assertInstalled()
        self.assertIn("0 ajout(s), 0 mise(s) a jour", out)
        self.assertEqual(before, installed_tree(self.target))

    def test_dry_run_and_invalid_inputs_change_nothing(self):
        self.write(os.path.join(self.target, "CLAUDE.md"), "# Mon projet\n")
        before = snapshot(self.target)
        self.assertInstalled(["-DryRun"])
        for args in (["-Inconnue"], ["-Version", "2.0"], ["-Version", "1.4.0"], ["-Packs", "Java/Spring"],
                     ["-Packs", "java/inexistant"], ["-OnModified", "force"], ["-ExpectedCommit", "xyz"],
                     ["-Version", "2.0.0"]):  # -Version combinée à -Source
            rc, out = self.install(*args)
            self.assertEqual(2, rc, "%s : %s" % (args, out))
        rc, out = self.install(target=os.path.join(self.tmp, "absent"))
        self.assertEqual(2, rc, out)
        self.assertEqual(before, snapshot(self.target))

    def test_local_modification_abort_keep_overwrite(self):
        rel = "engineering-framework/core/policies/security-policy.md"
        self.assertInstalled()
        self.write(os.path.join(self.target, rel), self.read(rel) + "\nRègle locale.\n")
        self.source = self.make_source("source-2", extra={"engineering-framework/core/NOUVEAU.md": "nouveau\n"})
        before = snapshot(self.target)
        rc, out = self.install()
        self.assertEqual(3, rc, out)
        self.assertIn(rel, out)
        self.assertEqual(before, snapshot(self.target))
        self.assertInstalled(["-OnModified", "keep"])
        self.assertTrue(self.read(rel).endswith("Règle locale.\n"))
        rc, out = self.install()
        self.assertEqual(3, rc, out)
        self.assertInstalled(["-OnModified", "overwrite"])
        self.assertFalse(self.read(rel).endswith("Règle locale.\n"))

    def test_injected_failure_restores_the_project(self):
        self.write(os.path.join(self.target, "CLAUDE.md"), "# Projet\n")
        before = snapshot(self.target)
        rc, out = self.install(env={"ENGSTD_INSTALL_FAIL_AFTER": "40"})
        self.assertEqual(5, rc, out)
        self.assertEqual(before, snapshot(self.target))
        self.assertInstalled()
        self.write(os.path.join(self.target, "CLAUDE.md"), self.read("CLAUDE.md") + "\nNote locale.\n")
        before = snapshot(self.target)
        self.source = self.make_source("source-2", extra={"engineering-framework/core/NOUVEAU.md": "nouveau\n"})
        for fail_after in ("1", "3"):
            rc, out = self.install(env={"ENGSTD_INSTALL_FAIL_AFTER": fail_after})
            self.assertEqual(5, rc, out)
            self.assertEqual(before, snapshot(self.target), "après panne n°%s" % fail_after)

    def test_symlinked_framework_dir_is_refused(self):
        if not symlinks_supported(self.tmp):
            self.skipTest("liens symboliques indisponibles : test NOT_RUN")
        outside = os.path.join(self.tmp, "ailleurs")
        os.makedirs(outside)
        os.symlink(outside, os.path.join(self.target, "engineering-framework"), target_is_directory=True)
        rc, out = self.install()
        self.assertEqual(2, rc, out)
        self.assertEqual([], os.listdir(outside))


@unittest.skipUnless(BASH, "bash indisponible : parité install.sh / install.ps1 NOT_RUN")
class ParityTest(PowerShellTestCase):
    """Les deux installateurs, appliqués au même projet, doivent produire exactement les mêmes fichiers."""

    def make_project(self, name):
        root = os.path.join(self.tmp, name)
        self.write(os.path.join(root, "pom.xml"),
                   "<project>\n  <parent>\n    <artifactId>spring-boot-starter-parent</artifactId>\n"
                   "    <version>3.3.4</version>\n  </parent>\n  <properties><java.version>21</java.version></properties>\n"
                   "  <plugin><artifactId>maven-checkstyle-plugin</artifactId></plugin>\n</project>\n")
        self.write(os.path.join(root, "frontend", "package.json"),
                   '{"dependencies": {"@angular/core": "^18.2.1"}, "devDependencies": {"typescript": "~5.5.4"},'
                   ' "scripts": {"lint": "ng lint", "test": "ng test"}}\n')
        self.write(os.path.join(root, "frontend", "pnpm-lock.yaml"), "lockfileVersion: '9.0'\n")
        self.write(os.path.join(root, "frontend", "tsconfig.json"), "{}\n")
        self.write(os.path.join(root, ".github", "workflows", "ci.yml"), "on: push\n")
        # Fichiers utilisateur : accents, pas de saut de ligne final, CRLF, bloc existant à remplacer.
        self.write(os.path.join(root, "CLAUDE.md"), "# Règles du projet\n\nNe pas toucher.")
        self.write(os.path.join(root, ".gitignore"),
                   "node_modules/\r\n# engineering-framework:start\nengineering-framework/\n"
                   "# engineering-framework:end\ntarget/\r\n")
        return root

    def assertSameTree(self, left, right, step):
        a, b = installed_tree(left), installed_tree(right)
        differences = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
        self.assertEqual([], differences, step)

    def test_both_installers_produce_identical_trees(self):
        sh, ps = self.make_project("projet-sh"), self.make_project("projet-ps")
        rc, out = self.install_sh(sh, "--track-project-config")
        self.assertEqual(0, rc, out)
        self.assertInstalled(["-TrackProjectConfig"], target=ps)
        self.assertSameTree(sh, ps, "installation initiale")

        # Mise à jour avec un fichier modifié localement conservé (-OnModified keep) et des changements amont.
        rel = os.path.join("engineering-framework", "core", "policies", "security-policy.md")
        for root in (sh, ps):
            with open(os.path.join(root, rel), "a", encoding="utf-8") as handle:
                handle.write("\nRègle locale.\n")
        self.source = self.make_source("source-2", extra={"engineering-framework/core/NOUVEAU.md": "nouveau\n"})
        with open(os.path.join(self.source, "engineering-framework", "core", "policies", "quality-policy.md"), "a",
                  encoding="utf-8") as handle:
            handle.write("\nModification amont.\n")
        rc, out = self.install_sh(sh, "--on-modified", "keep")
        self.assertEqual(0, rc, out)
        self.assertInstalled(["-OnModified", "keep"], target=ps)
        self.assertSameTree(sh, ps, "mise à jour avec fichier conservé")

    @unittest.skipUnless(GIT and history_available(), "historique git 1.x indisponible : parité de migration NOT_RUN")
    def test_both_installers_upgrade_a_1x_installation_identically(self):
        sh, ps = os.path.join(self.tmp, "legacy-sh"), os.path.join(self.tmp, "legacy-ps")
        for root in (sh, ps):
            os.makedirs(root)
            self.build_legacy_1x(root)
        rc, out = self.install(target=ps)
        self.assertEqual(4, rc, out)
        rc, out = self.install_sh(sh, "--allow-major")
        self.assertEqual(0, rc, out)
        self.assertInstalled(["-AllowMajor"], target=ps)
        self.assertSameTree(sh, ps, "migration 1.x -> 2.x")

    @unittest.skipUnless(GIT and history_available(), "historique git 1.x indisponible : parité de migration NOT_RUN")
    def test_both_installers_update_1x_skills_left_alone_identically(self):
        sh, ps = os.path.join(self.tmp, "skills-sh"), os.path.join(self.tmp, "skills-ps")
        for root in (sh, ps):
            os.makedirs(root)
            self.keep_only_1x_skills(root)
        rc, out = self.install_sh(sh)
        self.assertEqual(0, rc, out)
        self.assertInstalled(target=ps)
        self.assertSameTree(sh, ps, "skills 1.x seules -> 2.x")


@unittest.skipUnless(GIT, "git indisponible : politique de version NOT_RUN")
class PowerShellVersionPolicyTest(PowerShellTestCase):
    def setUp(self):
        super().setUp()
        self.repo = os.path.join(self.tmp, "depot")
        shutil.copytree(self.source, self.repo)
        self.git("init", "-q", "-b", "main")
        self.publish("2.0.0")
        self.url = "file://" + self.repo.replace(os.sep, "/") if os.name != "nt" else "file:///" + self.repo.replace(os.sep, "/")

    def git(self, *args):
        return subprocess.run([GIT, "-C", self.repo] + list(args), check=True, stdout=subprocess.PIPE,
                              env=git_env(), universal_newlines=True).stdout.strip()

    def publish(self, version):
        self.write(os.path.join(self.repo, "VERSION"), version + "\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "version " + version)
        self.git("tag", "v" + version)

    def remote_install(self, *args, code=0):
        rc, out = self.install(*args, source=False, env={"ENGSTD_INSTALL_REPO_URL": self.url})
        self.assertEqual(code, rc, out)
        return out

    def test_latest_release_lock_update_and_major(self):
        self.assertNotIn("est plus ancien que", self.remote_install())
        self.assertEqual(("2.0.0", "v2.0.0", self.git("rev-parse", "v2.0.0")),
                         (self.lock("version"), self.lock("ref"), self.lock("commit")))
        self.publish("2.1.0")
        self.remote_install()
        self.assertEqual("2.0.0", self.lock("version"))
        self.remote_install("-Update")
        self.assertEqual("2.1.0", self.lock("version"))
        self.publish("3.0.0")
        self.remote_install("-Update", code=4)
        out = self.remote_install("-Update", "-AllowMajor")
        self.assertEqual("3.0.0", self.lock("version"))
        self.assertIn("est plus ancien que la version a installer (3.0.0)", out)
        self.remote_install("-Version", "2.1.0")
        self.assertEqual("2.1.0", self.lock("version"))


if __name__ == "__main__":
    unittest.main()
