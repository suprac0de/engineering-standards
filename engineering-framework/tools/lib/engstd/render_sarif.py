"""Rendu SARIF 2.1.0 des findings d'un rapport (intégration GitHub code scanning, GitLab, IDE).

- un résultat par finding OPEN, ACCEPTED ou FALSE_POSITIVE (les deux derniers avec `suppressions`) ;
- `ruleId` = contrôle du catalogue (ou check, à défaut) ; les règles décrivent les contrôles ;
- `partialFingerprints` stables pour le suivi entre analyses.
"""

from . import ENGINE_VERSION

SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"
_LEVEL = {"critical": "error", "high": "error", "medium": "warning", "low": "note", "info": "none"}
_SECURITY_SEVERITY = {"critical": "9.5", "high": "8.0", "medium": "5.5", "low": "3.0", "info": "0.0"}


def render_sarif(report, catalog):
    rules, rule_index, results = [], {}, []
    for finding in report["findings"]:
        if finding["status"] == "FIXED":
            continue
        rule_id = finding.get("control_id") or finding.get("check_id") or "ENGSTD-UNMAPPED"
        if rule_id not in rule_index:
            control = catalog.controls.get(rule_id) if catalog else None
            rule = {
                "id": rule_id,
                "name": rule_id.replace("-", ""),
                "shortDescription": {"text": control["title"] if control else rule_id},
                "properties": {"tags": [control["domain"]] if control else []},
            }
            if control:
                rule["fullDescription"] = {"text": " ".join(control["requirement"].split())}
                rule["help"] = {"text": " ".join(control["remediation"].split())}
                rule["properties"]["security-severity"] = _SECURITY_SEVERITY[control["severity"]]
            rule_index[rule_id] = len(rules)
            rules.append(rule)
        result = {
            "ruleId": rule_id,
            "ruleIndex": rule_index[rule_id],
            "level": _LEVEL.get(finding["severity"], "warning"),
            "message": {"text": "%s — %s" % (finding["title"], finding["description"])},
            "partialFingerprints": {"engstd/v1": finding.get("fingerprint") or finding["id"]},
            "properties": {
                "engstd-id": finding["id"], "severity": finding["severity"], "confidence": finding["confidence"],
                "status": finding["status"], "source": finding["source"],
            },
        }
        location = finding.get("location") or {}
        if location.get("file"):
            physical = {"artifactLocation": {"uri": location["file"].replace("\\", "/"), "uriBaseId": "%SRCROOT%"}}
            if location.get("line"):
                physical["region"] = {"startLine": int(location["line"])}
            result["locations"] = [{"physicalLocation": physical}]
        if finding["status"] in ("ACCEPTED", "FALSE_POSITIVE"):
            result["suppressions"] = [{
                "kind": "external",
                "status": "accepted",
                "justification": finding.get("status_justification") or finding.get("exception_id") or finding["status"],
            }]
        results.append(result)
    return {
        "$schema": SARIF_SCHEMA,
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {
                "name": "engstd",
                "version": ENGINE_VERSION,
                "informationUri": "https://github.com/suprac0de/engineering-standards",
                "rules": rules,
            }},
            "automationDetails": {"id": "%s/%s" % (report["kind"], report["report_id"])},
            "originalUriBaseIds": {"%SRCROOT%": {"description": {"text": "Racine du projet analysé"}}},
            "results": results,
        }],
    }
