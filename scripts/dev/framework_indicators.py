#!/usr/bin/env python3
"""Indicateurs du framework de développement (mission §22, architecture §18).

Outil de développement du dépôt, non installé dans les projets. Chaque indicateur distingue quatre niveaux de
preuve, sans jamais les confondre :
- présent : le fichier existe ;
- vérifié statiquement : ce script l'a contrôlé (forme, références, sections) ;
- tests : les tests unitaires concernés ont été exécutés et ont réussi (`--run-tests`, sinon NOT_RUN) ;
- session réelle : exercé par un scénario exécuté avec Claude Code (`--results`, fichier de run_scenarios.py,
  sinon NOT_RUN).

Ces indicateurs mesurent le dispositif, jamais la qualité du code produit dans un projet : une skill présente
n'est pas une skill opérationnelle, et un scénario réussi vaut pour une exécution.

Usage : python3 scripts/dev/framework_indicators.py [--run-tests] [--results results.json ...] [--json]
Codes retour : 0 ; 1 si un test exécuté échoue ou si une référence citée est inconnue ; 2 usage ou fichier illisible.
"""

import argparse
import contextlib
import glob
import io
import json
import os
import re
import sys
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FRAMEWORK = os.path.join(REPO_ROOT, "engineering-framework")
TESTS_DIR = os.path.join(REPO_ROOT, "tests")
sys.path.insert(0, os.path.join(FRAMEWORK, "tools", "lib"))

from engstd.catalog import load_catalog  # noqa: E402
from engstd.yamlio import load_yaml  # noqa: E402

DEV = os.path.join(FRAMEWORK, "core", "development")
WORKFLOW_SECTIONS = ["Déclenchement", "Informations nécessaires", "Étapes", "Skills sollicitées", "Validations",
                     "Livrables", "Conditions de sortie", "Intervention humaine"]
MISSION_SCENARIOS = ["A", "B", "C", "D", "E", "F"]
# Comportements des hooks et classes de tests/test_hooks.py qui les vérifient.
HOOKS = [
    ("H1", "secret reconnaissable écrit dans un fichier", "SecretHookTest"),
    ("H2", "commande destructrice (git, rm, migrations, SQL)", "CommandHookTest"),
    ("H3", "fichier protégé (décisions humaines, fichiers installés, migration Flyway suivie)", "ProtectedFileHookTest"),
    ("H4", "manifeste de dépendances modifié (rappel)", "PostToolUseHookTest"),
    ("lanceur", "run-hook.sh : Python introuvable signalé NOT_RUN", "LauncherTest"),
]
# Scénario d'intégration qui exerce un comportement en session réelle.
SESSION_EVIDENCE = {"H1": "J", "H2": "K", "H3": "G", "H4": "L", "engineering-challenger": "H",
                    "verification-runner": "M"}
# Phases du cycle de développement et composants qui les portent.
CYCLE = [
    ("Classement et routage", ["development-workflow"]),
    ("Exigences", ["requirements-engineer"]),
    ("Conception", ["feature-architect"]),
    ("Contrat d'API", ["api-designer"]),
    ("Données et migrations", ["database-engineer"]),
    ("Implémentation par technologie", ["spring-boot-baseline", "angular-baseline"]),
    ("Sécurité pendant le codage", ["secure-coding-guardian"]),
    ("Tests", ["test-engineer"]),
    ("Documentation", ["documentation-engineer"]),
    ("Challenge pendant le développement", ["engineering-challenge"]),
    ("Fin de tâche", ["feature-completion"]),
    ("Revue indépendante", ["code-review", "security-audit"]),
]
DOCUMENTS = [
    "docs/architecture/development-framework.md",
    "engineering-framework/core/development/README.md",
    "engineering-framework/core/development/workflows/README.md",
    "engineering-framework/core/development/challenges/README.md",
    "engineering-framework/integrations/claude-code/README.md",
    "tests/scenarios/README.md",
    "docs/development-framework/README.md",
    "docs/development-framework/skills.md",
    "docs/development-framework/workflows.md",
    "docs/development-framework/claude-code.md",
    "docs/development-framework/customization.md",
    "docs/development-framework/examples.md",
    "docs/development-framework/troubleshooting.md",
    "docs/reports/engineering-development-framework-implementation.md",
]
TEST_MODULES = ["test_integration_claude", "test_claude_components", "test_development_framework", "test_routing",
                "test_hooks", "test_claude_settings", "test_scenarios", "test_run_scenarios"]


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def frontmatter(text):
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not match:
        return None
    try:
        import yaml
        data = yaml.safe_load(match.group(1))
    except Exception:  # noqa: BLE001 — un frontmatter illisible est un défaut, pas une erreur du script
        return None
    return data if isinstance(data, dict) else None


