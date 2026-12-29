"""Évaluation des contrôles à partir des preuves, puis décision.

Sources de preuve d'un contrôle : résultats de checks (`control_statuses`), évaluations d'audit
(humain, agent ou outil) et findings non issus d'outils (les findings d'outils sont déjà reflétés
par le statut du check qui les a produits).

Agrégation : FAIL > WARNING > PASS > ERROR > NOT_RUN. Un résultat concluant (PASS, FAIL, WARNING)
l'emporte sur un check non exécuté du même contrôle ; l'absence totale de preuve donne NOT_RUN.
Exception, par composant : un PASS obtenu par les checks d'un composant (frontend) ne couvre pas un autre composant
(backend) dont les checks du même contrôle n'ont rien donné de concluant. Le contrôle reste alors NOT_RUN (preuve
partielle), sauf si un check du projet entier ou une évaluation d'audit concluante le couvre.

Décision (précédence NO_GO > INSUFFICIENT_EVIDENCE > GO_WITH_CONDITIONS > GO) :
- NO_GO : FAIL d'un contrôle, ou finding ouvert de confiance suffisante, à une sévérité bloquante
  de la politique, sans exception active ; ou validation de mise en production refusée ;
- INSUFFICIENT_EVIDENCE : contrôle NOT_RUN/ERROR à une sévérité qui exige une preuve, sans exception
  active ; ou aucun contrôle évalué ;
- GO_WITH_CONDITIONS : exceptions utilisées, avertissements, échecs non bloquants, hypothèses de faible
  confiance, exceptions expirées ou invalides, validation humaine manquante ;
- GO sinon.
Une exception ne transforme jamais un statut : elle rend un blocage conditionnel, jusqu'à son expiration.
"""

from .projectfiles import covering_exception

CONCLUSIVE = ("FAIL", "WARNING", "PASS")
_ORDER = {"FAIL": 5, "WARNING": 4, "PASS": 3, "ERROR": 2, "NOT_RUN": 1}
_QUALITY = {"strong": 3, "moderate": 2, "weak": 1}
_CONFIDENCE = {"high": 3, "medium": 2, "low": 1}


def confidence_rank(value):
    return _CONFIDENCE.get(value, 0)


def audit_focus(kind, domains=None, controls=None):
    """Périmètre d'un audit : (mode, prédicat sur une entrée de sélection, description).

    - mode « full » : contrôles applicables retenus par le prédicat (None : tous) ;
    - mode « evidence » (revue d'un changement) : seuls les contrôles pour lesquels une preuve est fournie.
    Dans les deux modes, un contrôle hors périmètre pour lequel une preuve est fournie est réintégré :
    un échec constaté n'est jamais écarté par le cadrage.
    `domains` et `controls` (identifiants ou préfixes terminés par « * ») remplacent le périmètre par défaut.
    """
    if controls:
        patterns = list(controls)

        def match(entry):
            return any(entry["id"] == p or (p.endswith("*") and entry["id"].startswith(p[:-1])) for p in patterns)
        return "full", match, "contrôles : " + ", ".join(patterns)
    if domains:
        wanted = set(domains)
        return "full", lambda entry: entry["domain"] in wanted, "domaines : " + ", ".join(sorted(wanted))
    default = AUDIT_SCOPES.get(kind)
    if default == "evidence":
        return "evidence", None, "contrôles pour lesquels une preuve est fournie (revue d'un changement)"
    if default is None:
        return "full", None, "tous les contrôles applicables"
    wanted = set(default)
    with_profile = "architecture-profile" in wanted
    wanted.discard("architecture-profile")

    def in_default(entry):
        return entry["domain"] in wanted or (with_profile and entry["source"].startswith("profile:"))
    label = ", ".join(sorted(wanted)) + (" + contrôles du profil d'architecture" if with_profile else "")
    return "full", in_default, "domaines : " + label


# Périmètre par défaut des audits ; absent : tous les contrôles applicables.
AUDIT_SCOPES = {
    "security-audit": ("security", "devsecops"),
    "architecture-review": ("architecture", "architecture-profile"),
    "performance-audit": ("performance",),
    "testing-audit": ("testing",),
    "code-review": "evidence",
    "ai-code-challenge": "evidence",
}


def uncovered_components(contributions):
    """Composants dont les checks d'un contrôle n'ont rien donné de concluant, alors qu'un autre composant en a.

    Un check du projet entier (sans composant) ou une évaluation concluants couvrent tous les composants."""
    if any(c["status"] in CONCLUSIVE and (c["kind"] != "check" or not c.get("component")) for c in contributions):
        return []
    checks = [c for c in contributions if c["kind"] == "check" and c.get("component")]
    covered = set(c["component"] for c in checks if c["status"] in CONCLUSIVE)
    return sorted(set(c["component"] for c in checks) - covered)


