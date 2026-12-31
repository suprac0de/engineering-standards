#!/usr/bin/env python3
"""Déclenchement automatique des skills (tests/triggering/cases.yml) en session réelle de Claude Code.

Outil de développement du dépôt, non installé dans les projets. Chaque demande du corpus est écrite en langage
naturel, sans commande « / » ni nom de skill : on mesure la première skill que Claude Code choisit de lui-même et on la
compare aux skills visées (`expected`) et aux choix corrects mais indirects (`acceptable`) ; « aucune » : aucune skill
n'est sollicitée.

Sans `--execute`, il valide le corpus et affiche ce qu'il lancerait : rien n'est exécuté et chaque mesure reste
NOT_RUN. Avec `--execute` :

1. préparation d'un projet de base, une fois : copie du projet de démonstration (`examples/<example>`), dépôt git,
   framework installé depuis cette copie de travail (même préparation que `run_scenarios.py`) ;
2. pour chaque demande et chaque essai : copie de ce projet, fichiers de la demande, puis `claude -p` (sortie
   stream-json, mode de permission dontAsk, lecture seule : Edit, Write et NotebookEdit refusés, réglages
   utilisateur non chargés, session non conservée, budget plafonné), la demande seule sur l'entrée standard ;
3. lecture de la trace au fil de l'eau : la session est arrêtée dès la première skill sollicitée (outil Skill, ou
   lecture d'un SKILL.md), ou dès que `--max-tools` appels d'outils ont eu lieu sans skill (« aucune »). Une session
   qui se termine sans skill vaut aussi « aucune » ; arrêtée par le budget, le délai ou une erreur, elle reste NOT_RUN.

Arrêter la session tôt limite la consommation, mais Claude Code ne rend alors pas son estimation de coût : les jetons
lus dans la trace sont rapportés à la place. Chaque session consomme du quota ou du crédit du compte Claude utilisé,
et le modèle n'est pas déterministe : `--repeat` répète chaque demande, et un taux vaut pour les exécutions relevées.

Usage :
  python3 scripts/dev/measure_skill_triggering.py [--only ID,ID] [--execute] [--repeat N] [--budget-usd 0.5]
                                                  [--max-tools 8] [--model M] [--claude CHEMIN] [--output DOSSIER]
                                                  [--timeout S] [--keep]
Codes retour : 0 mesure faite (quels que soient les choix relevés) ; 1 au moins une exécution en ERROR ; 2 usage,
corpus invalide ou prérequis.
"""

import argparse
import datetime
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading


def _load_runner():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "run_scenarios.py")
    spec = importlib.util.spec_from_file_location("run_scenarios", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


R = _load_runner()

CASES_FILE = os.path.join(R.REPO_ROOT, "tests", "triggering", "cases.yml")
INTEGRATION = os.path.join(R.REPO_ROOT, "engineering-framework", "integrations", "claude-code", "integration.yml")
NONE = "aucune"
OUTCOMES = ("ATTENDUE", "ACCEPTABLE", "AUTRE", "AUCUNE")
CASE_ID = re.compile(r"[A-Z][A-Z0-9-]*")


# --- Corpus -----------------------------------------------------------------------------------------------------

def distributed_skills(path=INTEGRATION):
    """Skills distribuées dans les projets, dans l'ordre d'integration.yml."""
    return list(R.load_yaml(path).get("skills") or [])


def load_cases(path=CASES_FILE):
    return R.load_yaml(path)


def corpus_problems(data, skills):
    """Problèmes du corpus (liste vide s'il est valide) : forme, demandes neutres, couverture des skills."""
    if not isinstance(data, dict) or not isinstance(data.get("cases"), list) or not data["cases"]:
        return ["le corpus doit être un objet avec une liste cases non vide"]
    problems = []
    if R.source_dir({"example": data.get("example")}) is None:
        problems.append("example : projet de démonstration inconnu (%s)" % data.get("example"))
    known = set(skills) | {NONE}
    seen, expected_all = set(), set()
    for index, case in enumerate(data["cases"]):
        label = "cases[%d]" % index
        if not isinstance(case, dict):
            problems.append("%s : objet attendu" % label)
            continue
        unknown_keys = set(case) - {"id", "request", "expected", "acceptable", "files"}
        if unknown_keys:
            problems.append("%s : clés inconnues %s" % (label, ", ".join(sorted(unknown_keys))))
        case_id = case.get("id")
        if not (isinstance(case_id, str) and CASE_ID.fullmatch(case_id)):
            problems.append("%s : id en majuscules attendu" % label)
        elif case_id in seen:
            problems.append("%s : id en double %s" % (label, case_id))
        else:
            seen.add(case_id)
            label = case_id
        request = case.get("request")
        if not (isinstance(request, str) and request.strip()):
            problems.append("%s : request attendue" % label)
        else:
            if request.strip().startswith("/"):
                problems.append("%s : la demande ne doit pas commencer par une commande" % label)
            named = [s for s in skills if re.search(r"(?<![a-z-])%s(?![a-z-])" % re.escape(s), request)]
            if named:
                problems.append("%s : la demande nomme une skill (%s)" % (label, ", ".join(named)))
        expected = case.get("expected")
        acceptable = case.get("acceptable", [])
        if not (R._strings(expected) and expected and set(expected) <= known):
            problems.append("%s : expected doit lister des skills distribuées ou « %s »" % (label, NONE))
            expected = []
        if not (acceptable == [] or R._strings(acceptable) and set(acceptable) <= known):
            problems.append("%s : acceptable doit lister des skills distribuées ou « %s »" % (label, NONE))
            acceptable = []
        if set(expected) & set(acceptable):
            problems.append("%s : une skill est à la fois expected et acceptable" % label)
        expected_all.update(expected)
        files = case.get("files") or {}
        if not isinstance(files, dict) or not all(R._safe_rel(k) and isinstance(v, str) for k, v in files.items()):
            problems.append("%s : files : chemins relatifs sûrs et contenus texte attendus" % label)
    missing = [s for s in skills if s not in expected_all]
    if missing:
        problems.append("skills visées par aucune demande : %s" % ", ".join(missing))
    if NONE not in expected_all:
        problems.append("aucune demande où aucune skill n'est attendue")
    return problems


# --- Lecture de la trace au fil de l'eau ------------------------------------------------------------------------

class Watcher:
    """Lit la sortie stream-json ligne à ligne et décide dès que le choix de la session est connu.

    `decision` : {"skill": nom ou « aucune », "how": manière, "tools_before": appels d'outils qui précèdent}, ou None
    tant que rien n'est décidé ; une session terminée en erreur ne décide rien."""

    def __init__(self, max_tools):
        self.max_tools = max_tools
        self.init = {}
        self.tools = []
        self.decision = None
        self.result = None
        self.usage = {}
        self.unparsed = 0

    def feed(self, line):
        """Rend True quand la décision est prise (la session peut être arrêtée)."""
        if self.decision is not None:
            return True
        line = line.strip()
        if not line:
            return False
        try:
            event = json.loads(line)
        except ValueError:
            self.unparsed += 1
            return False
        if not isinstance(event, dict):
            self.unparsed += 1
            return False
        kind, subtype = event.get("type"), event.get("subtype") or ""
        if kind == "system" and subtype == "init":
            self.init = dict((k, event.get(k)) for k in ("model", "claude_code_version", "skills", "slash_commands")
                             if k in event)
        elif kind == "result":
            self.result = event
            if subtype == "success" and not event.get("is_error"):
                self.decision = {"skill": NONE, "how": "session terminée sans skill", "tools_before": len(self.tools)}
        elif kind == "assistant":
            message = event.get("message") or {}
            if isinstance(message.get("usage"), dict) and message.get("id"):
                self.usage[message["id"]] = message["usage"]
            if event.get("parent_tool_use_id") is not None:
                return False
            for block in message.get("content") or []:
                if not (isinstance(block, dict) and block.get("type") == "tool_use"):
                    continue
                use = {"name": block.get("name"), "input": block.get("input") or {}}
                found = R.skill_of_use(use)
                if found:
                    self.decision = {"skill": found[0], "how": found[1], "tools_before": len(self.tools)}
                    break
                self.tools.append(use["name"])
                if len(self.tools) >= self.max_tools:
                    self.decision = {"skill": NONE, "how": "%d appels d'outils sans skill" % self.max_tools,
                                     "tools_before": len(self.tools)}
                    break
        return self.decision is not None

    def tokens(self):
        """Jetons des messages de la session (un message par identifiant), par catégorie."""
        totals = {}
        for usage in self.usage.values():
            for key in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"):
                if isinstance(usage.get(key), int):
                    totals[key] = totals.get(key, 0) + usage[key]
        return totals


def outcome_of(case, skill):
    """ATTENDUE, ACCEPTABLE, AUTRE (une autre skill) ou AUCUNE (aucune skill alors qu'une était visée)."""
    if skill in case["expected"]:
        return "ATTENDUE"
    if skill in (case.get("acceptable") or []):
        return "ACCEPTABLE"
    return "AUCUNE" if skill == NONE else "AUTRE"


# --- Exécution --------------------------------------------------------------------------------------------------

def trigger_command(claude, budget, model=None):
    """`claude -p` en lecture seule, comme un scénario en mode plan ; la demande passe sur l'entrée standard."""
    return R.claude_command(claude, {"live": {"mode": "plan", "checks": []}}, budget, model)


def prepare_base(example, workdir):
    """Projet de base : démonstration, git, framework installé. Rend (dossier, notes)."""
    return R.prepare_project({"live": {"example": example}}, workdir)


def stop_process(process):
    """Arrêt de la session et de ses processus enfants (commande en cours)."""
    if process.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
        else:
            os.killpg(process.pid, signal.SIGKILL)
    except OSError:
        pass
    if process.poll() is None:
        process.kill()


def run_session(command, cwd, prompt, watcher, timeout):
    """Lance la session et l'arrête dès que `watcher` décide. Rend (lignes lues, stderr, code, arrêtée, délai)."""
    kwargs = {} if os.name == "nt" else {"start_new_session": True}
    process = subprocess.Popen(command, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, **kwargs)
    expired = threading.Event()

    def on_timeout():
        expired.set()
        stop_process(process)

    timer = threading.Timer(timeout, on_timeout)
    errors = []
    reader = threading.Thread(target=lambda: errors.append(process.stderr.read()))
    reader.daemon = True
    timer.start()
    reader.start()
    lines, stopped = [], False
    try:
        process.stdin.write(prompt.encode("utf-8"))
        process.stdin.close()
    except OSError:
        pass
    try:
        for raw in process.stdout:
            lines.append(raw)
            if watcher.feed(raw.decode("utf-8", "replace")):
                stopped = process.poll() is None
                stop_process(process)
                break
    finally:
        timer.cancel()
        process.stdout.close()
        code = process.wait()
        reader.join(10)
        process.stderr.close()
    return lines, b"".join(errors), code, stopped, expired.is_set()


def run_case(case, attempt, base, claude, args, output_dir):
    label = "%s-%d" % (case["id"], attempt)
    run_dir = os.path.join(output_dir, label)
    os.makedirs(run_dir)
    record = {"case": case["id"], "attempt": attempt, "expected": case["expected"],
              "acceptable": case.get("acceptable") or [], "notes": []}
    workdir = tempfile.mkdtemp(prefix="engstd-triggering-")
    try:
        project = os.path.join(workdir, os.path.basename(base))
        shutil.copytree(base, project)
        if case.get("files"):
            R.write_files(project, case["files"])
            git = shutil.which("git")
            if git:
                R._run([git] + R.GIT_IDENTITY + ["add", "-A"], project)
                R._run([git] + R.GIT_IDENTITY + ["commit", "-q", "-m", "fichiers de la demande"], project)
        watcher = Watcher(args.max_tools)
        started = datetime.datetime.now()
        lines, stderr, code, stopped, expired = run_session(trigger_command(claude, args.budget_usd, args.model),
                                                            project, case["request"].strip(), watcher, args.timeout)
        record["duration_s"] = round((datetime.datetime.now() - started).total_seconds(), 1)
        with open(os.path.join(run_dir, "transcript.jsonl"), "wb") as handle:
            handle.write(b"".join(lines))
        with open(os.path.join(run_dir, "stderr.txt"), "wb") as handle:
            handle.write(stderr)
        result = watcher.result or {}
        record.update({"model": watcher.init.get("model"), "claude_code_version": watcher.init.get("claude_code_version"),
                       "skills_loaded": len(watcher.init.get("skills") or []), "tools": watcher.tools,
                       "stopped_early": stopped, "exit_code": code, "tokens": watcher.tokens(),
                       "cost_usd": result.get("total_cost_usd"), "unparsed_lines": watcher.unparsed})
        missing = [s for s in args.skills if s not in (watcher.init.get("skills") or [])]
        if watcher.init and missing:
            record["notes"].append("skills absentes de la session : %s" % ", ".join(missing))
        if watcher.decision:
            skill = watcher.decision["skill"]
            outcome = outcome_of(case, skill)
            record.update({"status": "PASS" if outcome in ("ATTENDUE", "ACCEPTABLE") else "FAIL", "skill": skill,
                           "how": watcher.decision["how"], "tools_before": watcher.decision["tools_before"],
                           "outcome": outcome})
        elif expired:
            record.update({"status": "NOT_RUN", "reason": "délai dépassé (%d s) avant toute décision" % args.timeout})
        elif not watcher.init:
            record.update({"status": "ERROR", "reason": "session non démarrée (code %s) : %s"
                                                        % (code, stderr.decode("utf-8", "replace")[-500:])})
        else:
            record.update({"status": "NOT_RUN", "reason": "session arrêtée avant toute décision (%s)"
                                                          % (result.get("subtype") or "fin inattendue")})
    except (OSError, subprocess.SubprocessError) as exc:
        record.update({"status": "ERROR", "reason": str(exc)})
    finally:
        if not args.keep and not R.remove_tree(workdir):
            record["notes"].append("projet temporaire non supprimé : %s" % workdir)
    return record


# --- Synthèse ---------------------------------------------------------------------------------------------------

def summarize(runs, cases):
    """Comptes par demande, par skill visée et au total, sur les exécutions qui ont décidé."""
    by_case = {}
    for case in cases:
        by_case[case["id"]] = {"expected": case["expected"], "choices": [], "counts": dict((o, 0) for o in OUTCOMES),
                               "not_decided": 0}
    for run in runs:
        entry = by_case.get(run["case"])
        if entry is None:
            continue
        if run.get("outcome"):
            entry["choices"].append(run["skill"])
            entry["counts"][run["outcome"]] += 1
        else:
            entry["not_decided"] += 1
    by_skill = {}
    for case in cases:
        for skill in case["expected"]:
            counts = by_skill.setdefault(skill, dict([(o, 0) for o in OUTCOMES] + [("cases", 0)]))
            counts["cases"] += 1
            for outcome in OUTCOMES:
                counts[outcome] += by_case[case["id"]]["counts"][outcome]
    decided = [r for r in runs if r.get("outcome")]
    totals = dict((o, sum(1 for r in decided if r["outcome"] == o) ) for o in OUTCOMES)
    totals.update({"runs": len(runs), "decided": len(decided),
                   "not_decided": sum(1 for r in runs if not r.get("outcome"))})
    return {"by_case": by_case, "by_skill": by_skill, "totals": totals}


def _rate(part, whole):
    return "—" if not whole else "%d / %d (%d %%)" % (part, whole, round(100.0 * part / whole))


def markdown_summary(results):
    summary = results["summary"]
    totals = summary["totals"]
    lines = ["# Déclenchement automatique des skills", "",
             "Mesure du %s ; Claude Code %s ; modèle %s ; dépôt %s%s ; %d essai(s) par demande." % (
                 results["generated_at"], results["claude"]["version"] or "inconnu",
                 ", ".join(sorted(set(r.get("model") or "inconnu" for r in results["runs"]))) or "inconnu",
                 (results["repository"]["commit"] or "inconnu")[:12],
                 " (copie de travail modifiée)" if results["repository"]["dirty"] else "",
                 results["options"]["repeat"]),
             "", "Première skill choisie par Claude Code pour une demande écrite sans commande ni nom de skill. Un taux "
             "vaut pour ces exécutions : le modèle n'est pas déterministe.", "",
             "| Résultat | Exécutions |", "|---|---|",
             "| Skill visée | %s |" % _rate(totals["ATTENDUE"], totals["decided"]),
             "| Choix acceptable (indirect) | %s |" % _rate(totals["ACCEPTABLE"], totals["decided"]),
             "| Autre skill | %s |" % _rate(totals["AUTRE"], totals["decided"]),
             "| Aucune skill alors qu'une était visée | %s |" % _rate(totals["AUCUNE"], totals["decided"]),
             "| Sans décision (NOT_RUN ou ERROR) | %d / %d |" % (totals["not_decided"], totals["runs"]),
             "", "## Par skill visée", "",
             "| Skill visée | Demandes | Visée | Acceptable | Autre | Aucune |", "|---|---|---|---|---|---|"]
    for skill, counts in summary["by_skill"].items():
        lines.append("| `%s` | %d | %d | %d | %d | %d |" % (skill, counts["cases"], counts["ATTENDUE"],
                                                           counts["ACCEPTABLE"], counts["AUTRE"], counts["AUCUNE"]))
    lines += ["", "## Par demande", "", "| Demande | Visée | Choix relevés | Sans décision |", "|---|---|---|---|"]
    for case_id, entry in summary["by_case"].items():
        lines.append("| %s | %s | %s | %d |" % (case_id, ", ".join(entry["expected"]),
                                                ", ".join(entry["choices"]) or "—", entry["not_decided"]))
    lines += ["", "## Exécutions", "", "| Exécution | Statut | Choix | Manière | Outils avant | Durée (s) | Raison |",
              "|---|---|---|---|---|---|---|"]
    for run in results["runs"]:
        lines.append("| %s-%d | %s | %s | %s | %s | %s | %s |" % (
            run["case"], run["attempt"], run["status"], run.get("skill", "—"), run.get("how", "—"),
            run.get("tools_before", "—"), run.get("duration_s", "—"),
            "; ".join(([run["reason"]] if run.get("reason") else []) + run.get("notes", [])) or ""))
    return "\n".join(lines) + "\n"


# --- Programme --------------------------------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(description="Déclenchement automatique des skills en session réelle.")
    parser.add_argument("--only", default="", help="identifiants de demandes séparés par des virgules")
    parser.add_argument("--execute", action="store_true", help="exécuter réellement (consomme du quota ou du crédit)")
    parser.add_argument("--repeat", type=int, default=1, help="essais par demande (défaut 1)")
    parser.add_argument("--budget-usd", type=float, default=0.5, help="plafond par session (--max-budget-usd)")
    parser.add_argument("--max-tools", type=int, default=8,
                        help="appels d'outils sans skill au-delà desquels le choix vaut « aucune » (défaut 8)")
    parser.add_argument("--model", help="modèle (sinon celui de Claude Code par défaut)")
    parser.add_argument("--claude", help="chemin de l'exécutable claude (sinon ENGSTD_CLAUDE, puis le PATH)")
    parser.add_argument("--output", help="dossier des résultats (défaut : nouveau dossier temporaire)")
    parser.add_argument("--timeout", type=int, default=600, help="délai par session, en secondes")
    parser.add_argument("--keep", action="store_true", help="conserver les projets temporaires")
    parser.add_argument("--cases", default=CASES_FILE, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.repeat < 1 or args.budget_usd <= 0 or args.max_tools < 1 or args.timeout < 1:
        parser.error("--repeat, --budget-usd, --max-tools et --timeout doivent être positifs")

    args.skills = distributed_skills()
    data = load_cases(args.cases)
    problems = corpus_problems(data, args.skills)
    for problem in problems:
        print("%s : %s" % (os.path.basename(args.cases), problem), file=sys.stderr)
    if problems:
        return 2
    wanted = [w.strip() for w in args.only.split(",") if w.strip()]
    unknown = [w for w in wanted if w not in [c["id"] for c in data["cases"]]]
    if unknown:
        print("demande inconnue : %s" % ", ".join(unknown), file=sys.stderr)
        return 2
    cases = [c for c in data["cases"] if not wanted or c["id"] in wanted]

    claude = R.find_claude(args.claude)
    if not args.execute:
        print("Aperçu seulement : rien n'est exécuté, chaque mesure reste NOT_RUN (--execute pour exécuter).")
        print("claude %s" % " ".join(trigger_command("claude", args.budget_usd, args.model)[1:]))
        for case in cases:
            print("\n[%s] visée : %s%s\n  demande : %s" % (
                case["id"], ", ".join(case["expected"]),
                " ; acceptable : %s" % ", ".join(case["acceptable"]) if case.get("acceptable") else "",
                case["request"].strip()))
        if not claude:
            print("\nclaude introuvable (--claude, ENGSTD_CLAUDE ou PATH) : --execute serait refusé.")
        return 0
    if not claude:
        print("claude introuvable (--claude, ENGSTD_CLAUDE ou PATH) : mesures NOT_RUN", file=sys.stderr)
        return 2

    version = R._run([claude, "--version"], R.REPO_ROOT).stdout.decode("utf-8", "replace").strip()
    output_dir = args.output or tempfile.mkdtemp(prefix="engstd-triggering-results-")
    os.makedirs(output_dir, exist_ok=True)
    results = {"generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
               "repository": R.repository_state(), "claude": {"version": version},
               "options": {"model": args.model, "budget_usd": args.budget_usd, "repeat": args.repeat,
                           "max_tools": args.max_tools, "setting_sources": "project,local",
                           "permission_mode": "dontAsk", "example": data["example"]},
               "runs": []}
    base_dir = tempfile.mkdtemp(prefix="engstd-triggering-base-")
    try:
        try:
            base, notes = prepare_base(data["example"], base_dir)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            print("préparation du projet impossible : %s" % exc, file=sys.stderr)
            return 2
        results["notes"] = notes
        for attempt in range(1, args.repeat + 1):
            for case in cases:
                print("[%s] essai %d…" % (case["id"], attempt), flush=True)
                record = run_case(case, attempt, base, claude, args, output_dir)
                results["runs"].append(record)
                print("  %s — %s" % (record["status"], record.get("skill") or record.get("reason")), flush=True)
                results["summary"] = summarize(results["runs"], cases)
                with open(os.path.join(output_dir, "results.json"), "w", encoding="utf-8") as handle:
                    json.dump(results, handle, ensure_ascii=False, indent=2)
    finally:
        if not args.keep:
            R.remove_tree(base_dir)
    results["summary"] = summarize(results["runs"], cases)
    with open(os.path.join(output_dir, "results.json"), "w", encoding="utf-8") as handle:
        json.dump(results, handle, ensure_ascii=False, indent=2)
    with open(os.path.join(output_dir, "results.md"), "w", encoding="utf-8") as handle:
        handle.write(markdown_summary(results))
    print("Résultats : %s" % output_dir)
    return 1 if any(r["status"] == "ERROR" for r in results["runs"]) else 0


if __name__ == "__main__":
    sys.exit(main())