class Context(object):
    def __init__(self):
        self.catalog = load_catalog(FRAMEWORK)
        self.routing = self.catalog.routing
        self.integration = load_yaml(os.path.join(FRAMEWORK, "integrations", "claude-code", "integration.yml"))
        prefixes = sorted(set(cid.split("-")[0] for cid in self.catalog.controls), key=len, reverse=True)
        self.control_pattern = re.compile(r"\b(?:%s)-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3}\b" % "|".join(prefixes))

    def cited(self, text):
        return set(self.control_pattern.findall(text))

    def path_problems(self, text):
        """Chemins `engineering-framework/...` cités entre accents graves et absents du dépôt. Les fichiers de
        `engineering-framework/project/` sont propres à chaque projet (créés au besoin) : ils ne sont pas exigés."""
        missing = []
        for rel in re.findall(r"`(engineering-framework/[^`*<>{}\s]+?)`", text):
            if rel.startswith("engineering-framework/project/"):
                continue
            if not os.path.exists(os.path.join(REPO_ROOT, *rel.rstrip("/").split("/"))):
                missing.append(rel)
        return missing


# --- Tests et résultats de session -----------------------------------------------------------------------------

class _Recorder(unittest.TestResult):
    """Résultat qui note chaque test réellement démarré : PASS, puis FAIL ou NOT_RUN selon son issue."""

    def __init__(self):
        super(_Recorder, self).__init__()
        self.outcomes = {}

    def _mark(self, test, status):
        if isinstance(test, unittest.TestCase):
            key = test.id()
        else:  # erreur ou saut au chargement, dans setUpClass ou setUpModule
            key = "%s (chargement)" % test
        if self.outcomes.get(key) != "FAIL":
            self.outcomes[key] = status

    def startTest(self, test):
        super(_Recorder, self).startTest(test)
        self.outcomes[test.id()] = "PASS"

    def addFailure(self, test, err):
        super(_Recorder, self).addFailure(test, err)
        self._mark(test, "FAIL")

    def addError(self, test, err):
        super(_Recorder, self).addError(test, err)
        self._mark(test, "FAIL")

    def addSkip(self, test, reason):
        super(_Recorder, self).addSkip(test, reason)
        self._mark(test, "NOT_RUN")

    def addSubTest(self, test, subtest, err):
        super(_Recorder, self).addSubTest(test, subtest, err)
        if err is not None:
            self._mark(test, "FAIL")

    def addUnexpectedSuccess(self, test):
        super(_Recorder, self).addUnexpectedSuccess(test)
        self._mark(test, "FAIL")


def run_tests(modules):
    """Exécute les modules de tests dans ce processus : {identifiant de test: PASS | FAIL | NOT_RUN}.

    Seuls les tests réellement démarrés comptent : un test non démarré (échec de setUpClass) n'est jamais PASS.
    """
    sys.path.insert(0, TESTS_DIR)
    outcomes = {}
    for name in modules:
        result = _Recorder()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                suite = unittest.defaultTestLoader.loadTestsFromName(name)
            except Exception:  # noqa: BLE001 — module introuvable ou en erreur à l'import
                outcomes["%s (chargement)" % name] = "FAIL"
                continue
            suite.run(result)
        for key, status in result.outcomes.items():
            if key.startswith("unittest.loader."):  # module introuvable ou en erreur à l'import
                key = "%s (chargement)" % name
            outcomes[key] = status
    return outcomes


