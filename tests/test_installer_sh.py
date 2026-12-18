"""Installateur bash (scripts/install.sh) : exécuté réellement, dans des dossiers temporaires uniquement.

Scénarios : installation initiale, réinstallation, simulation, fichiers modifiés (abort / keep / overwrite),
restauration après panne injectée, mise à jour d'une installation 1.x reconstruite depuis l'historique git,
politique de version (dépôt git local avec tags), packs, blocs CLAUDE.md et .gitignore, entrées invalides.
"""

import os
import re
import shutil
import subprocess
import unittest

from installer_support import (BASH, GIT, INSTALL_SH, LAST_1X_COMMIT, REPO_ROOT, InstallerFixture, current_version,
                               git_env, history_available, remove_tree, snapshot, symlinks_supported)


@unittest.skipUnless(BASH, "bash indisponible (sous Windows : désigner Git Bash par ENGSTD_TEST_BASH) : tests de install.sh NOT_RUN")
class InstallerTestCase(InstallerFixture):
    def install(self, *args, source=True, env=None, target=None):
        command = [BASH, INSTALL_SH]
        if source:
            command += ["--source", self.source if source is True else source]
        command += list(args) + [target or self.target]
        environment = git_env()
        environment.update(env or {})
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environment,
                                universal_newlines=True, encoding="utf-8")
        return result.returncode, result.stdout + result.stderr


