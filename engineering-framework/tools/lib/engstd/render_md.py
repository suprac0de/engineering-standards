"""Rendu Markdown d'un rapport standardisé (français par défaut, anglais si `language: en`).

Les libellés de structure sont traduits ; les textes produits par le moteur (raisons, justifications)
restent en français dans cette version.
"""

LABELS = {
    "fr": {
        "kinds": {
            "quality-gate": "Quality gate", "code-review": "Revue de code", "security-audit": "Audit de sécurité",
            "architecture-review": "Revue d'architecture", "performance-audit": "Audit de performance",
            "testing-audit": "Audit des tests", "release-readiness": "Préparation à la mise en production",
            "project-assessment": "Évaluation du projet", "full-audit": "Audit complet",
            "ai-code-challenge": "Challenge de code produit par IA",
        },
        "report": "Rapport", "project": "Projet", "commit": "Commit", "branch": "Branche", "date": "Date",
        "framework": "Framework", "policy": "Politique", "risk": "Niveau de risque", "verdict": "Verdict",
        "summary": "Synthèse", "blocking": "Éléments bloquants", "missing": "Preuves manquantes",
        "conditions": "Conditions", "scope": "Périmètre", "components": "Composants détectés", "none": "aucun",
        "risk_reasons": "Facteurs", "assumptions": "Hypothèses", "checks": "Vérifications automatisées",
        "controls": "Contrôles", "findings": "Findings", "exceptions": "Exceptions", "approvals": "Validations humaines",
        "maturity": "Maturité (indicateur, non certifiant)", "residual": "Risques résiduels",
        "recommendations": "Recommandations", "limitations": "Limites", "status": "Statut", "severity": "Sévérité",
        "reason": "Raison", "log": "Journal", "title": "Titre", "evidence": "Preuve", "justification": "Justification",
        "control": "Contrôle", "confidence": "Confiance", "location": "Emplacement", "description": "Description",
        "impact": "Impact", "reproduction": "Reproduction", "recommendation": "Recommandation",
        "regression_test": "Test de non-régression", "owner": "Propriétaire", "exception": "Exception",
        "state": "État", "expires": "Expire le", "targets": "Cibles", "role": "Rôle", "name": "Nom",
        "decision": "Décision", "domain": "Domaine", "score": "Score", "coverage": "Couverture", "level": "Niveau",
        "global": "Global", "caps": "Plafonds appliqués", "dirty": "modifications non commitées",
        "not_applicable": "contrôle(s) non applicable(s) (détail et justification dans report.json)",
        "passed": "Contrôles satisfaits", "evaluation_scope": "Portée de l'évaluation",
        "scope_automated": "vérifications automatisées uniquement", "scope_full": "tous les contrôles applicables",
        "scope_evidence": "contrôles pour lesquels une preuve est fournie (revue d'un changement)",
        "more_findings": "findings supplémentaires : voir report.json",
        "footer": "Généré par engstd %s (framework %s). Un rapport ne remplace pas une revue humaine indépendante.",
        "version": "version", "support": "support",
    },
    "en": {
        "kinds": {
            "quality-gate": "Quality gate", "code-review": "Code review", "security-audit": "Security audit",
            "architecture-review": "Architecture review", "performance-audit": "Performance audit",
            "testing-audit": "Testing audit", "release-readiness": "Release readiness",
            "project-assessment": "Project assessment", "full-audit": "Full audit",
            "ai-code-challenge": "AI-generated code challenge",
        },
        "report": "Report", "project": "Project", "commit": "Commit", "branch": "Branch", "date": "Date",
        "framework": "Framework", "policy": "Policy", "risk": "Risk tier", "verdict": "Verdict",
        "summary": "Summary", "blocking": "Blocking items", "missing": "Missing evidence",
        "conditions": "Conditions", "scope": "Scope", "components": "Detected components", "none": "none",
        "risk_reasons": "Factors", "assumptions": "Assumptions", "checks": "Automated checks",
        "controls": "Controls", "findings": "Findings", "exceptions": "Exceptions", "approvals": "Human approvals",
        "maturity": "Maturity (indicator, not a certification)", "residual": "Residual risks",
        "recommendations": "Recommendations", "limitations": "Limitations", "status": "Status", "severity": "Severity",
        "reason": "Reason", "log": "Log", "title": "Title", "evidence": "Evidence", "justification": "Justification",
        "control": "Control", "confidence": "Confidence", "location": "Location", "description": "Description",
        "impact": "Impact", "reproduction": "Reproduction", "recommendation": "Recommendation",
        "regression_test": "Regression test", "owner": "Owner", "exception": "Exception",
        "state": "State", "expires": "Expires", "targets": "Targets", "role": "Role", "name": "Name",
        "decision": "Decision", "domain": "Domain", "score": "Score", "coverage": "Coverage", "level": "Level",
        "global": "Overall", "caps": "Caps applied", "dirty": "uncommitted changes",
        "not_applicable": "control(s) not applicable (details and justification in report.json)",
        "passed": "Controls passed", "evaluation_scope": "Evaluation scope",
        "scope_automated": "automated checks only", "scope_full": "all applicable controls",
        "scope_evidence": "controls with supplied evidence (change review)",
        "more_findings": "more findings: see report.json",
        "footer": "Generated by engstd %s (framework %s). A report does not replace an independent human review.",
        "version": "version", "support": "support",
    },
}