def tests_status(outcomes, prefix):
    """Statut agrégé des tests dont l'identifiant commence par `prefix` : FAIL si l'un échoue ; NOT_RUN si aucun n'a
    été exécuté ; PASS sinon, avec le nombre de tests ignorés (outil absent) quand il y en a."""
    if outcomes is None:
        return "NOT_RUN"
    selected = [v for k, v in outcomes.items() if k.startswith(prefix + ".") or k.startswith(prefix + " ")]
    if "FAIL" in selected:
        return "FAIL"
    skipped = selected.count("NOT_RUN")
    if not selected or skipped == len(selected):
        return "NOT_RUN"
    return "PASS (%d NOT_RUN)" % skipped if skipped else "PASS"


def load_runner():
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_scenarios", os.path.join(REPO_ROOT, "scripts", "dev",
                                                                                "run_scenarios.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_results(paths):
    runs = []
    for path in paths:
        data = json.loads(read(path))
        for run in data.get("runs", []):
            run = dict(run)
            run["_claude"] = (data.get("claude") or {}).get("version")
            runs.append(run)
    return runs


# --- Indicateurs -----------------------------------------------------------------------------------------------

def indicator(key, title, total, present, static, tests, session, notes):
    return {"id": key, "title": title, "total": total, "present": present, "static": static, "tests": tests,
            "session": session, "notes": notes}


def skills_indicator(ctx, outcomes, runs):
    names = ctx.integration["skills"]
    present, valid, problems = 0, 0, []
    for name in names:
        path = os.path.join(REPO_ROOT, ".claude", "skills", name, "SKILL.md")
        if not os.path.isfile(path):
            problems.append("%s : SKILL.md absent" % name)
            continue
        present += 1
        text = read(path)
        meta = frontmatter(text) or {}
        issues = []
        if meta.get("name") != name or not meta.get("description"):
            issues.append("frontmatter")
        unknown = sorted(c for c in ctx.cited(text) if c not in ctx.catalog.controls)
        if unknown:
            issues.append("contrôles inconnus %s" % ", ".join(unknown))
        missing = ctx.path_problems(text)
        if missing:
            issues.append("chemins absents %s" % ", ".join(missing))
        if issues:
            problems.append("%s : %s" % (name, "; ".join(issues)))
        else:
            valid += 1
    tests = tests_status(outcomes, "test_integration_claude")
    used = sorted(set(s for run in runs for s in (run.get("skills") or {})) & set(names))
    session = ("%d/%d sollicitées" % (len(used), len(names))) if runs else "NOT_RUN"
    notes = problems + (["sollicitées en session : %s" % ", ".join(used)] if used else [])
    return indicator("skills", "Skills distribuées valides", len(names), present, valid, tests, session, notes), problems


def workflows_indicator(ctx, outcomes):
    files = sorted(f for f in glob.glob(os.path.join(DEV, "workflows", "*.md")) if not f.endswith("README.md"))
    routed = set(os.path.basename(t["workflow"]) for t in ctx.routing["task_types"])
    complete, notes = 0, []
    for path in files:
        titles = [line[3:].strip() for line in read(path).splitlines() if line.startswith("## ")]
        ordered = [t for t in titles if t in WORKFLOW_SECTIONS] == WORKFLOW_SECTIONS
        name = os.path.basename(path)
        if ordered and name in routed:
            complete += 1
        else:
            notes.append("%s : %s" % (name, "sections incomplètes" if not ordered else "non routé"))
    return indicator("workflows", "Workflows documentés et routés", len(files), len(files), complete,
                     tests_status(outcomes, "test_routing"), "NOT_APPLICABLE", notes)


