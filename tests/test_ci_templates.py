"""Modèles de CI pour les projets (engineering-framework/integrations/ci/) : structure, sécurité et exécution réelle.

Les scripts des modèles sont réellement exécutés avec bash, dans des dossiers temporaires uniquement :
  - lecture du verrou : verrou valide, verrou « ref: local », commit inconnu, verrou absent ;
  - parcours complet (verrou, clonage au tag, installation, quality gate) sur un projet dont seul
    engineering-framework/project/ est versionné, contre un dépôt git local publié avec un tag ;
  - tag déplacé après le verrouillage : refusé.
L'étape « pip install --require-hashes » n'est pas exécutée (accès réseau à PyPI) : NOT_RUN ici, couverte par la CI
du dépôt, qui installe PyYAML de la même façon. Les actions GitHub (checkout, setup-python, upload) ne sont pas
exécutées : seuls les scripts `run:` le sont, comme le ferait le runner (bash --noprofile --norc -eo pipefail).
"""

import glob
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

import yaml

from installer_support import BASH, GIT, INSTALL_SH, REPO_ROOT, InstallerFixture, git_env

CI_DIR = os.path.join(REPO_ROOT, "engineering-framework", "integrations", "ci")
GITHUB_TEMPLATE = os.path.join(CI_DIR, "github-actions.yml")
GITLAB_TEMPLATE = os.path.join(CI_DIR, "gitlab-ci.yml")
REPO_WORKFLOW = os.path.join(REPO_ROOT, ".github", "workflows", "ci.yml")
COMMIT = "0123456789abcdef0123456789abcdef01234567"
EXPRESSION = re.compile(r"\$\{\{\s*(.*?)\s*\}\}")


def load(path):
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def github_on(workflow):
    # YAML 1.1 : la clé « on » est lue comme le booléen True par PyYAML.
    return workflow.get("on", workflow.get(True))


def posix(path):
    """Chemin utilisable par bash, y compris Git Bash sous Windows (C:/...)."""
    return path.replace(os.sep, "/")


def file_url(path):
    return "file:///" + posix(path).lstrip("/")


def lock_text(ref="v2.0.0", commit=COMMIT):
    return ("# Verrou de version du framework engineering-standards\nschema_version: 1\nversion: \"2.0.0\"\n"
            "ref: \"%s\"\ncommit: \"%s\"\nsource: \"https://example.invalid/depot.git\"\npacks: \"all\"\n"
            "track_project_config: \"true\"\n" % (ref, commit))