MAX_DETAILED_FINDINGS = 100
_STATUS_ORDER = {"FAIL": 0, "ERROR": 1, "NOT_RUN": 2, "WARNING": 3, "PASS": 4, "NOT_APPLICABLE": 5}
_SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def _cell(value):
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip() or "—"


def _bullets(lines, items, empty):
    if not items:
        lines.append("_%s_" % empty)
    for item in items:
        lines.append("- %s" % str(item).replace("\n", " "))
    lines.append("")


def render_markdown(report):
    L = LABELS.get(report.get("language"), LABELS["fr"])
    lines = []
    kind = L["kinds"].get(report["kind"], report["kind"])
    project = report["project"]
    verdict = report["verdict"]
    lines.append("# %s — %s" % (kind, project["name"]))
    lines.append("")
    commit = project.get("commit") or "—"
    if project.get("dirty"):
        commit += " (%s)" % L["dirty"]
    lines.append("| | |")
    lines.append("|---|---|")
    lines.append("| %s | **%s** |" % (L["verdict"], verdict["decision"]))
    lines.append("| %s | %s |" % (L["date"], report["generated_at"]))
    lines.append("| %s | %s |" % (L["commit"], _cell(commit)))
    lines.append("| %s | %s |" % (L["branch"], _cell(project.get("branch"))))
    lines.append("| %s | %s (%s) |" % (L["policy"], report["policy"]["id"], _cell(report["policy"].get("source"))))
    lines.append("| %s | %s |" % (L["risk"], report["risk"]["tier"]))
    mode = report["scope"].get("evaluation_scope")
    scope_text = L.get("scope_" + str(mode), L["scope_full"])
    if mode == "full" and report["scope"].get("focus"):
        scope_text = report["scope"]["focus"]
    lines.append("| %s | %s |" % (L["evaluation_scope"], _cell(scope_text)))
    lines.append("| %s | %s / engstd %s |" % (L["framework"], report["framework"]["version"], report["framework"]["engine"]))
    lines.append("")

    lines.append("## %s" % L["verdict"])
    lines.append("")
    lines.append("**%s**" % verdict["decision"])
    lines.append("")
    _bullets(lines, verdict.get("rationale", []), L["none"])
    lines.append("## %s" % L["summary"])
    lines.append("")
    lines.append(report["summary"]["executive"])
    lines.append("")
    lines.append("### %s" % L["blocking"])
    lines.append("")
    _bullets(lines, verdict.get("blocking", []), L["none"])
    lines.append("### %s" % L["missing"])
    lines.append("")
    _bullets(lines, verdict.get("missing_evidence", []), L["none"])
    lines.append("### %s" % L["conditions"])
    lines.append("")
    _bullets(lines, verdict.get("conditions", []), L["none"])

    lines.append("## %s" % L["scope"])
    lines.append("")
    lines.append(report["scope"]["description"])
    lines.append("")
    lines.append("### %s" % L["components"])
    lines.append("")
    components = report["scope"].get("components", [])
    if components:
        lines.append("| Pack | Type | Path | %s | %s |" % (L["version"], L["support"]))
        lines.append("|---|---|---|---|---|")
        for c in components:
            versions = ", ".join("%s %s" % (k, v) for k, v in sorted(c["versions"].items())) or "—"
            support = ", ".join("%s: %s" % (k, v) for k, v in sorted(c["version_support"].items())) or "—"
            lines.append("| %s (%s) | %s | %s | %s | %s |" % (c["pack"], c["pack_status"], c["type"], c["path"], _cell(versions), _cell(support)))
        lines.append("")
    else:
        lines.append("_%s_" % L["none"])
        lines.append("")

    lines.append("## %s : %s" % (L["risk"], report["risk"]["tier"]))
    lines.append("")
    lines.append("**%s**" % L["risk_reasons"])
    lines.append("")
    _bullets(lines, report["risk"]["reasons"], L["none"])
    if report["risk"]["assumptions"]:
        lines.append("**%s**" % L["assumptions"])
        lines.append("")
        _bullets(lines, report["risk"]["assumptions"], L["none"])

    if report["checks"]:
        lines.append("## %s" % L["checks"])
        lines.append("")
        lines.append("| Check | %s | %s | %s | %s |" % (L["status"], L["severity"], L["reason"], L["log"]))
        lines.append("|---|---|---|---|---|")
        for check in sorted(report["checks"], key=lambda c: (_STATUS_ORDER.get(c["status"], 9), c["id"])):
            lines.append("| `%s` | %s | %s | %s | %s |" % (check["id"], check["status"], check["severity"], _cell(check["reason"]), _cell(check.get("log"))))
        lines.append("")

    controls = [c for c in report["controls"] if c["in_scope"] and c["status"] != "NOT_APPLICABLE"]
    lines.append("## %s" % L["controls"])
    lines.append("")
    problems = [c for c in controls if c["status"] != "PASS"]
    passed = [c for c in controls if c["status"] == "PASS"]
    if problems:
        lines.append("| %s | %s | %s | %s | %s |" % (L["control"], L["title"], L["severity"], L["status"], L["justification"]))
        lines.append("|---|---|---|---|---|")
        for c in sorted(problems, key=lambda c: (_STATUS_ORDER.get(c["status"], 9), _SEV_ORDER.get(c["severity"], 9), c["id"])):
            detail = "; ".join(c.get("notes") or []) or c["justification"]
            lines.append("| `%s` | %s | %s | %s | %s |" % (c["id"], _cell(c["title"]), c["severity"], c["status"], _cell(detail)))
        lines.append("")
    if passed:
        lines.append("**%s** (%d) : %s" % (L["passed"], len(passed), ", ".join("`%s`" % c["id"] for c in sorted(passed, key=lambda c: c["id"]))))
        lines.append("")
    not_applicable = [c for c in report["controls"] if not c["applicable"] or c["status"] == "NOT_APPLICABLE"]
    lines.append("_%d %s_" % (len(not_applicable), L["not_applicable"]))
    lines.append("")

    findings = sorted(report["findings"], key=lambda f: (_SEV_ORDER.get(f["severity"], 9), f["id"]))
    lines.append("## %s (%d)" % (L["findings"], len(findings)))
    lines.append("")
    if not findings:
        lines.append("_%s_" % L["none"])
        lines.append("")
    for finding in findings[:MAX_DETAILED_FINDINGS]:
        location = finding.get("location") or {}
        where = location.get("file") or "—"
        if location.get("line"):
            where += ":%s" % location["line"]
        lines.append("### %s — %s" % (finding["id"], finding["title"]))
        lines.append("")
        lines.append("- **%s** : %s" % (L["control"], finding.get("control_id") or "—"))
        lines.append("- **%s** : %s · **%s** : %s · **%s** : %s" % (L["severity"], finding["severity"], L["confidence"], finding["confidence"], L["status"], finding["status"]))
        lines.append("- **%s** : `%s`" % (L["location"], where))
        lines.append("- **%s** : %s" % (L["description"], finding["description"]))
        lines.append("- **%s** : %s" % (L["impact"], finding["impact"]))
        lines.append("- **%s** : %s" % (L["evidence"], "; ".join(finding["evidence"])))
        if finding.get("reproduction"):
            lines.append("- **%s** : %s" % (L["reproduction"], finding["reproduction"]))
        lines.append("- **%s** : %s" % (L["recommendation"], finding["recommendation"]))
        if finding.get("regression_test"):
            lines.append("- **%s** : %s" % (L["regression_test"], finding["regression_test"]))
        if finding.get("owner"):
            lines.append("- **%s** : %s" % (L["owner"], finding["owner"]))
        if finding.get("exception_id"):
            lines.append("- **%s** : %s (%s %s)" % (L["exception"], finding["exception_id"], L["expires"], finding.get("exception_expiry") or "—"))
        lines.append("")
    if len(findings) > MAX_DETAILED_FINDINGS:
        lines.append("_%d %s_" % (len(findings) - MAX_DETAILED_FINDINGS, L["more_findings"]))
        lines.append("")

    if report["exceptions"]:
        lines.append("## %s" % L["exceptions"])
        lines.append("")
        lines.append("| ID | %s | %s | %s | %s |" % (L["state"], L["targets"], L["expires"], L["reason"]))
        lines.append("|---|---|---|---|---|")
        for exc in report["exceptions"]:
            targets = ", ".join(sum([exc.get("targets", {}).get(k) or [] for k in ("control_ids", "check_ids", "finding_ids")], []))
            detail = exc["reason"] + ((" — " + "; ".join(exc["problems"])) if exc.get("problems") else "")
            lines.append("| %s | %s | %s | %s | %s |" % (exc["id"], exc["state"], _cell(targets), exc["expires_at"], _cell(detail)))
        lines.append("")

    if report["approvals"] or report["kind"] == "release-readiness":
        lines.append("## %s" % L["approvals"])
        lines.append("")
        if report["approvals"]:
            lines.append("| %s | %s | %s | %s | %s |" % (L["role"], L["name"], L["date"], L["decision"], L["scope"]))
            lines.append("|---|---|---|---|---|")
            for approval in report["approvals"]:
                lines.append("| %s | %s | %s | %s | %s |" % (approval["role"], _cell(approval["name"]), approval["date"], approval["decision"], _cell(approval["scope"])))
        else:
            lines.append("_%s_" % L["none"])
        lines.append("")

    maturity = report.get("maturity")
    if maturity:
        lines.append("## %s" % L["maturity"])
        lines.append("")
        lines.append("> %s" % maturity["disclaimer"])
        lines.append("")
        lines.append("| %s | %s | %s | %s |" % (L["domain"], L["score"], L["coverage"], L["level"]))
        lines.append("|---|---|---|---|")
        g = maturity["global"]
        lines.append("| **%s** | %s | %s | %s |" % (L["global"], _cell(g["score"]), _cell(g["coverage"]), _cell(g["label"] if g["level"] is None else "%s — %s" % (g["level"], g["label"]))))
        for d in maturity["domains"]:
            level = d["label"] if d["level"] is None else "%s — %s" % (d["level"], d["label"])
            lines.append("| %s | %s | %s | %s |" % (d["title"], _cell(d["score"]), _cell(d["coverage"]), _cell(level)))
        lines.append("")
        if maturity["caps_applied"]:
            lines.append("**%s**" % L["caps"])
            lines.append("")
            _bullets(lines, ["%s : %s" % (c["control"], c["explanation"]) for c in maturity["caps_applied"]], L["none"])

    lines.append("## %s" % L["residual"])
    lines.append("")
    _bullets(lines, report["residual_risks"], L["none"])
    lines.append("## %s" % L["recommendations"])
    lines.append("")
    _bullets(lines, report["recommendations"], L["none"])
    lines.append("## %s" % L["limitations"])
    lines.append("")
    _bullets(lines, report["limitations"], L["none"])
    lines.append("---")
    lines.append("")
    lines.append("_%s_" % (L["footer"] % (report["framework"]["engine"], report["framework"]["version"])))
    lines.append("")
    return "\n".join(lines)