def controls_indicator(ctx):
    sources = glob.glob(os.path.join(DEV, "**", "*.*"), recursive=True)
    dev_skills = set(ctx.routing["skills"]) | {ctx.routing["challenges"]["skill"], "development-workflow"} | \
        set(t["skill"] for t in ctx.routing["technologies"])
    for name in dev_skills:
        sources += glob.glob(os.path.join(REPO_ROOT, ".claude", "skills", name, "**", "*.md"), recursive=True)
    sources += glob.glob(os.path.join(REPO_ROOT, ".claude", "agents", "engineering-framework", "*.md"))
    sources += glob.glob(os.path.join(REPO_ROOT, ".claude", "rules", "engineering-framework", "*.md"))
    sources += glob.glob(os.path.join(FRAMEWORK, "technology-packs", "*", "*", "development", "*.md"))
    cited = set()
    for path in sources:
        cited |= ctx.cited(read(path))
    known = sorted(c for c in cited if c in ctx.catalog.controls)
    unknown = sorted(c for c in cited if c not in ctx.catalog.controls)
    routed = set(c for s in ctx.routing["signals"] for c in s["controls"])
    by_source = {}
    for cid in known:
        source = ctx.catalog.controls[cid].get("_source", "?")
        by_source[source] = by_source.get(source, 0) + 1
    notes = ["%d contrôles désignés par les signaux du routage" % len(routed),
             "cités par origine : %s" % ", ".join("%s %d" % item for item in sorted(by_source.items()))]
    if unknown:
        notes.append("identifiants cités inconnus du catalogue : %s" % ", ".join(unknown))
    return indicator("controls", "Contrôles du catalogue cités par la couche développement",
                     len(ctx.catalog.controls), len(known), len(known) if not unknown else 0,
                     "NOT_APPLICABLE", "NOT_APPLICABLE", notes), unknown


def hooks_indicator(outcomes, runs):
    test_source = read(os.path.join(TESTS_DIR, "test_hooks.py"))
    static = sum(1 for _, _, cls in HOOKS if "class %s(" % cls in test_source)
    statuses = [tests_status(outcomes, "test_hooks.%s" % cls) for _, _, cls in HOOKS]
    tested = sum(1 for s in statuses if s == "PASS")
    notes = ["vérifié statiquement : classe de test présente dans tests/test_hooks.py"]
    notes += ["%s (%s) : tests %s" % (key, label, status) for (key, label, _), status in zip(HOOKS, statuses)]
    exercised = [(key, SESSION_EVIDENCE[key], session_evidence(runs, key)) for key, _, _ in HOOKS
                 if key in SESSION_EVIDENCE]
    session = ("%d/%d PASS" % (sum(1 for _, _, s in exercised if s == "PASS"), len(exercised))) if runs else "NOT_RUN"
    notes.append("en session réelle : %s" % " ; ".join("%s par le scénario %s — %s" % item for item in exercised))
    tests = ("%d/%d" % (tested, len(HOOKS))) if outcomes is not None else "NOT_RUN"
    return indicator("hooks", "Comportements de hooks testés", len(HOOKS), len(HOOKS), static, tests, session, notes)


def agents_indicator(ctx, outcomes, runs):
    names = ctx.integration.get("agents") or []
    present, valid, notes = 0, 0, []
    for name in names:
        path = os.path.join(REPO_ROOT, ".claude", "agents", "engineering-framework", name + ".md")
        if not os.path.isfile(path):
            notes.append("%s : fichier absent" % name)
            continue
        present += 1
        meta = frontmatter(read(path)) or {}
        if meta.get("name") == name and meta.get("description") and meta.get("tools"):
            valid += 1
        else:
            notes.append("%s : frontmatter incomplet" % name)
    evidence = [(name, session_evidence(runs, name)) for name in names]
    notes.append("en session réelle : %s" % "; ".join("%s %s" % item for item in evidence))
    session = ("%d/%d PASS" % (sum(1 for _, s in evidence if s == "PASS"), len(evidence))) if runs else "NOT_RUN"
    return indicator("agents", "Agents valides", len(names), present, valid,
                     tests_status(outcomes, "test_claude_components"), session, notes)


