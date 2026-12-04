"""Construction du rapport standardisé (JSON) et écriture des formats Markdown, JSON et SARIF."""

import os

from . import ENGINE_VERSION, schema as jsonschema_lite
from .render_md import render_markdown
from .render_sarif import render_sarif
from .yamlio import dump_json, write_text

KINDS = ("quality-gate", "code-review", "security-audit", "architecture-review", "performance-audit", "testing-audit",
         "release-readiness", "project-assessment", "full-audit", "ai-code-challenge")

DISCLAIMER_FR = ("Ce rapport s'appuie uniquement sur les preuves listées. Il ne constitue ni une certification, "
                 "ni une attestation de conformité réglementaire, ni une garantie d'absence de vulnérabilité.")


def _count(items, key):
    counts = {}
    for item in items:
        counts[item[key]] = counts.get(item[key], 0) + 1
    return counts


def _executive(kind, verdict, controls, findings, language):
    in_scope = [c for c in controls if c["in_scope"] and c["status"] != "NOT_APPLICABLE"]
    conclusive = [c for c in in_scope if c["status"] in ("PASS", "FAIL", "WARNING")]
    open_findings = [f for f in findings if f["status"] in ("OPEN", "ACCEPTED")]
    if language == "en":
        return ("Decision: %s. %d of %d in-scope controls were evaluated conclusively; %d blocking item(s), "
                "%d missing piece(s) of evidence, %d condition(s); %d open finding(s)." % (
                    verdict["decision"], len(conclusive), len(in_scope), len(verdict["blocking"]),
                    len(verdict["missing_evidence"]), len(verdict["conditions"]), len(open_findings)))
    return ("Décision : %s. %d contrôle(s) évalué(s) de façon concluante sur %d dans le périmètre ; %d élément(s) bloquant(s), "
            "%d preuve(s) manquante(s), %d condition(s) ; %d finding(s) ouvert(s)." % (
                verdict["decision"], len(conclusive), len(in_scope), len(verdict["blocking"]),
                len(verdict["missing_evidence"]), len(verdict["conditions"]), len(open_findings)))


