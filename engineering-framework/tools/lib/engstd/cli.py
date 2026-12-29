"""Interface en ligne de commande `engstd`.

Codes retour :
  0  GO ou GO_WITH_CONDITIONS (ou commande réussie)
  1  NO_GO, ou validation / fitness / exceptions en échec
  2  erreur d'usage ou de configuration
  3  INSUFFICIENT_EVIDENCE
"""

import argparse
import datetime
import json
import os
import sys

from . import ENGINE_VERSION, claude_settings
from .catalog import load_catalog, summarize
from .errors import ConfigError, DependencyError, EngstdError
from .evaluate import audit_focus, decide, evaluate_controls
from .fitness import FitnessConfigError, run_fitness
from .gates import DRY_RUN_REASON, Gate
from .installation import notice as installation_notice
from .maturity import assess as assess_maturity
from .paths import ProjectPaths, framework_version
from .profile import Profile
from .projectfiles import load_approvals, load_evaluations, load_findings, load_validated
from .render_md import render_markdown
from .render_sarif import render_sarif
from .report import KINDS, build_report, validate_report, write_report
from .routing import SIZES, route
from .session import Session
from .yamlio import dump_json, load_json, write_text

EXIT = {"GO": 0, "GO_WITH_CONDITIONS": 0, "NO_GO": 1, "INSUFFICIENT_EVIDENCE": 3}


def _date(text):
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError("date ISO attendue (AAAA-MM-JJ) : %s" % text)


def _formats(text):
    values = [v.strip() for v in text.split(",") if v.strip()]
    for value in values:
        if value not in ("md", "json", "sarif"):
            raise argparse.ArgumentTypeError("format inconnu : %s (md, json, sarif)" % value)
    return values


def _print(text=""):
    sys.stdout.write(text + "\n")


def _session(args):
    return Session(project=args.project, framework=args.framework, policy=getattr(args, "policy", None),
                   as_of=getattr(args, "as_of", None), language=args.lang,
                   exceptions_file=getattr(args, "exceptions", None))


# -- commandes ------------------------------------------------------------------------------------

def cmd_version(args):
    paths = ProjectPaths(args.project, args.framework)
    _print("engstd %s — framework %s (%s)" % (ENGINE_VERSION, framework_version(paths.framework_root) or "version inconnue", paths.framework_root))
    return 0


def cmd_validate(args):
    paths = ProjectPaths(args.project, args.framework)
    catalog = load_catalog(paths.framework_root)
    if args.json:
        _print(json.dumps({"errors": [i._asdict() for i in catalog.errors], "warnings": [i._asdict() for i in catalog.warnings],
                           "summary": summarize(catalog)}, ensure_ascii=False, indent=2))
    else:
        for issue in catalog.issues:
            _print("%s  %s : %s" % ("ERREUR " if issue.level == "error" else "ALERTE ", issue.location, issue.message))
        summary = summarize(catalog)
        _print("Contrôles : %s" % ", ".join("%s %d" % (source, counts["total"]) for source, counts in sorted(summary.items())))
        _print("Packs : %s" % ", ".join("%s (%s)" % (pid, p["status"]) for pid, p in sorted(catalog.packs.items())))
        _print("Profils : %s" % ", ".join(sorted(catalog.profiles)))
        _print("Checks : %d — politiques : %s" % (len(catalog.checks), ", ".join(sorted(catalog.policies))))
        _print("%d erreur(s), %d avertissement(s)" % (len(catalog.errors), len(catalog.warnings)))
    if catalog.errors or (args.strict and catalog.warnings):
        return 1
    return 0