class FreshInstallTest(InstallerTestCase):
    def test_fresh_install_lays_out_framework_profile_lock_and_blocks(self):
        self.write(os.path.join(self.target, "pom.xml"),
                   "<project><parent><artifactId>spring-boot-starter-parent</artifactId><version>3.3.4</version>"
                   "</parent><properties><java.version>21</java.version></properties></project>\n")
        self.write(os.path.join(self.target, ".gitlab-ci.yml"), "stages: [test]\n")
        out = self.assertInstalled()
        self.assertIn("installation initiale", out)
        for rel in ("engineering-framework/tools/engstd.py", "engineering-framework/VERSION",
                    "engineering-framework/core/controls/catalog.yml", "engineering-framework/.install-manifest",
                    "engineering-framework/project/framework.lock", "engineering-framework/project/project-profile.yml",
                    "engineering-framework/quality-gates/commands.md", "engineering-framework/policies/security-policy.md",
                    ".claude/skills/code-review/SKILL.md", ".claude/skills/ai-code-challenge/SKILL.md",
                    ".claude/agents/engineering-framework/engineering-challenger.md",
                    ".claude/agents/engineering-framework/verification-runner.md",
                    ".claude/rules/engineering-framework/security.md"):
            self.assertTrue(os.path.isfile(os.path.join(self.target, rel)), rel)
        self.assertFalse(os.path.exists(os.path.join(self.target, ".claude/skills/standards-maintenance")))
        self.assertFalse(os.path.exists(os.path.join(self.target, "engineering-framework/tools/lib/engstd/__pycache__")))
        profile = self.read("engineering-framework/project/project-profile.yml")
        for expected in ('java_version: "21"', 'spring_boot_version: "3.3.4"', 'build_tool: "Maven"',
                         'ci: "GitLab CI (.gitlab-ci.yml)"', 'package_manager: "REPLACE_ME"', 'business_criticality: "REPLACE_ME"'):
            self.assertIn(expected, profile)
        self.assertEqual((current_version(), "local", "all"), (self.lock("version"), self.lock("ref"), self.lock("packs")))
        claude = self.read("CLAUDE.md")
        self.assertTrue(claude.startswith("<!-- engineering-framework:start -->"))
        gitignore = self.read(".gitignore")
        self.assertIn("engineering-framework/*\n", gitignore)
        self.assertIn(".claude/skills/code-review/\n", gitignore)
        for line in (".claude/agents/engineering-framework/", ".claude/rules/engineering-framework/",
                     ".claude/settings.local.json"):
            self.assertIn(line + "\n", gitignore)
        self.assertNotIn("standards-maintenance", gitignore)
        # Fins de ligne de la copie de travail : CRLF sous Windows avec core.autocrlf=true.
        self.assertIn("\n@engineering-framework/CLAUDE.md\n", claude.replace("\r\n", "\n"))
        commands = self.read("engineering-framework/quality-gates/commands.md")
        self.assertIn("maven-checkstyle-plugin absent du pom.xml", commands)

    def test_reinstall_is_idempotent(self):
        self.assertInstalled()
        before = snapshot(self.target)
        out = self.assertInstalled()
        self.assertIn("0 ajout(s), 0 mise(s) à jour", out)
        after = snapshot(self.target)
        changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k)
                         and not k.startswith(os.path.join("engineering-framework", ".backups")))
        # Seuls le verrou (date) et le manifeste (en-tête identique) peuvent être réécrits.
        self.assertTrue(set(changed) <= {os.path.join("engineering-framework", "project", "framework.lock")}, changed)

    def test_dry_run_changes_nothing(self):
        self.write(os.path.join(self.target, "CLAUDE.md"), "# Mon projet\n")
        before = snapshot(self.target)
        out = self.assertInstalled(["--dry-run"])
        self.assertIn("aucune modification", out)
        self.assertEqual(before, snapshot(self.target))

    def test_agents_and_rules_are_optional_and_checked(self):
        integration = os.path.join(self.source, "engineering-framework", "integrations", "claude-code", "integration.yml")
        with open(integration, encoding="utf-8", newline="") as handle:
            text = handle.read()
        # Source antérieure à la 2.1 : ni agents ni rules déclarés.
        self.write(integration, text.split("\n# Agents")[0] + "\n")
        self.assertInstalled()
        self.assertFalse(os.path.exists(os.path.join(self.target, ".claude", "agents")))
        self.assertFalse(os.path.exists(os.path.join(self.target, ".claude", "rules")))
        self.assertNotIn(".claude/agents/", self.read(".gitignore"))
        # Agent déclaré mais absent de la source : refus avant toute écriture.
        before = snapshot(self.target)
        self.write(integration, text.replace("  - verification-runner", "  - verification-runner\n  - absent"))
        rc, out = self.install()
        self.assertEqual(1, rc, out)
        self.assertIn("agent déclaré mais absent de la source : absent", out)
        self.assertEqual(before, snapshot(self.target))

    def test_existing_claude_md_and_gitignore_are_preserved(self):
        self.write(os.path.join(self.target, "CLAUDE.md"), "# Règles du projet\n\nNe pas toucher.")
        self.write(os.path.join(self.target, ".gitignore"),
                   "node_modules/\n# engineering-framework:start\nengineering-framework/\n# engineering-framework:end\ntarget/\n")
        self.assertInstalled(["--track-project-config"])
        claude = self.read("CLAUDE.md")
        self.assertTrue(claude.startswith("# Règles du projet\n\nNe pas toucher.\n"))
        self.assertEqual(1, claude.count("<!-- engineering-framework:start -->"))
        gitignore = self.read(".gitignore")
        self.assertTrue(gitignore.startswith("node_modules/\n# engineering-framework:start\n"))
        self.assertTrue(gitignore.endswith("# engineering-framework:end\ntarget/\n"))
        self.assertIn("!engineering-framework/project/\n", gitignore)
        self.assertEqual("true", self.lock("track_project_config"))
        # Une réinstallation sans l'option conserve le choix enregistré dans le verrou.
        self.assertInstalled()
        self.assertIn("!engineering-framework/project/\n", self.read(".gitignore"))
        self.assertEqual(1, self.read("CLAUDE.md").count("<!-- engineering-framework:end -->"))

    @unittest.skipUnless(GIT, "git indisponible")
    def test_track_project_config_is_honoured_by_git(self):
        subprocess.run([GIT, "init", "-q", self.target], check=True, env=git_env())
        self.assertInstalled(["--track-project-config"])
        def ignored(rel):
            return subprocess.run([GIT, "-C", self.target, "check-ignore", "-q", rel], env=git_env()).returncode == 0
        self.assertFalse(ignored("engineering-framework/project/project-profile.yml"))
        self.assertFalse(ignored("engineering-framework/project/framework.lock"))
        self.assertTrue(ignored("engineering-framework/core/controls/catalog.yml"))
        self.assertTrue(ignored("engineering-framework/.install-manifest"))
        self.assertTrue(ignored(".claude/skills/code-review/SKILL.md"))
        self.assertTrue(ignored(".claude/agents/engineering-framework/verification-runner.md"))
        self.assertTrue(ignored(".claude/rules/engineering-framework/tests.md"))
        self.assertTrue(ignored(".claude/settings.local.json"))
        self.assertFalse(ignored(".claude/settings.json"))
        self.assertFalse(ignored(".claude/agents/agent-du-projet.md"))
        self.assertTrue(ignored("audits/rapport.md"))

    def test_gradle_and_frontend_detection(self):
        self.write(os.path.join(self.target, "backend", "build.gradle.kts"),
                   'plugins {\n  id("org.springframework.boot") version "3.2.5"\n}\n'
                   "java { toolchain { languageVersion = JavaLanguageVersion.of(17) } }\n")
        self.write(os.path.join(self.target, "frontend", "package.json"),
                   '{"dependencies": {"@angular/core": "^18.2.1"}, "devDependencies": {"typescript": "~5.5.4"},'
                   ' "scripts": {"test": "ng test", "build": "ng build"}}\n')
        self.write(os.path.join(self.target, "frontend", "pnpm-lock.yaml"), "lockfileVersion: '9.0'\n")
        self.assertInstalled()
        profile = self.read("engineering-framework/project/project-profile.yml")
        for expected in ('build_tool: "Gradle"', 'java_version: "17"', 'spring_boot_version: "3.2.5"',
                         'angular_version: "18.2.1"', 'typescript_version: "5.5.4"', 'package_manager: "pnpm"',
                         'framework: "Angular"'):
            self.assertIn(expected, profile)
        commands = self.read("engineering-framework/quality-gates/commands.md")
        self.assertIn("## Backend : Gradle", commands)
        self.assertIn("pnpm install --frozen-lockfile", commands)
        self.assertIn("aucun script « lint »", commands)

    def test_existing_profile_is_never_overwritten(self):
        self.write(os.path.join(self.target, "engineering-framework", "project", "project-profile.yml"), "project:\n  name: mon-projet\n")
        self.assertInstalled()
        self.assertEqual("project:\n  name: mon-projet\n", self.read("engineering-framework/project/project-profile.yml"))

    def test_engine_runs_in_installed_project_with_a_subset_of_packs(self):
        self.assertInstalled(["--packs", "java/spring-boot"])
        self.assertFalse(os.path.exists(os.path.join(self.target, "engineering-framework/technology-packs/typescript/angular")))
        self.assertEqual("java/spring-boot", self.lock("packs"))
        try:
            import yaml  # noqa: F401
        except ImportError:
            self.skipTest("PyYAML indisponible : exécution du moteur NOT_RUN")
        import sys
        result = subprocess.run([sys.executable, "engineering-framework/tools/engstd.py", "validate"], cwd=self.target,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertEqual(0, result.returncode, result.stdout)
        # Réinstallation sans --packs : la sélection du verrou est conservée ; « all » ajoute les packs manquants.
        self.assertInstalled()
        self.assertFalse(os.path.exists(os.path.join(self.target, "engineering-framework/technology-packs/typescript/angular")))
        self.assertInstalled(["--packs", "all"])
        self.assertTrue(os.path.isfile(os.path.join(self.target, "engineering-framework/technology-packs/typescript/angular/pack.yml")))

    def test_crlf_conversion_is_not_a_local_modification(self):
        self.assertInstalled()
        rel = "engineering-framework/core/policies/security-policy.md"
        content = self.read(rel)
        self.write(os.path.join(self.target, rel), content.replace("\n", "\r\n"))
        out = self.assertInstalled()
        self.assertNotIn("modifiés localement", out)


class LocalModificationTest(InstallerTestCase):
    REL = "engineering-framework/core/policies/security-policy.md"

    def setUp(self):
        super().setUp()
        self.assertInstalled()
        self.write(os.path.join(self.target, self.REL), self.read(self.REL) + "\nRègle locale.\n")
        self.source = self.make_source("source-2", extra={"engineering-framework/core/NOUVEAU.md": "nouveau\n"})

    def test_abort_by_default_changes_nothing(self):
        before = snapshot(self.target)
        out = self.assertInstalled(code=3)
        self.assertIn(self.REL, out)
        self.assertEqual(before, snapshot(self.target))

    def test_keep_preserves_the_file_and_keeps_flagging_it(self):
        self.assertInstalled(["--on-modified", "keep"])
        self.assertTrue(self.read(self.REL).endswith("Règle locale.\n"))
        self.assertTrue(os.path.isfile(os.path.join(self.target, "engineering-framework/core/NOUVEAU.md")))
        rc, out = self.install()
        self.assertEqual(3, rc, out)

    def test_overwrite_replaces_after_backup(self):
        out = self.assertInstalled(["--on-modified", "overwrite"])
        self.assertFalse(self.read(self.REL).endswith("Règle locale.\n"))
        backups = os.path.join(self.target, "engineering-framework", ".backups")
        saved = [os.path.join(d, f) for d, _, files in os.walk(backups) for f in files if f == "security-policy.md"]
        self.assertEqual(1, len(saved), out)
        with open(saved[0], encoding="utf-8") as handle:
            self.assertTrue(handle.read().endswith("Règle locale.\n"))

    def test_files_dropped_by_a_new_version_are_removed_only_if_pristine(self):
        self.assertInstalled(["--on-modified", "keep"])
        self.source = self.make_source("source-3", drop=())
        self.write(os.path.join(self.target, "engineering-framework/core/NOUVEAU.md"), "nouveau\n")
        out = self.assertInstalled(["--on-modified", "keep"])
        self.assertFalse(os.path.exists(os.path.join(self.target, "engineering-framework/core/NOUVEAU.md")), out)
        # Fichier retiré mais modifié : signalé, jamais supprimé sans --on-modified overwrite.
        self.source = self.make_source("source-4", extra={"engineering-framework/core/AUTRE.md": "autre\n"})
        self.assertInstalled(["--on-modified", "keep"])
        self.write(os.path.join(self.target, "engineering-framework/core/AUTRE.md"), "autre, modifié\n")
        self.source = self.make_source("source-5")
        rc, out = self.install()
        self.assertEqual(3, rc, out)
        self.assertIn("retirés de cette version mais modifiés", out)
        self.assertInstalled(["--on-modified", "keep"])
        self.assertTrue(os.path.isfile(os.path.join(self.target, "engineering-framework/core/AUTRE.md")))


class RollbackTest(InstallerTestCase):
    def test_failure_during_fresh_install_restores_an_untouched_project(self):
        self.write(os.path.join(self.target, "CLAUDE.md"), "# Projet\n")
        before = snapshot(self.target)
        rc, out = self.install(env={"ENGSTD_INSTALL_FAIL_AFTER": "40"})
        self.assertEqual(5, rc, out)
        self.assertIn("État initial restauré", out)
        self.assertEqual(before, snapshot(self.target))

    def test_failure_during_update_restores_previous_files(self):
        self.assertInstalled()
        self.write(os.path.join(self.target, "CLAUDE.md"), self.read("CLAUDE.md") + "\nNote locale.\n")
        before = snapshot(self.target)
        self.source = self.make_source("source-2", extra={"engineering-framework/core/NOUVEAU.md": "nouveau\n"})
        with open(os.path.join(self.source, "engineering-framework/core/policies/quality-policy.md"), "a", encoding="utf-8") as handle:
            handle.write("\nModification amont.\n")
        for fail_after in ("1", "3"):
            rc, out = self.install(env={"ENGSTD_INSTALL_FAIL_AFTER": fail_after})
            self.assertEqual(5, rc, out)
            self.assertEqual(before, snapshot(self.target), "après panne n°%s" % fail_after)
        self.assertInstalled()
        self.assertIn("Modification amont.", self.read("engineering-framework/core/policies/quality-policy.md"))


class InputValidationTest(InstallerTestCase):
    def test_invalid_inputs_are_rejected_before_any_change(self):
        before = snapshot(self.target)
        cases = [
            ["--unknown"], ["--version", "2.0"], ["--version", "1.4.0"], ["--packs", "Java/Spring"],
            ["--packs", "java/inexistant"], ["--on-modified", "force"], ["--expected-commit", "xyz"],
            ["--ref", "../main"], ["--ref", "-x"], ["--version"],
        ]
        for args in cases:
            rc, out = self.install(*args)
            self.assertEqual(2, rc, "%s : %s" % (args, out))
        rc, out = self.install("--version", "2.0.0")  # combinée à --source
        self.assertEqual(2, rc, out)
        self.assertEqual(before, snapshot(self.target))
        rc, out = subprocess.run([BASH, INSTALL_SH, "--source", self.source, os.path.join(self.tmp, "absent")],
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=git_env()).returncode, None
        self.assertEqual(2, rc)

    def test_symlinked_framework_dir_and_broken_markers_are_refused(self):
        if not symlinks_supported(self.tmp):
            self.skipTest("liens symboliques indisponibles : test NOT_RUN")
        outside = os.path.join(self.tmp, "ailleurs")
        os.makedirs(outside)
        os.symlink(outside, os.path.join(self.target, "engineering-framework"))
        rc, out = self.install()
        self.assertEqual(2, rc, out)
        self.assertEqual([], os.listdir(outside))
        os.remove(os.path.join(self.target, "engineering-framework"))
        self.write(os.path.join(self.target, "CLAUDE.md"), "<!-- engineering-framework:start -->\nsans fin\n")
        rc, out = self.install()
        self.assertEqual(2, rc, out)
        self.assertFalse(os.path.exists(os.path.join(self.target, "engineering-framework")))

    def test_source_with_symlink_or_wrong_commit_is_refused(self):
        if not symlinks_supported(self.tmp):
            self.skipTest("liens symboliques indisponibles : test NOT_RUN")
        os.symlink(os.path.join(self.tmp, "projet"), os.path.join(self.source, "engineering-framework", "core", "lien.md"))
        rc, out = self.install()
        self.assertEqual(1, rc, out)
        os.remove(os.path.join(self.source, "engineering-framework", "core", "lien.md"))
        rc, out = self.install("--expected-commit", "0000000")
        self.assertEqual(1, rc, out)
        self.assertFalse(os.path.exists(os.path.join(self.target, "engineering-framework")))


class ShellPitfallTest(unittest.TestCase):
    """Sous `pipefail`, « printf <liste> | grep -q » échoue au hasard : un pack sélectionné n'était pas installé."""

    def test_membership_is_never_tested_through_a_pipe(self):
        with open(os.path.join(REPO_ROOT, "scripts", "install.sh"), encoding="utf-8") as handle:
            lines = handle.read().splitlines()
        self.assertIn("set -o pipefail", lines)
        piped = [line for line in lines if re.search(r"\|\s*grep\s+-\w*q", line) and not line.startswith(("#", "matches() "))]
        # matches() ne reçoit qu'une valeur d'une ligne, écrite en une fois avant que grep puisse se terminer.
        self.assertEqual([], piped)

    @unittest.skipUnless(BASH, "bash indisponible : test NOT_RUN")
    def test_in_list(self):
        with open(os.path.join(REPO_ROOT, "scripts", "install.sh"), encoding="utf-8") as handle:
            source = handle.read()
        function = source[source.index("in_list() {"):]
        function = function[:function.index("\n}\n") + 3]
        script = "NL='\n'\n" + function + """
liste="dart/flutter${NL}java/spring-boot${NL}typescript/react"
for v in dart/flutter java/spring-boot typescript/react; do in_list "$liste" "$v" || echo "absent $v"; done
for v in java spring-boot java/spring '*' dart/flutter-2; do in_list "$liste" "$v" && echo "présent $v"; done
in_list "" "x" && echo "présent dans une liste vide"
echo fin
"""
        result = subprocess.run([BASH, "-c", script], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual("fin", result.stdout.decode("utf-8").strip())


@unittest.skipUnless(history_available(), "historique git 1.x indisponible (clone superficiel) : test NOT_RUN")
class LegacyUpgradeTest(InstallerTestCase):
    """Installation 1.x reconstruite à l'identique depuis le dernier commit 1.x, puis mise à jour en 2.x."""

    def setUp(self):
        super().setUp()
        self.build_legacy_1x(self.target)

    def test_major_upgrade_requires_allow_major_then_preserves_project_files(self):
        before = snapshot(self.target)
        rc, out = self.install()
        self.assertEqual(4, rc, out)
        self.assertIn("--allow-major", out)
        self.assertEqual(before, snapshot(self.target))
        out = self.assertInstalled(["--dry-run", "--allow-major"])
        self.assertIn("mise à jour 1.x -> " + current_version(), out)
        self.assertNotIn("modifiés localement", out)
        self.assertEqual(before, snapshot(self.target))
        out = self.assertInstalled(["--allow-major"])
        self.assertIn("redirection", self.read("engineering-framework/policies/security-policy.md").lower())
        legacy_profile = subprocess.run([GIT, "-C", REPO_ROOT, "show", LAST_1X_COMMIT + ":engineering-framework/project/project-profile.yml"],
                                        stdout=subprocess.PIPE, check=True, env=git_env(), universal_newlines=True).stdout
        self.assertEqual(legacy_profile, self.read("engineering-framework/project/project-profile.yml"))
        self.assertIn("profile migrate", out)
        self.assertEqual("---\nname: ma-skill\n---\n", self.read(".claude/skills/ma-skill/SKILL.md"))
        self.assertEqual(current_version(), self.lock("version"))

    def test_1x_skills_left_alone_are_updated_and_customised_ones_are_kept(self):
        shutil.rmtree(os.path.join(self.target, "engineering-framework"))
        rel = ".claude/skills/code-review/SKILL.md"
        original = self.read(rel)
        self.write(os.path.join(self.target, rel), original + "\nPersonnalisation.\n")
        rc, out = self.install()
        self.assertEqual(3, rc, out)
        self.assertIn("modifiés localement (1)", out)
        self.assertIn(rel, out)
        self.write(os.path.join(self.target, rel), original)
        out = self.assertInstalled()
        self.assertNotIn("modifiés localement", out)
        self.assertNotEqual(original, self.read(rel))
        self.assertEqual("---\nname: ma-skill\n---\n", self.read(".claude/skills/ma-skill/SKILL.md"))

    def test_customised_1x_file_is_detected(self):
        rel = "engineering-framework/policies/security-policy.md"
        self.write(os.path.join(self.target, rel), self.read(rel) + "\nPersonnalisation.\n")
        rc, out = self.install("--allow-major")
        self.assertEqual(3, rc, out)
        self.assertIn(rel, out)


@unittest.skipUnless(GIT, "git indisponible : politique de version NOT_RUN")
class VersionPolicyTest(InstallerTestCase):
    """Dépôt git local publié avec des tags, utilisé via ENGSTD_INSTALL_REPO_URL (file://)."""

    def setUp(self):
        super().setUp()
        self.repo = os.path.join(self.tmp, "depot")
        shutil.copytree(self.source, self.repo)
        self.git("init", "-q", "-b", "main")
        self.publish("2.0.0", tag=True)
        self.url = "file://" + self.repo

    def git(self, *args):
        return subprocess.run([GIT, "-C", self.repo] + list(args), check=True, stdout=subprocess.PIPE,
                              env=git_env(), universal_newlines=True).stdout.strip()

    def publish(self, version, tag=True):
        self.write(os.path.join(self.repo, "VERSION"), version + "\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "version " + version)
        if tag:
            self.git("tag", "v" + version)

    def remote_install(self, *args, code=0):
        rc, out = self.install(*args, source=False, env={"ENGSTD_INSTALL_REPO_URL": self.url})
        self.assertEqual(code, rc, out)
        return out

    def test_latest_release_then_lock_then_update(self):
        self.assertNotIn("est plus ancien que", self.remote_install())
        self.assertEqual(("2.0.0", "v2.0.0"), (self.lock("version"), self.lock("ref")))
        self.assertEqual(self.git("rev-parse", "v2.0.0"), self.lock("commit"))
        self.publish("2.1.0")
        out = self.remote_install()
        self.assertIn("réinstallation de 2.0.0", out)
        self.remote_install("--update")
        self.assertEqual("2.1.0", self.lock("version"))
        self.publish("3.0.0")
        out = self.remote_install("--update", code=4)
        self.assertIn("--allow-major", out)
        out = self.remote_install("--update", "--allow-major")
        self.assertEqual("3.0.0", self.lock("version"))
        self.assertIn("est plus ancien que la version à installer (3.0.0)", out)
        out = self.remote_install("--version", "2.1.0")
        self.assertIn("retour arrière", out)
        self.assertEqual("2.1.0", self.lock("version"))

    def test_moved_tag_and_expected_commit_are_detected(self):
        self.remote_install()
        self.write(os.path.join(self.repo, "engineering-framework", "core", "AJOUT.md"), "ajout\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "ajout")
        self.git("tag", "-f", "v2.0.0")
        out = self.remote_install(code=1)
        self.assertIn("tag déplacé", out)
        out = self.remote_install("--version", "2.0.0", "--expected-commit", "0000000", code=1)
        self.remote_install("--version", "2.0.0", "--expected-commit", self.git("rev-parse", "HEAD")[:12])

    def test_unreleased_branch_and_version_mismatch(self):
        remove_tree(os.path.join(self.repo, ".git"))
        self.git("init", "-q", "-b", "main")
        self.publish("2.0.0", tag=False)
        out = self.remote_install()
        self.assertIn("aucune version publiée", out)
        self.assertEqual("main", self.lock("ref"))
        self.publish("2.0.1", tag=False)
        self.git("tag", "v2.2.0")  # tag incohérent : VERSION indique 2.0.1
        out = self.remote_install("--version", "2.2.0", code=1)
        self.assertIn("incohérence", out)


if __name__ == "__main__":
    unittest.main()