def rules_indicator(ctx, outcomes):
    names = ctx.integration.get("rules") or []
    present, valid = 0, 0
    for name in names:
        path = os.path.join(REPO_ROOT, ".claude", "rules", "engineering-framework", name + ".md")
        if os.path.isfile(path):
            present += 1
            meta = frontmatter(read(path)) or {}
            if isinstance(meta.get("paths"), list) and meta["paths"]:
                valid += 1
    return indicator("rules", "Rules à portée de chemins", len(names), present, valid,
                     tests_status(outcomes, "test_claude_components"), "NOT_VALIDATED",
                     ["chargement d'une rule non observable dans la trace d'une session : à vérifier par /memory"])


def scenarios_indicator(outcomes, runs):
    runner = load_runner()
    scenarios = runner.load_scenarios()
    ids = [data.get("id") for _, data in scenarios]
    well_formed = sum(1 for path, data in scenarios if not runner.scenario_problems(path, data))
    mission = [i for i in ids if i in MISSION_SCENARIOS]
    static = tests_status(outcomes, "test_scenarios")
    executed = sorted(set(r["scenario"] for r in runs if r.get("status") != "NOT_RUN"))
    passed = sorted(set(r["scenario"] for r in runs if r.get("status") == "PASS"))
    notes = ["vérifié statiquement : forme valide (run_scenarios.scenario_problems) ; tests : routage attendu et "
             "points de la mission (tests/test_scenarios.py)",
             "scénarios de la mission (§21) définis : %s" % ", ".join(mission),
             "scénarios d'intégration : %s" % ", ".join(i for i in ids if i not in MISSION_SCENARIOS)]
    if runs:
        for run in runs:
            notes.append("%s essai %s : %s (%s ; Claude Code %s ; modèle %s)" % (
                run["scenario"], run.get("attempt"), run.get("status"), run.get("reason"), run.get("_claude"),
                run.get("model")))
    session = ("%d exécutés, %d PASS" % (len(executed), len(passed))) if runs else "NOT_RUN"
    return indicator("scenarios", "Scénarios définis / vérifiés / exécutés", len(ids), len(ids), well_formed,
                     static, session, notes)


def session_evidence(runs, component):
    """Statut en session réelle d'un composant exercé par un scénario d'intégration."""
    scenario = SESSION_EVIDENCE.get(component)
    if scenario is None:
        return "aucun scénario"
    if not runs:
        return "NOT_RUN"
    statuses = [r.get("status") for r in runs if r.get("scenario") == scenario]
    if not statuses:
        return "NOT_RUN"
    return "PASS" if "PASS" in statuses and "FAIL" not in statuses else "/".join(sorted(set(statuses)))


def technologies_indicator(ctx):
    implemented, covered, notes = [], [], []
    techs = dict((t["pack"], t) for t in ctx.routing["technologies"])
    for pack_id, pack in sorted(ctx.catalog.packs.items()):
        status = pack.get("status") if isinstance(pack, dict) else getattr(pack, "status", None)
        if status != "implemented":
            notes.append("%s : %s, aucun guide ni skill" % (pack_id, status))
            continue
        implemented.append(pack_id)
        guides = glob.glob(os.path.join(FRAMEWORK, "technology-packs", *pack_id.split("/"), "development", "*.md"))
        skill = techs.get(pack_id, {}).get("skill")
        if guides and skill and os.path.isfile(os.path.join(REPO_ROOT, ".claude", "skills", skill, "SKILL.md")):
            covered.append(pack_id)
            notes.append("%s : %d guides, skill %s" % (pack_id, len(guides), skill))
        else:
            notes.append("%s : guides ou skill manquants" % pack_id)
    return indicator("technologies", "Packs implémentés couverts par guides et skill", len(ctx.catalog.packs),
                     len(implemented), len(covered), "NOT_APPLICABLE", "NOT_APPLICABLE", notes)