def cmd_detect(args):
    session = _session(args)
    data = {"project_root": session.paths.project_root, "detection": session.detection,
            "profile": {"path": session.paths.rel(session.paths.profile), "exists": session.profile.exists,
                        "format": session.profile.version},
            "risk": session.risk, "policy": {"id": session.policy["id"], "source": session.policy_source}}
    if args.json:
        _print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    detection = session.detection
    _print("Projet : %s" % session.paths.project_root)
    _print("Profil : %s (%s)" % (data["profile"]["path"], ("format %s" % session.profile.version) if session.profile.exists else "absent"))
    _print("Composants :")
    if not detection["components"]:
        _print("  aucune technologie reconnue")
    for c in detection["components"]:
        versions = ", ".join("%s %s (%s)" % (k, v, c["version_support"].get(k, "?")) for k, v in sorted(c["versions"].items())) or "versions non détectées"
        extra = (" — %s" % c["package_manager"]) if c.get("package_manager") else ""
        _print("  - %s [%s, pack %s] : %s%s" % (c["path"], c["component"], c["pack_status"], versions, extra))
        if c["submodules"]:
            _print("      sous-modules : %s" % ", ".join(c["submodules"]))
    _print("CI : %s" % (", ".join("%s (%s)" % (s["system"], s["file"]) for s in detection["ci"]) or "aucune"))
    _print("Indices de fonctionnalités : %s" % (", ".join("%s (%s)" % (k, ", ".join(v[:3])) for k, v in sorted(detection["feature_hints"].items())) or "aucun"))
    _print("Niveau de risque : %s — politique %s (%s)" % (session.risk["tier"], session.policy["id"], session.policy_source))
    for warning in detection["warnings"]:
        _print("  ! %s" % warning)
    return 0


def cmd_controls(args):
    session = _session(args)
    entries = [e for e in session.selection if args.all or e["applicable"]]
    if args.domain:
        entries = [e for e in entries if e["domain"] == args.domain]
    if args.json:
        _print(json.dumps({"risk": session.risk, "warnings": session.selection_warnings, "controls": entries}, ensure_ascii=False, indent=2))
        return 0
    _print("Niveau de risque : %s" % session.risk["tier"])
    if args.explain:
        for reason in session.risk["reasons"]:
            _print("  · %s" % reason)
        for assumption in session.risk["assumptions"]:
            _print("  ? %s" % assumption)
    for warning in session.selection_warnings:
        _print("  ! %s" % warning)
    applicable = len([e for e in session.selection if e["applicable"]])
    _print("%d contrôle(s) applicable(s) sur %d" % (applicable, len(session.selection)))
    for entry in entries:
        mark = "APPLICABLE" if entry["applicable"] else "non applicable"
        _print("[%s] %s (%s, %s) — %s" % (mark, entry["id"], entry["severity"], entry["verification_mode"], entry["title"]))
        if args.explain:
            _print("    pourquoi : %s" % entry["justification"])
            for assumption in entry["assumptions"]:
                _print("    hypothèse : %s" % assumption)
    return 0


def _split_values(values):
    """Valeurs d'une option répétable, chacune pouvant être une liste séparée par des virgules."""
    result = []
    for value in values or []:
        result.extend(v.strip() for v in value.split(",") if v.strip())
    return result


def _route_list(routing):
    _print("Tailles :")
    for size in routing["sizes"]:
        _print("  %-9s %s" % (size["id"], size["description"]))
    _print("Types de tâche :")
    for task in routing["task_types"]:
        minimum = (" (taille minimale : %s)" % task["min_size"]) if task.get("min_size") else ""
        _print("  %-21s %s%s" % (task["id"], task["title"], minimum))
    _print("Signaux :")
    for signal in routing["signals"]:
        minimum = (" (taille minimale : %s)" % signal["min_size"]) if signal.get("min_size") else ""
        _print("  %-21s %s%s" % (signal["id"], signal["title"], minimum))
    _print("Angles de challenge (skill %s) : %s" % (routing["challenges"]["skill"], ", ".join(routing["challenges"]["angles"])))
    _print("Agents proposés (facultatifs) :")
    for agent in routing["agents"]:
        _print("  %-21s à partir de la taille %s : %s" % (agent["id"], agent["min_size"], agent["usage"]))