def build_report(session, kind, scope_description, evaluation_scope, check_results, controls, findings, verdict,
                 approvals=(), maturity=None, executive=None, recommendations=(), residual_risks=(), limitations=(),
                 focus=None):
    paths = session.paths
    stamp = session.now.strftime("%Y%m%dT%H%M%SZ")
    components = [{
        "id": c["id"], "pack": c["pack"], "pack_status": c["pack_status"], "type": c["component"], "path": c["path"],
        "versions": c["versions"], "version_support": c["version_support"], "package_manager": c.get("package_manager"),
    } for c in session.detection["components"]]

    all_limitations = []
    all_limitations.extend(limitations)
    all_limitations.extend(verdict.get("limitations", []))
    if evaluation_scope == "automated":
        manual = [c for c in controls if c["applicable"] and not c["in_scope"]]
        if manual:
            all_limitations.append("%d contrôle(s) applicable(s) se vérifient manuellement ou sans check applicable : hors du "
                                   "périmètre de ce quality gate (un audit est nécessaire pour les évaluer)" % len(manual))
    all_limitations.extend(session.selection_warnings)
    all_limitations.extend(session.detection["warnings"])
    all_limitations.extend(session.profile.notes)
    all_limitations.extend(message for level, message in session.profile.issues)
    all_limitations.extend(session.project_gates["warnings"])
    if session.detection["unknown_stack"]:
        all_limitations.append("aucune technologie reconnue : seuls les contrôles du Core sont évalués")
    all_limitations.append(DISCLAIMER_FR)

    recos = list(recommendations)
    if session.profile.missing_required():
        recos.append("Compléter engineering-framework/project/project-profile.yml (%d champ(s) non renseigné(s))." % len(session.profile.missing_required()))
    if verdict["blocking"]:
        recos.append("Traiter les éléments bloquants avant toute mise en production (skill remediate-findings, un finding à la fois).")
    if verdict["missing_evidence"]:
        recos.append("Produire les preuves manquantes : installer ou configurer les outils indiqués, ou réaliser la revue manuelle correspondante.")

    residual = list(residual_risks)
    for exc_id in verdict.get("exceptions_used", []):
        exc = next(e for e in session.exceptions if e["id"] == exc_id)
        residual.append("Risque accepté par %s (%s) jusqu'au %s : %s" % (exc["approved_by"], exc_id, exc["expires_at"], exc["reason"]))

    clean_findings = []
    for finding in findings:
        clean_findings.append(dict((k, v) for k, v in finding.items() if not k.startswith("_")))
    clean_checks = [dict((k, v) for k, v in r.items() if k != "findings") for r in check_results]

    report = {
        "schema_version": 1,
        "report_id": "%s-%s" % (kind, stamp),
        "kind": kind,
        "generated_at": session.now.isoformat().replace("+00:00", "Z"),
        "language": session.language,
        "framework": {"version": session.version, "engine": ENGINE_VERSION},
        "project": {
            "name": session.profile.name or os.path.basename(paths.project_root),
            "root": ".", "commit": session.git["commit"], "branch": session.git["branch"], "dirty": session.git["dirty"],
        },
        "scope": {"description": scope_description, "evaluation_scope": evaluation_scope, "focus": focus, "components": components,
                  "ci": session.detection["ci"], "excluded": []},
        "risk": {"tier": session.risk["tier"], "reasons": session.risk["reasons"], "assumptions": session.risk["assumptions"],
                 "factors": session.risk["factors"]},
        "policy": {
            "id": session.policy["id"], "title": session.policy["title"], "source": session.policy_source,
            "block_on_severity": session.policy["block_on_severity"],
            "evidence_required_severity": session.policy["evidence_required_severity"],
            "min_confidence_to_block": session.policy["findings"]["min_confidence_to_block"],
        },
        "summary": {
            "executive": executive or _executive(kind, verdict, controls, findings, session.language),
            "counts": {
                "controls_in_scope": _count([c for c in controls if c["in_scope"]], "status"),
                "controls_applicable": len([c for c in controls if c["applicable"]]),
                "controls_total": len(controls),
                "checks": _count(check_results, "status"),
                "findings_by_severity": _count([f for f in findings if f["status"] in ("OPEN", "ACCEPTED")], "severity"),
                "exceptions": _count(session.exceptions, "state"),
            },
        },
        "checks": clean_checks,
        "controls": controls,
        "findings": clean_findings,
        "exceptions": [dict((k, v) for k, v in e.items()) for e in session.exceptions],
        "approvals": list(approvals),
        "residual_risks": residual,
        "recommendations": recos,
        "limitations": _dedupe(all_limitations),
        "verdict": verdict,
    }
    if maturity is not None:
        report["maturity"] = maturity
    return report


def _dedupe(items):
    seen, result = set(), []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def validate_report(report, framework_root):
    schema = jsonschema_lite.load_schema(os.path.join(framework_root, "core", "schemas", "report.schema.json"))
    return jsonschema_lite.validate(report, schema)


def redact_tree(value, redactor):
    if isinstance(value, str):
        return redactor(value)
    if isinstance(value, list):
        return [redact_tree(item, redactor) for item in value]
    if isinstance(value, dict):
        return dict((key, redact_tree(item, redactor)) for key, item in value.items())
    return value


def write_report(report, directory, formats, catalog, redactor):
    """Écrit les formats demandés (contenu masqué) ; retourne la liste des fichiers produits."""
    report = redact_tree(report, redactor)
    written = []
    if "json" in formats:
        path = os.path.join(directory, "report.json")
        dump_json(report, path)
        written.append(path)
    if "md" in formats:
        path = os.path.join(directory, "report.md")
        write_text(path, render_markdown(report))
        written.append(path)
    if "sarif" in formats:
        path = os.path.join(directory, "report.sarif")
        dump_json(render_sarif(report, catalog), path)
        written.append(path)
    return written