def evaluate_controls(selection, check_results, evaluations, findings, scope, focus=None):
    """`scope` : « automated » (quality gate), « full » (audit) ou « evidence » (revue d'un changement).
    `focus` : prédicat restreignant le périmètre « full ». Retourne la liste des résultats de contrôles."""
    from_checks, from_evaluations, from_findings = {}, {}, {}
    for result in check_results:
        for control_id, status in result["control_statuses"].items():
            from_checks.setdefault(control_id, []).append((result, status))
    for evaluation in evaluations:
        from_evaluations.setdefault(evaluation["control_id"], []).append(evaluation)
    for finding in findings:
        if finding.get("control_id") and finding["status"] in ("OPEN", "ACCEPTED"):
            from_findings.setdefault(finding["control_id"], []).append(finding)

    results = []
    for entry in selection:
        control_id = entry["id"]
        item = dict(entry)
        contributions, notes, checks_run, finding_ids = [], [], [], []
        not_applicable_by = None

        for result, status in from_checks.get(control_id, []):
            if status == "NOT_APPLICABLE":
                continue
            checks_run.append(result["id"])
            quality = "strong" if entry["verification_mode"] == "automated" else "moderate"
            detail = (result.get("control_notes") or {}).get(control_id) or result["reason"]
            contributions.append({"status": status, "kind": "check", "ref": result["id"], "detail": detail, "quality": quality,
                                  "component": result.get("component")})
        for evaluation in from_evaluations.get(control_id, []):
            if evaluation["status"] == "NOT_APPLICABLE":
                not_applicable_by = evaluation
                continue
            quality = evaluation.get("evidence_quality") or ("moderate" if evaluation.get("evidence") else "weak")
            contributions.append({
                "status": evaluation["status"], "kind": "evaluation",
                "ref": "%s (%s)" % (evaluation["evaluator"]["name"], evaluation["evaluator"]["type"]),
                "detail": evaluation.get("justification") or "", "quality": quality,
            })
        for finding in from_findings.get(control_id, []):
            finding_ids.append(finding["id"])
            if finding.get("source") == "tool":
                continue
            status = "FAIL" if confidence_rank(finding["confidence"]) >= _CONFIDENCE["medium"] else "WARNING"
            contributions.append({"status": status, "kind": "finding", "ref": finding["id"],
                                  "detail": finding["title"], "quality": "moderate", "severity": finding["severity"]})

        applicable = entry["applicable"]
        has_evidence = bool(contributions) or not_applicable_by is not None
        if scope == "automated":
            in_scope = applicable and (has_evidence or entry["verification_mode"] == "automated")
        elif scope == "evidence":
            in_scope = applicable and has_evidence
        else:
            in_scope = applicable and (focus is None or focus(entry) or has_evidence)
        status, quality = "NOT_RUN", None
        if not applicable:
            status = "NOT_APPLICABLE"
        elif not_applicable_by is not None and not any(c["status"] == "FAIL" for c in contributions):
            status = "NOT_APPLICABLE"
            item["justification"] = "jugé non applicable par %s : %s" % (not_applicable_by["evaluator"]["name"], not_applicable_by["justification"])
        elif contributions:
            if not_applicable_by is not None:
                notes.append("conflit : jugé non applicable par %s mais un échec est constaté" % not_applicable_by["evaluator"]["name"])
            status = max(contributions, key=lambda c: _ORDER[c["status"]])["status"]
            same = [c for c in contributions if c["status"] == status]
            quality = max((c["quality"] for c in same), key=lambda q: _QUALITY[q])
            for c in contributions:
                if c["status"] not in CONCLUSIVE:
                    notes.append("%s %s : %s" % (c["ref"], c["status"], c["detail"]))
            if (status in ("PASS", "WARNING") and entry["verification_mode"] == "automated_and_manual"
                    and not any(c["kind"] == "evaluation" for c in contributions)):
                notes.append("volet manuel non évalué : preuve partielle")
                quality = "moderate" if quality == "strong" else quality
            uncovered = uncovered_components(contributions) if status in ("PASS", "WARNING") else []
            if uncovered:
                notes.append("preuve partielle : aucun check concluant pour le(s) composant(s) %s"
                             % ", ".join(uncovered))
                if status == "PASS":
                    # Le PASS d'un composant ne prouve rien pour un autre : jamais de PASS sans preuve.
                    status, quality = "NOT_RUN", None
        else:
            notes.append("aucune preuve : ni check exécuté, ni évaluation")

        fail_sources = sorted(set(c["kind"] for c in contributions if c["status"] == "FAIL"))
        item.update({
            "status": status,
            "in_scope": in_scope,
            "evidence_quality": quality,
            "evidence": [{"kind": c["kind"], "ref": c["ref"], "status": c["status"], "detail": c["detail"]} for c in contributions],
            "fail_sources": fail_sources,
            "checks_run": checks_run,
            "finding_ids": finding_ids,
            "notes": notes,
        })
        results.append(item)
    return results


def _label(control):
    return "%s (%s) %s — %s" % (control["id"], control["severity"], control["status"], control["title"])