class TemplateStructureTest(unittest.TestCase):
    def setUp(self):
        self.github = load(GITHUB_TEMPLATE)
        self.gitlab = load(GITLAB_TEMPLATE)

    def github_steps(self):
        return self.github["jobs"]["quality-gate"]["steps"]

    def test_github_token_is_read_only_and_actions_are_pinned(self):
        self.assertEqual({"contents": "read"}, self.github["permissions"])
        job = self.github["jobs"]["quality-gate"]
        allowed = {"contents": "read", "security-events": "write", "actions": "read"}
        for key, value in job["permissions"].items():
            self.assertEqual(allowed.get(key), value, "permission non prévue : %s: %s" % (key, value))
        raw = read(GITHUB_TEMPLATE)
        for step in self.github_steps():
            if "uses" in step:
                self.assertRegex(step["uses"], r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$", "action non épinglée par SHA")
                self.assertRegex(raw, re.escape(step["uses"]) + r" # v\d+\.\d+\.\d+",
                                 "version lisible absente en commentaire : " + step["uses"])
        checkout = [s for s in self.github_steps() if s.get("uses", "").startswith("actions/checkout@")]
        self.assertEqual(1, len(checkout))
        self.assertIs(False, checkout[0]["with"]["persist-credentials"])

    def test_github_scripts_contain_no_expression(self):
        for step in self.github_steps():
            if "run" in step:
                self.assertNotIn("${{", step["run"], "expression interpolée dans un script : " + step["name"])
            for name, value in (step.get("env") or {}).items():
                for expression in EXPRESSION.findall(str(value)):
                    self.assertRegex(expression, r"^(steps\.[\w-]+\.outputs\.[\w-]+|env\.\w+)$",
                                     "expression inattendue dans %s.%s" % (step["name"], name))

    def test_github_triggers_and_sarif_upload_for_trusted_events_only(self):
        triggers = github_on(self.github)
        self.assertIn("pull_request", triggers)
        self.assertNotIn("pull_request_target", triggers)
        upload = [s for s in self.github_steps() if s.get("uses", "").startswith("github/codeql-action/upload-sarif@")]
        self.assertEqual(1, len(upload))
        self.assertIn("head.repo.full_name == github.repository", upload[0]["if"])

    def test_gitlab_image_is_pinned_and_reports_are_kept(self):
        job = self.gitlab["engineering-standards"]
        self.assertRegex(job["image"], r"@sha256:[0-9a-f]{64}$")
        self.assertEqual("always", job["artifacts"]["when"])
        self.assertIn("engstd-reports/", job["artifacts"]["paths"])
        script = "\n".join(job["script"])
        self.assertNotIn("${{", script)
        self.assertNotIn("CI_JOB_TOKEN", script)

    def test_both_templates_follow_the_same_procedure(self):
        install_sh = read(INSTALL_SH)
        default_url = re.search(r'^REPO_URL="([^"]+)"', install_sh, re.M).group(1)
        self.assertEqual(default_url, self.github["env"]["ENGSTD_REPO_URL"])
        self.assertEqual(default_url, self.gitlab["variables"]["ENGSTD_REPO_URL"])
        for name in ("ENGSTD_ALLOW_INSUFFICIENT_EVIDENCE",):
            self.assertEqual("false", self.github["env"][name])
            self.assertEqual("false", self.gitlab["variables"][name])
        github = "\n".join(s.get("run", "") for s in self.github_steps())
        gitlab = "\n".join(self.gitlab["engineering-standards"]["script"])
        for text in (github, gitlab):
            for fragment in ("--expected-commit", "--require-hashes -r engineering-framework/tools/requirements-ci.txt",
                             "engstd.py gate --out engstd-reports", "framework.lock", "^[0-9a-f]{40}$"):
                self.assertIn(fragment, text)

    @unittest.skipUnless(os.path.isfile(REPO_WORKFLOW), "CI du dépôt absente")
    def test_actions_share_their_pins_with_the_repository_ci(self):
        """Dependabot ne met à jour que .github/workflows : une montée de version doit aussi toucher le modèle."""
        def pins(path):
            return dict(m.groups() for m in re.finditer(r"uses:\s*([\w./-]+)@([0-9a-f]{40})", read(path)))
        repo = pins(REPO_WORKFLOW)
        for action, sha in pins(GITHUB_TEMPLATE).items():
            if action in repo:
                self.assertEqual(repo[action], sha, "SHA différent entre le modèle et la CI du dépôt : " + action)


@unittest.skipUnless(BASH, "bash indisponible (sous Windows : désigner Git Bash par ENGSTD_TEST_BASH) : scripts des modèles NOT_RUN")
class LockReaderTest(InstallerFixture):
    """Le script de lecture du verrou, extrait tel quel des deux modèles."""

    def make_source(self, *args, **kwargs):  # pas de source distribuable nécessaire ici
        return None

    def github_lock_step(self):
        return next(s for s in load(GITHUB_TEMPLATE)["jobs"]["quality-gate"]["steps"] if s.get("id") == "lock")["run"]

    def gitlab_lock_step(self):
        return load(GITLAB_TEMPLATE)["engineering-standards"]["script"][0]

    def run_github(self, lock):
        if lock is not None:
            self.write(os.path.join(self.target, "engineering-framework", "project", "framework.lock"), lock)
        output = os.path.join(self.tmp, "github-output")
        open(output, "w").close()
        env = dict(git_env(), GITHUB_OUTPUT=posix(output))
        result = subprocess.run([BASH, "--noprofile", "--norc", "-eo", "pipefail", "-c", self.github_lock_step()],
                                cwd=self.target, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                universal_newlines=True, encoding="utf-8")
        return result.returncode, result.stdout, read(output)

    def run_gitlab(self, lock):
        if lock is not None:
            self.write(os.path.join(self.target, "engineering-framework", "project", "framework.lock"), lock)
        script = self.gitlab_lock_step() + '\necho "SORTIE ref=$FRAMEWORK_REF commit=$FRAMEWORK_COMMIT"\n'
        result = subprocess.run([BASH, "--noprofile", "--norc", "-eo", "pipefail", "-c", script], cwd=self.target,
                                env=git_env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                universal_newlines=True, encoding="utf-8")
        return result.returncode, result.stdout

    def test_valid_lock(self):
        rc, out, outputs = self.run_github(lock_text())
        self.assertEqual(0, rc, out)
        self.assertEqual(["ref=v2.0.0", "commit=" + COMMIT], outputs.split())
        rc, out = self.run_gitlab(None)
        self.assertEqual(0, rc, out)
        self.assertIn("SORTIE ref=v2.0.0 commit=" + COMMIT, out)

    def test_lock_installed_from_a_local_copy_is_refused(self):
        rc, out, outputs = self.run_github(lock_text(ref="local"))
        self.assertEqual(2, rc, out)
        self.assertIn("version publiée", out)
        self.assertEqual("", outputs)
        rc, out = self.run_gitlab(None)
        self.assertEqual(2, rc, out)
        self.assertIn("version publiée", out)

    def test_unknown_commit_is_refused(self):
        rc, out, _ = self.run_github(lock_text(commit="inconnu"))
        self.assertEqual(2, rc, out)
        self.assertIn("commit absent ou invalide", out)
        rc, out = self.run_gitlab(None)
        self.assertEqual(2, rc, out)

    def test_missing_lock_is_refused(self):
        rc, out, _ = self.run_github(None)
        self.assertEqual(2, rc, out)
        self.assertIn("--track-project-config", out)
        rc, out = self.run_gitlab(None)
        self.assertEqual(2, rc, out)
        self.assertIn("--track-project-config", out)


@unittest.skipUnless(BASH and GIT, "bash ou git indisponible : parcours complet des modèles de CI NOT_RUN")
class TemplateEndToEndTest(InstallerFixture):
    """Projet installé avec --track-project-config, seul engineering-framework/project/ versionné, puis « checkout »
    neuf comme sur un runner : les modèles doivent réinstaller la version verrouillée et exécuter le gate."""

    def setUp(self):
        super().setUp()
        self.repo = os.path.join(self.tmp, "depot")
        shutil.copytree(self.source, self.repo)
        shutil.copy(INSTALL_SH, os.path.join(self.repo, "scripts", "install.sh"))
        self.write(os.path.join(self.repo, "VERSION"), "2.0.0\n")
        self.git(self.repo, "init", "-q", "-b", "main")
        self.git(self.repo, "add", "-A")
        self.git(self.repo, "commit", "-q", "-m", "version 2.0.0")
        self.git(self.repo, "tag", "v2.0.0")
        self.url = file_url(self.repo)
        # Installation de référence dans le projet, puis versionnement de ce que le .gitignore laisse passer.
        rc = subprocess.run([BASH, INSTALL_SH, "--track-project-config", self.target], env=dict(
            git_env(), ENGSTD_INSTALL_REPO_URL=self.url), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            universal_newlines=True, encoding="utf-8")
        self.assertEqual(0, rc.returncode, rc.stdout)
        self.git(self.target, "init", "-q", "-b", "main")
        self.git(self.target, "add", "-A")
        self.git(self.target, "commit", "-q", "-m", "projet")
        self.checkout = os.path.join(self.tmp, "checkout")
        self.git(self.tmp, "clone", "-q", self.target, self.checkout)
        self.assertTrue(os.path.isfile(os.path.join(self.checkout, "engineering-framework", "project", "framework.lock")))
        self.assertFalse(os.path.exists(os.path.join(self.checkout, "engineering-framework", "tools")))
        # « python » comme sur les runners (setup-python, image python), quel que soit le nom local de l'interpréteur.
        self.bin = os.path.join(self.tmp, "bin")
        self.write(os.path.join(self.bin, "python"), '#!/bin/sh\nexec "%s" "$@"\n' % posix(sys.executable))
        os.chmod(os.path.join(self.bin, "python"), 0o755)

    def git(self, cwd, *args):
        return subprocess.run([GIT, "-C", cwd] + list(args), check=True, stdout=subprocess.PIPE, env=git_env(),
                              universal_newlines=True).stdout.strip()

    def runner_env(self, extra):
        env = git_env()
        env["PATH"] = self.bin + os.pathsep + env.get("PATH", "")
        env.update(extra)
        return env

    def bash(self, script, env):
        result = subprocess.run([BASH, "--noprofile", "--norc", "-eo", "pipefail", "-c", script], cwd=self.checkout,
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True,
                                encoding="utf-8")
        return result.returncode, result.stdout

    def run_github(self, allow="false"):
        """Exécute les étapes `run:` du modèle GitHub dans l'ordre, sauf pip (NOT_RUN : réseau)."""
        workflow = load(GITHUB_TEMPLATE)
        runner_temp = os.path.join(self.tmp, "runner-temp")
        os.makedirs(runner_temp, exist_ok=True)
        base = dict(workflow["env"], ENGSTD_REPO_URL=self.url, ENGSTD_ALLOW_INSUFFICIENT_EVIDENCE=allow,
                    RUNNER_TEMP=posix(runner_temp), GITHUB_WORKSPACE=posix(self.checkout))
        outputs, log = {}, []
        for step in workflow["jobs"]["quality-gate"]["steps"]:
            if "run" not in step or "pip install" in step["run"]:
                continue
            output = os.path.join(self.tmp, "github-output")
            open(output, "w").close()
            env = dict(base, GITHUB_OUTPUT=posix(output))
            for name, value in (step.get("env") or {}).items():
                env[name] = EXPRESSION.sub(lambda m: self.resolve(m.group(1), outputs, base), str(value))
            rc, out = self.bash(step["run"], self.runner_env(env))
            log.append("--- %s (code %d)\n%s" % (step["name"], rc, out))
            if rc != 0:
                return rc, "\n".join(log)
            if step.get("id"):
                outputs[step["id"]] = dict(line.split("=", 1) for line in read(output).split())
        return 0, "\n".join(log)

    @staticmethod
    def resolve(expression, outputs, env):
        if expression.startswith("steps."):
            _, step, _, key = expression.split(".")
            return outputs[step][key]
        return env[expression.split(".", 1)[1]]

    def run_gitlab(self, allow="false"):
        """Exécute le script du modèle GitLab dans un seul shell, comme le runner, sauf pip (NOT_RUN : réseau)."""
        template = load(GITLAB_TEMPLATE)
        job = template["engineering-standards"]
        script = "\n".join(line for line in job["script"] if "pip install" not in line)
        env = dict(template["variables"], **job.get("variables", {}))
        env.update(ENGSTD_REPO_URL=self.url, ENGSTD_ALLOW_INSUFFICIENT_EVIDENCE=allow, CI_PROJECT_DIR=posix(self.checkout))
        return self.bash(script, self.runner_env(env))

    def gate_report(self):
        reports = glob.glob(os.path.join(self.checkout, "engstd-reports", "*-quality-gate", "report.json"))
        self.assertEqual(1, len(reports), reports)
        with open(reports[0], encoding="utf-8") as handle:
            return json.load(handle)

    def assertTemplateRan(self, rc, out):
        self.assertTrue(os.path.isfile(os.path.join(self.checkout, "engineering-framework", "tools", "engstd.py")), out)
        self.assertEqual(self.git(self.repo, "rev-parse", "v2.0.0"), self.lock_value("commit"), out)
        verdict = self.gate_report()["verdict"]["decision"]
        expected = {"GO": 0, "GO_WITH_CONDITIONS": 0, "NO_GO": 1, "INSUFFICIENT_EVIDENCE": 3}
        self.assertIn(verdict, expected)
        return verdict, expected[verdict]

    def lock_value(self, key):
        for line in read(os.path.join(self.checkout, "engineering-framework", "project", "framework.lock")).splitlines():
            if line.startswith(key + ":"):
                return line.split(":", 1)[1].strip().strip('"')
        return None

    def test_github_template_reinstalls_the_locked_version_and_runs_the_gate(self):
        rc, out = self.run_github()
        verdict, code = self.assertTemplateRan(rc, out)
        self.assertEqual(code, rc, out)
        if verdict == "INSUFFICIENT_EVIDENCE":
            shutil.rmtree(os.path.join(self.checkout, "engstd-reports"))
            rc, out = self.run_github(allow="true")
            self.assertEqual(0, rc, out)
            self.assertIn("INSUFFICIENT_EVIDENCE toléré", out)

    def test_gitlab_template_reinstalls_the_locked_version_and_runs_the_gate(self):
        rc, out = self.run_gitlab()
        verdict, code = self.assertTemplateRan(rc, out)
        self.assertEqual(code, rc, out)
        if verdict == "INSUFFICIENT_EVIDENCE":
            shutil.rmtree(os.path.join(self.checkout, "engstd-reports"))
            rc, out = self.run_gitlab(allow="true")
            self.assertEqual(0, rc, out)
            self.assertIn("INSUFFICIENT_EVIDENCE toléré", out)

    def test_moved_tag_is_refused_by_both_templates(self):
        self.write(os.path.join(self.repo, "engineering-framework", "core", "AJOUT.md"), "ajout\n")
        self.git(self.repo, "add", "-A")
        self.git(self.repo, "commit", "-q", "-m", "ajout")
        self.git(self.repo, "tag", "-f", "v2.0.0")
        for runner in (self.run_github, self.run_gitlab):
            rc, out = runner()
            self.assertEqual(1, rc, out)
            self.assertIn("pointe vers", out)
            self.assertFalse(os.path.exists(os.path.join(self.checkout, "engineering-framework", "tools")), out)


if __name__ == "__main__":
    unittest.main()