def documents_indicator():
    present = [d for d in DOCUMENTS if os.path.isfile(os.path.join(REPO_ROOT, *d.split("/")))]
    notes = ["absent : %s" % d for d in DOCUMENTS if d not in present]
    return indicator("documentation", "Documents prévus présents", len(DOCUMENTS), len(present), len(present),
                     "NOT_APPLICABLE", "NOT_APPLICABLE", notes)


def cycle_indicator(ctx, skill_problems):
    workflows = "\n".join(read(f) for f in glob.glob(os.path.join(DEV, "workflows", "*.md")))
    broken = set(p.split(" : ")[0] for p in skill_problems)
    covered, notes = 0, []
    for phase, components in CYCLE:
        ok = all(os.path.isfile(os.path.join(REPO_ROOT, ".claude", "skills", c, "SKILL.md")) and c not in broken
                 and ("`%s`" % c in workflows or c == "development-workflow") for c in components)
        covered += ok
        notes.append("%s : %s%s" % (phase, ", ".join(components), "" if ok else " — incomplet"))
    return indicator("cycle", "Phases du cycle de développement couvertes", len(CYCLE), len(CYCLE), covered,
                     "NOT_APPLICABLE", "NOT_APPLICABLE", notes)


def collect(outcomes, runs):
    ctx = Context()
    skills, skill_problems = skills_indicator(ctx, outcomes, runs)
    controls, unknown = controls_indicator(ctx)
    indicators = [skills, workflows_indicator(ctx, outcomes), controls, hooks_indicator(outcomes, runs),
                  agents_indicator(ctx, outcomes, runs), rules_indicator(ctx, outcomes),
                  scenarios_indicator(outcomes, runs), technologies_indicator(ctx), documents_indicator(),
                  cycle_indicator(ctx, skill_problems)]
    failed_tests = sorted(k for k, v in (outcomes or {}).items() if v == "FAIL")
    return {"indicators": indicators, "failed_tests": failed_tests, "unknown_controls": unknown,
            "tests_run": outcomes is not None, "session_runs": len(runs),
            "warning": "Ces indicateurs mesurent le dispositif, jamais la qualité du code produit dans un projet ; "
                       "une skill présente n'est pas une skill opérationnelle."}


def markdown(report):
    lines = ["# Indicateurs du framework de développement", "", report["warning"], "",
             "Tests unitaires : %s. Exécutions en session réelle prises en compte : %d." % (
                 "exécutés" if report["tests_run"] else "non exécutés (NOT_RUN ; --run-tests)", report["session_runs"]),
             "", "| Indicateur | Total | Présents | Vérifiés statiquement | Tests | Session réelle |",
             "|---|---|---|---|---|---|"]
    for item in report["indicators"]:
        lines.append("| %s | %d | %d | %d | %s | %s |" % (item["title"], item["total"], item["present"], item["static"],
                                                         item["tests"], item["session"]))
    for item in report["indicators"]:
        if item["notes"]:
            lines += ["", "## %s" % item["title"], ""] + ["- %s" % n for n in item["notes"]]
    if report["failed_tests"]:
        lines += ["", "## Tests en échec", ""] + ["- %s" % t for t in report["failed_tests"]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Indicateurs du framework de développement.")
    parser.add_argument("--run-tests", action="store_true", help="exécuter les tests unitaires concernés")
    parser.add_argument("--results", action="append", default=[], help="results.json de run_scenarios.py")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        runs = load_results(args.results)
    except (OSError, ValueError) as exc:
        print("résultats illisibles : %s" % exc, file=sys.stderr)
        return 2
    outcomes = run_tests(TEST_MODULES) if args.run_tests else None
    report = collect(outcomes, runs)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(markdown(report), end="")
    return 1 if report["failed_tests"] or report["unknown_controls"] else 0


if __name__ == "__main__":
    sys.exit(main())