def decide(controls, findings, exceptions, policy, kind, approvals=(), commit=None):
    block = set(policy["block_on_severity"])
    need = set(policy["evidence_required_severity"])
    min_confidence = confidence_rank(policy["findings"]["min_confidence_to_block"])
    blocking, missing, conditions, limitations = [], [], [], []
    used = {}
    in_scope = [c for c in controls if c["in_scope"] and c["status"] != "NOT_APPLICABLE"]
    evaluated = [c for c in in_scope if c["status"] in CONCLUSIVE]

    def cover_text(exc):
        used[exc["id"]] = exc
        return "couvert par l'exception %s jusqu'au %s" % (exc["id"], exc["expires_at"])

    blocked_controls = set()
    for control in in_scope:
        exc = covering_exception(exceptions, control_id=control["id"], check_ids=control["checks_run"])
        status = control["status"]
        if status == "FAIL":
            if control["fail_sources"] == ["finding"]:
                continue  # décidé ci-dessous à partir des findings eux-mêmes
            if exc:
                conditions.append("%s : %s" % (_label(control), cover_text(exc)))
            elif control["severity"] in block:
                blocking.append(_label(control))
                blocked_controls.add(control["id"])
            else:
                conditions.append("%s : non bloquant pour la politique %s" % (_label(control), policy["id"]))
        elif status in ("NOT_RUN", "ERROR"):
            reason = "; ".join(control["notes"]) or "preuve absente"
            if exc:
                conditions.append("%s : %s" % (_label(control), cover_text(exc)))
            elif control["severity"] in need:
                missing.append("%s : %s" % (_label(control), reason))
            else:
                limitations.append("%s : %s" % (_label(control), reason))
        elif status == "WARNING":
            conditions.append(_label(control))

    for finding in findings:
        if finding["status"] == "FIXED":
            continue
        if finding.get("source") == "tool" and finding.get("control_id") in blocked_controls:
            continue  # déjà représenté par le contrôle bloquant (détail dans la section Findings)
        label = "%s [%s, confiance %s] %s" % (finding["id"], finding["severity"], finding["confidence"], finding["title"])
        if finding["status"] == "FALSE_POSITIVE":
            if not str(finding.get("status_justification") or "").strip():
                conditions.append("%s : marqué faux positif sans justification" % label)
            continue
        exc = covering_exception(exceptions, finding_id=finding["id"], finding_severity=finding["severity"], policy=policy)
        if exc is None and finding.get("control_id"):
            exc = covering_exception(exceptions, control_id=finding["control_id"])
        if finding["status"] == "ACCEPTED" and exc is None:
            label += " (accepté sans exception active : traité comme ouvert)"
        if finding["severity"] == "info":
            continue
        if exc:
            conditions.append("%s : %s" % (label, cover_text(exc)))
        elif finding["severity"] in block and confidence_rank(finding["confidence"]) >= min_confidence:
            blocking.append(label)
        elif finding["severity"] in block:
            conditions.append("%s : hypothèse à confirmer (confiance insuffisante pour bloquer)" % label)
        else:
            conditions.append("%s : non bloquant pour la politique %s" % (label, policy["id"]))

    for exc in exceptions:
        if exc["state"] != "active":
            conditions.append("exception %s %s : ne couvre rien (%s)" % (exc["id"], exc["state"], "; ".join(exc["problems"])))

    if kind == "release-readiness" and policy["release"]["require_human_approval"]:
        relevant = [a for a in approvals if a["role"] == "release_approver"
                    and (not commit or not a.get("commit") or commit.startswith(a["commit"]))]
        if any(a["decision"] == "rejected" for a in relevant):
            blocking.append("mise en production refusée par %s" % ", ".join(a["name"] for a in relevant if a["decision"] == "rejected"))
        elif not any(a["decision"] in ("approved", "approved_with_conditions") for a in relevant):
            conditions.append("validation humaine de mise en production absente (rôle release_approver, engineering-framework/project/approvals.yml)")

    if not evaluated:
        missing.append("aucun contrôle n'a pu être évalué")

    if blocking:
        decision = "NO_GO"
    elif missing:
        decision = "INSUFFICIENT_EVIDENCE"
    elif conditions:
        decision = "GO_WITH_CONDITIONS"
    else:
        decision = "GO"
    rationale = [
        "%d contrôle(s) dans le périmètre, %d évalué(s) de façon concluante" % (len(in_scope), len(evaluated)),
        "politique %s : blocage à partir de %s ; preuve exigée pour %s" % (
            policy["id"], ", ".join(sorted(block, key=_sev_order)) or "—", ", ".join(sorted(need, key=_sev_order)) or "—"),
        "%d élément(s) bloquant(s), %d preuve(s) manquante(s), %d condition(s)" % (len(blocking), len(missing), len(conditions)),
    ]
    return {
        "decision": decision,
        "rationale": rationale,
        "blocking": blocking,
        "missing_evidence": missing,
        "conditions": conditions,
        "limitations": limitations,
        "exceptions_used": sorted(used),
    }


def _sev_order(severity):
    return ["critical", "high", "medium", "low", "info"].index(severity)