def cmd_route(args):
    if args.list:
        catalog = load_catalog(ProjectPaths(args.project, args.framework).framework_root)
        if catalog.errors or catalog.routing is None:
            raise ConfigError("catalogue invalide (%d erreur(s)) : exécuter `engstd validate`" % len(catalog.errors))
        if args.json:
            _print(json.dumps({key: catalog.routing[key] for key in ("sizes", "task_types", "signals", "challenges",
                                                                     "agents", "technologies")},
                              ensure_ascii=False, indent=2))
        else:
            _route_list(catalog.routing)
        return 0
    if not args.type or not args.size:
        raise ConfigError("--type et --size sont obligatoires (ou --list pour la liste des valeurs)")
    session = _session(args)
    result = route(session.catalog.routing, args.type, args.size, _split_values(args.signal),
                   components=_split_values(args.component) or None, detection=session.detection,
                   selection=session.selection)
    if args.json:
        _print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    cls = result["classification"]
    requested = "" if cls["size"] == cls["size_requested"] else " (demandée : %s)" % cls["size_requested"]
    _print("Classification : %s — %s, taille %s%s" % (cls["type"], cls["type_title"], cls["size"], requested))
    for reason in cls["size_reasons"]:
        _print("  · %s" % reason)
    _print("Signaux : %s" % (", ".join(cls["signals"]) or "aucun"))
    workflow = session.paths.rel(os.path.join(session.paths.framework_root, result["workflow"]["file"]))
    if result["workflow"]["follow"]:
        _print("Workflow : %s" % workflow)
    else:
        _print("Workflow : non requis pour une tâche triviale (règles de CLAUDE.md) — référence : %s" % workflow)

    def items(title, entries, empty):
        _print("%s :" % title)
        if not entries:
            _print("  %s" % empty)
        for entry in entries:
            _print("  - %s" % entry["id"] + (" — %s" % "; ".join(entry["reasons"]) if args.explain else ""))

    _print("Skills à invoquer (outil Skill), chacune à l'étape du workflow qui la cite :")
    if not result["skills"]:
        _print("  aucune skill de développement")
    for skill in result["skills"]:
        optional = (" (facultative à cette taille : la rule %s en porte l'essentiel)" % skill["rule"]
                    if skill["invocation"] == "optional" else "")
        _print("  - %s%s" % (skill["id"], optional) + (" — %s" % "; ".join(skill["reasons"]) if args.explain else ""))
    if result["skills"]:
        _print("  Une skill de cette liste non invoquée est signalée dans le compte rendu, avec sa raison.")
    _print("Skills technologiques :")
    if not result["technology_skills"]:
        _print("  aucune")
    for tech in result["technology_skills"]:
        where = (" — %s" % ", ".join(tech["paths"])) if tech["paths"] else ""
        condition = "" if tech["applies"] == "yes" else " (si le changement touche ce code)"
        _print("  - %s [%s, %s]%s%s" % (tech["id"], tech["component"], tech["pack"], condition, where))
        if args.explain:
            _print("      pourquoi : %s" % tech["reason"])
    items("Angles de challenge pendant le développement (skill %s)" % result["challenge_skill"], result["challenges"],
          "aucun pour une tâche triviale" if cls["size"] == "trivial" else "aucun")
    _print("Agents proposés (facultatifs ; sinon dans la conversation principale) :")
    if not result["agents"]:
        _print("  aucun")
    for agent in result["agents"]:
        _print("  - %s : %s" % (agent["id"], agent["usage"]) + (" — %s" % "; ".join(agent["reasons"]) if args.explain else ""))
    items("Audits recommandés en fin de tâche (revue indépendante, jamais par l'implémenteur)", result["audits"], "aucun")
    _print("Contrôles à garder en vue :")
    if not result["controls"]:
        _print("  aucun contrôle désigné par les signaux")
    for control in result["controls"]:
        state = {True: "applicable", False: "non applicable au projet", None: "applicabilité inconnue"}[control["applicable"]]
        _print("  - %s [%s] %s" % (control["id"], state, control["title"] or "")
               + (" — %s" % control["reason"] if args.explain else ""))
    _print("Points de décision humaine :")
    if not result["human_checkpoints"]:
        _print("  aucun en plus des règles générales (opérations destructives, sécurité, architecture)")
    for text in result["human_checkpoints"]:
        _print("  - %s" % text)
    if result["warnings"]:
        _print("Avertissements :")
    for warning in result["warnings"]:
        _print("  ! %s" % warning)
    return 0


def _load_inputs(args, session):
    evaluations, warnings = load_evaluations(args.evaluations, session.paths.framework_root, session.catalog)
    findings = load_findings(args.findings, session.paths.framework_root)
    for finding in findings:
        if finding.get("control_id") and finding["control_id"] not in session.catalog.controls:
            warnings.append("finding %s : contrôle inconnu %s" % (finding["id"], finding["control_id"]))
    return evaluations, findings, warnings


def _emit(session, args, report, directory):
    errors = validate_report(report, session.paths.framework_root)
    if errors:
        raise EngstdError("rapport non conforme au schéma (anomalie du moteur) : %s" % "; ".join(errors[:5]))
    written = write_report(report, directory, args.format, session.catalog, session.redactor)
    verdict = report["verdict"]
    _print("Verdict : %s" % verdict["decision"])
    _print(report["summary"]["executive"])
    for title, items in (("Bloquant", verdict["blocking"]), ("Preuve manquante", verdict["missing_evidence"])):
        for item in items[:15]:
            _print("  - %s : %s" % (title, item))
    _print("Rapport : %s" % ", ".join(session.paths.rel(p) for p in written))
    return EXIT[verdict["decision"]]


def _print_simulation(results):
    """`gate --dry-run` : ce que le gate ferait. Ni verdict ni rapport : rien n'a été vérifié."""
    planned = [r for r in results if r["reason"] == DRY_RUN_REASON]
    missing = [r for r in results if r["status"] == "NOT_RUN" and r["reason"] != DRY_RUN_REASON]
    skipped = [r for r in results if r["status"] == "NOT_APPLICABLE"]
    internal = [r for r in results if r not in planned and r not in missing and r not in skipped]
    _print("Simulation (--dry-run) : aucune commande exécutée, aucun rapport écrit, aucun verdict.")
    _print("Commandes que le gate lancerait (%d) :" % len(planned))
    for r in planned:
        _print("  - %s [%s] : %s" % (r["id"], r["workdir"], " ".join(r["command"]) if r["command"] else "vérification interne du moteur"))
    if internal:
        _print("Vérifications internes, sans outil (%d) : %s" % (len(internal), ", ".join(r["id"] for r in internal)))
    if missing:
        _print("Resteraient NOT_RUN (%d) :" % len(missing))
        for r in missing:
            _print("  - %s : %s" % (r["id"], r["reason"]))
    if skipped:
        _print("Sans objet pour ce projet (%d) : %s" % (len(skipped), ", ".join(r["id"] for r in skipped)))
    return 0


def cmd_gate(args):
    session = _session(args)
    evaluations, extra_findings, warnings = _load_inputs(args, session)
    directory = session.new_report_dir("quality-gate", args.out, create=not args.dry_run)
    gate = Gate(session.paths, session.catalog, session.detection, session.selection_ctx, session.policy,
                session.project_gates, session.exceptions, session.redactor, directory, session.now,
                dry_run=args.dry_run, only=args.only)
    results = gate.run()
    if args.only and not results:
        raise ConfigError("--only ne correspond à aucun check : %s" % ", ".join(args.only))
    if args.dry_run:
        return _print_simulation(results)
    tool_findings = [f for r in results for f in r["findings"]]
    findings = tool_findings + extra_findings
    controls = evaluate_controls(session.selection, results, evaluations, findings, "automated")
    verdict = decide(controls, findings, session.exceptions, session.policy, "quality-gate", commit=session.git["commit"])
    limitations = list(warnings) + gate.notes
    if args.only:
        limitations.append("exécution partielle (--only %s) : seuls les contrôles des checks sélectionnés sont évalués" % " ".join(args.only))
    report = build_report(session, "quality-gate", "Quality gate automatisé du dépôt (état du répertoire de travail).",
                          "automated", results, controls, findings, verdict, limitations=limitations)
    return _emit(session, args, report, directory)


def _audit(args, kind, with_maturity):
    session = _session(args)
    evaluations, extra_findings, warnings = _load_inputs(args, session)
    check_results, tool_findings = [], []
    if args.gate_result:
        gate_report = load_json(args.gate_result)
        if gate_report.get("kind") != "quality-gate":
            raise ConfigError("%s n'est pas un rapport de quality gate" % args.gate_result)
        check_results = gate_report["checks"]
        tool_findings = [f for f in gate_report["findings"] if f.get("source") == "tool"]
        gate_commit = (gate_report.get("project") or {}).get("commit")
        if gate_commit and session.git["commit"] and gate_commit != session.git["commit"]:
            warnings.append("le quality gate repris (%s) porte sur un autre commit que le dépôt actuel" % gate_commit[:12])
    findings = tool_findings + extra_findings
    mode, focus, focus_label = audit_focus(kind, getattr(args, "domain", None), getattr(args, "control", None))
    _check_focus(session, args)
    controls = evaluate_controls(session.selection, check_results, evaluations, findings, mode, focus)
    if mode == "evidence":
        skipped = [c for c in controls if c["applicable"] and not c["in_scope"]]
        if skipped:
            warnings.append("%d contrôle(s) applicable(s) non examiné(s) : revue limitée au changement, sans valeur pour "
                            "l'état global du projet" % len(skipped))
    elif focus is not None:
        outside = [c for c in controls if c["applicable"] and not c["in_scope"]]
        if outside:
            warnings.append("%d contrôle(s) applicable(s) hors du périmètre de cet audit (%s)" % (len(outside), focus_label))
    approvals = load_approvals(session.paths.approvals, session.paths.framework_root)
    verdict = decide(controls, findings, session.exceptions, session.policy, kind, approvals, session.git["commit"])
    maturity = assess_maturity(controls, session.catalog, session.catalog.maturity_model) if with_maturity else None
    executive = None
    if args.summary_file:
        with open(args.summary_file, "r", encoding="utf-8") as handle:
            executive = handle.read().strip()
    directory = session.new_report_dir(kind, args.out)
    report = build_report(session, kind, args.scope or "Évaluation de l'état courant du projet.", mode, check_results,
                          controls, findings, verdict, approvals=approvals, maturity=maturity, executive=executive,
                          limitations=warnings, focus=focus_label)
    return _emit(session, args, report, directory)


def _check_focus(session, args):
    for domain in getattr(args, "domain", None) or []:
        if domain not in session.catalog.domains:
            raise ConfigError("--domain : domaine inconnu %s (connus : %s)" % (domain, ", ".join(sorted(session.catalog.domains))))
    for pattern in getattr(args, "control", None) or []:
        prefix = pattern[:-1] if pattern.endswith("*") else None
        known = any(c.startswith(prefix) for c in session.catalog.controls) if prefix else pattern in session.catalog.controls
        if not known:
            raise ConfigError("--control : aucun contrôle du catalogue ne correspond à %s" % pattern)


def cmd_report(args):
    return _audit(args, args.kind, args.maturity)


def cmd_assess(args):
    return _audit(args, "project-assessment", True)


def cmd_render(args):
    report = load_json(args.report)
    if args.lang:
        report["language"] = args.lang
    if args.format == "md":
        text = render_markdown(report)
    else:
        paths = ProjectPaths(args.project, args.framework)
        text = json.dumps(render_sarif(report, load_catalog(paths.framework_root)), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        if os.path.exists(args.output) and not args.force:
            raise ConfigError("%s existe déjà (utiliser --force pour le remplacer)" % args.output)
        write_text(args.output, text)
    else:
        sys.stdout.write(text)
    return 0


def cmd_fitness(args):
    paths = ProjectPaths(args.project, args.framework)
    rules_path = args.rules or paths.architecture_rules
    config = load_validated(rules_path, paths.framework_root, "architecture-rules.schema.json")
    try:
        outcome = run_fitness(paths.project_root, config)
    except FitnessConfigError as exc:
        raise ConfigError("règles d'architecture incohérentes : %s" % exc)
    if args.json:
        _print(json.dumps(outcome, ensure_ascii=False, indent=2))
    else:
        _print("%d fichier(s) analysé(s), %d hors module, %d dépendance(s) inter-modules" % (
            outcome["files_scanned"], outcome["files_unassigned"], outcome["dependencies"]))
        for violation in outcome["violations"]:
            where = violation["file"] or "?"
            if violation.get("line"):
                where += ":%s" % violation["line"]
            _print("  [%s] %s %s — %s" % (violation["severity"], violation["control"], where, violation["message"]))
        _print("%d violation(s)" % len(outcome["violations"]))
    if outcome["files_scanned"] == 0:
        return 3
    return 1 if outcome["violations"] else 0


def cmd_profile(args):
    paths = ProjectPaths(args.project, args.framework)
    catalog = load_catalog(paths.framework_root)
    profile = Profile(args.file or paths.profile, known_features=set(catalog.features))
    if args.action == "migrate":
        if not profile.exists:
            raise ConfigError("profil introuvable : %s" % profile.path)
        text = profile.to_v2_yaml()
        if args.output:
            if os.path.exists(args.output) and not args.force:
                raise ConfigError("%s existe déjà (utiliser --force pour le remplacer)" % args.output)
            write_text(args.output, text)
            _print("Profil au format 2 écrit dans %s (le profil d'origine n'est pas modifié)." % args.output)
        else:
            sys.stdout.write(text)
        return 0
    _print("Profil : %s (%s)" % (profile.path, ("format %s" % profile.version) if profile.exists else "absent"))
    for level, message in profile.issues:
        _print("  %s %s" % ("ERREUR" if level == "error" else "alerte", message))
    for note in profile.notes:
        _print("  à confirmer : %s" % note)
    missing = profile.missing_required()
    for item in missing:
        _print("  non renseigné : %s" % item)
    errors = [m for level, m in profile.issues if level == "error"]
    _print("%d erreur(s), %d champ(s) non renseigné(s)" % (len(errors), len(missing)))
    return 1 if errors or missing or not profile.exists else 0


def cmd_exceptions(args):
    session = _session(args)
    if args.json:
        _print(json.dumps(session.exceptions, ensure_ascii=False, indent=2))
    else:
        if not session.exceptions:
            _print("Aucune exception déclarée (%s)." % session.paths.rel(args.exceptions or session.paths.exceptions))
        for exc in session.exceptions:
            _print("%s [%s] expire le %s — %s%s" % (exc["id"], exc["state"], exc["expires_at"], exc["reason"],
                                                    (" — " + "; ".join(exc["problems"])) if exc["problems"] else ""))
    return 1 if any(e["state"] != "active" for e in session.exceptions) else 0


def cmd_claude_settings(args):
    paths = ProjectPaths(args.project, args.framework)
    fragment = claude_settings.load_fragment(paths.framework_root)
    path = os.path.join(paths.project_root, claude_settings.SHARED_FILE if args.shared else claude_settings.LOCAL_FILE)
    current = claude_settings.read_settings(path)
    if args.remove:
        result, changes = claude_settings.remove(current, fragment)
        notes = []
    else:
        result, changes, notes = claude_settings.merge(current, fragment)
    backup, written = None, False
    if args.write and changes:
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = claude_settings.write_settings(path, result, os.path.join(paths.project_root, "engineering-framework",
                                                                           ".backups"), stamp)
        written = True
    if args.json:
        _print(json.dumps({"file": paths.rel(path), "shared": args.shared, "changes": changes, "notes": notes,
                           "settings": result, "written": written, "backup": paths.rel(backup) if backup else None},
                          ensure_ascii=False, indent=2))
        return 0
    scope = "partagé avec l'équipe" if args.shared else "personnel, exclu de git par le bloc .gitignore du framework"
    _print("Fichier : %s (%s)%s" % (paths.rel(path), scope, "" if current is not None else " — absent"))
    _print("Changements %s :" % ("appliqués" if written else "proposés"))
    if not changes:
        _print("  aucun : %s" % ("aucune entrée du framework à retirer" if args.remove else "réglages déjà à jour"))
    for change in changes:
        _print("  %s" % change)
    for note in notes:
        _print("  remarque : %s" % note)
    if args.write:
        if written:
            _print("Écrit : %s%s" % (paths.rel(path), (" ; sauvegarde : %s" % paths.rel(backup)) if backup else ""))
        else:
            _print("Rien à écrire.")
    else:
        _print("Réglages résultants :")
        sys.stdout.write(claude_settings.render(result))
        _print("Aperçu seulement : relancer avec --write pour appliquer (le fichier existant est d'abord sauvegardé).")
    if not args.remove:
        _print("Prérequis des hooks : sh et Python 3.9 ou plus récent (sous Windows : Git Bash). Les hooks et ces "
               "règles ne sont pas une frontière de sécurité.")
    return 0


# -- analyseur ------------------------------------------------------------------------------------

def _common_options(default):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", default=default, help="racine du projet analysé (défaut : dossier parent de engineering-framework/)")
    common.add_argument("--framework", default=default, help="racine du framework (défaut : <projet>/engineering-framework, sinon celui du moteur)")
    common.add_argument("--lang", choices=("fr", "en"), default=default, help="langue des rapports (défaut : project.reporting_language, sinon fr)")
    return common


def build_parser():
    # Options communes acceptées avant ou après la commande. SUPPRESS : une commande n'écrase pas une valeur donnée
    # avant elle. `parents` partage les objets d'option : l'analyseur principal a donc les siens, sinon son défaut
    # (None) remplacerait SUPPRESS dans toutes les commandes.
    common = _common_options(argparse.SUPPRESS)
    parser = argparse.ArgumentParser(prog="engstd", description="Engineering Standards Platform — moteur de contrôle.",
                                     parents=[_common_options(None)])
    sub = parser.add_subparsers(dest="command", metavar="commande")
    sub.required = True

    sub.add_parser("version", parents=[common], help="versions du moteur et du framework").set_defaults(func=cmd_version)

    p = sub.add_parser("validate", parents=[common], help="valider le catalogue, les packs, profils, checks et politiques")
    p.add_argument("--json", action="store_true")
    p.add_argument("--strict", action="store_true", help="échouer aussi sur les avertissements")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("detect", parents=[common], help="détecter technologies, composants, CI et niveau de risque")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_detect)

    p = sub.add_parser("controls", parents=[common], help="lister les contrôles applicables et leur justification")
    p.add_argument("--all", action="store_true", help="inclure les contrôles non applicables")
    p.add_argument("--explain", action="store_true", help="afficher la justification et les hypothèses")
    p.add_argument("--domain", help="filtrer par domaine (security, testing…)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_controls)

    p = sub.add_parser("route", parents=[common], help="workflow, skills, audits et contrôles pour une tâche de développement classée")
    p.add_argument("--type", help="type de tâche (feature, bug-fix, api… ; --list pour la liste)")
    p.add_argument("--size", choices=SIZES, help="taille estimée de la tâche")
    p.add_argument("--signal", action="append", default=[], help="caractéristique du changement (répétable ou liste séparée par des virgules)")
    p.add_argument("--component", action="append", default=[], help="composant touché : backend, frontend, mobile, infrastructure (répétable)")
    p.add_argument("--explain", action="store_true", help="afficher la raison de chaque élément")
    p.add_argument("--list", action="store_true", help="lister les tailles, types de tâche et signaux")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_route)

    def run_options(p, kinds=False):
        p.add_argument("--policy", help="politique : default, strict, internal (défaut : profil, sinon selon le risque)")
        p.add_argument("--out", help="dossier parent des rapports (défaut : <projet>/audits)")
        p.add_argument("--format", type=_formats, default=["md", "json", "sarif"], help="md,json,sarif (défaut : les trois)")
        p.add_argument("--findings", action="append", default=[], help="fichier de findings (répétable)")
        p.add_argument("--evaluations", action="append", default=[], help="fichier d'évaluations de contrôles (répétable)")
        p.add_argument("--exceptions", help="fichier d'exceptions (défaut : engineering-framework/project/exceptions.yml)")
        p.add_argument("--as-of", type=_date, help="date de référence pour l'expiration des exceptions (défaut : aujourd'hui)")

    p = sub.add_parser("gate", parents=[common], help="exécuter le quality gate et produire le rapport")
    run_options(p)
    p.add_argument("--only", action="append", default=[], help="identifiant ou motif de check à exécuter (répétable)")
    p.add_argument("--dry-run", action="store_true", help="afficher les commandes sans les exécuter ; ni rapport, ni verdict")
    p.set_defaults(func=cmd_gate)

    for name, helptext in (("report", "produire un rapport d'audit à partir d'évaluations et de findings"),
                           ("assess", "évaluation globale du projet avec score de maturité")):
        p = sub.add_parser(name, parents=[common], help=helptext)
        run_options(p)
        if name == "report":
            p.add_argument("--kind", required=True, choices=[k for k in KINDS if k != "quality-gate"])
            p.add_argument("--maturity", action="store_true", help="ajouter l'évaluation de maturité")
            p.add_argument("--domain", action="append", help="restreindre le périmètre à ce domaine (répétable ; remplace le périmètre par défaut du type d'audit)")
            p.add_argument("--control", action="append", help="restreindre le périmètre à ce contrôle ou préfixe « SEC-AUTHZ-* » (répétable ; prioritaire sur --domain)")
        p.add_argument("--gate-result", help="report.json d'un quality gate à reprendre comme preuve automatisée")
        p.add_argument("--scope", help="description du périmètre audité")
        p.add_argument("--summary-file", help="fichier texte de synthèse rédigé par l'auditeur")
        p.set_defaults(func=cmd_report if name == "report" else cmd_assess)

    p = sub.add_parser("render", parents=[common], help="rendre un report.json en Markdown ou SARIF")
    p.add_argument("report")
    p.add_argument("--format", choices=("md", "sarif"), default="md")
    p.add_argument("--output")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_render)

    p = sub.add_parser("fitness", parents=[common], help="vérifier les règles d'architecture (architecture-rules.yml)")
    p.add_argument("--rules", help="fichier de règles (défaut : engineering-framework/project/architecture-rules.yml)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_fitness)

    p = sub.add_parser("profile", parents=[common], help="vérifier le profil projet ou le migrer au format 2")
    p.add_argument("action", choices=("check", "migrate"))
    p.add_argument("--file", help="profil à lire (défaut : engineering-framework/project/project-profile.yml)")
    p.add_argument("--output", help="fichier de sortie pour migrate (jamais le profil d'origine sans --force)")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_profile)

    p = sub.add_parser("exceptions", parents=[common], help="lister les exceptions et leur état")
    p.add_argument("--exceptions", help="fichier d'exceptions")
    p.add_argument("--policy")
    p.add_argument("--as-of", type=_date)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_exceptions)

    p = sub.add_parser("claude-settings", parents=[common],
                       help="hooks et permissions Claude Code proposés : aperçu, écriture (--write) ou retrait (--remove)")
    p.add_argument("--shared", action="store_true",
                   help="fichier partagé .claude/settings.json (défaut : .claude/settings.local.json, personnel)")
    p.add_argument("--write", action="store_true", help="écrire le résultat, après sauvegarde du fichier existant")
    p.add_argument("--remove", action="store_true", help="retirer les entrées identiques à celles du framework")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_claude_settings)
    return parser


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        # Sur la sortie d'erreur : la sortie standard (dont --json) et le code retour ne changent pas.
        if args.func in (cmd_version, cmd_validate, cmd_detect, cmd_route):
            message = installation_notice(ProjectPaths(args.project, args.framework))
            if message:
                sys.stderr.write("engstd : attention : %s\n" % message)
        return args.func(args)
    except DependencyError as exc:
        sys.stderr.write("engstd : %s\n" % exc)
        return 2
    except (ConfigError, EngstdError) as exc:
        sys.stderr.write("engstd : erreur : %s\n" % exc)
        return 2
    except KeyboardInterrupt:
        sys.stderr.write("engstd : interrompu\n")
        return 130
