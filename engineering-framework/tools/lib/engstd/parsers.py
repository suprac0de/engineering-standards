"""Analyse des rapports d'outils vers un format commun.

Résultat : liste de dicts {rule_id, title, severity, file, line, message, help}.
Aucune valeur secrète n'est reprise (gitleaks : ni `Secret` ni `Match`).
Une sortie illisible lève ParseError : le check devient ERROR, jamais PASS.
"""

import json


class ParseError(Exception):
    pass


def _load(text):
    try:
        return json.loads(text)
    except ValueError as exc:
        raise ParseError("JSON illisible : %s" % exc)


def _sev_word(word, default="medium"):
    mapping = {
        "critical": "critical", "high": "high", "error": "high",
        "medium": "medium", "moderate": "medium", "warning": "medium",
        "low": "low", "info": "info", "note": "low", "none": "info", "informational": "info",
    }
    return mapping.get(str(word or "").strip().lower(), default)


def parse_semgrep(text):
    data = _load(text)
    if not isinstance(data, dict) or "results" not in data:
        raise ParseError("format Semgrep inattendu (clé `results` absente)")
    findings = []
    for item in data["results"]:
        extra = item.get("extra") or {}
        findings.append({
            "rule_id": item.get("check_id", "semgrep"),
            "title": (extra.get("message") or item.get("check_id", "")).strip().split("\n")[0][:200],
            "severity": _sev_word(extra.get("severity")),
            "file": item.get("path"),
            "line": (item.get("start") or {}).get("line"),
            "message": (extra.get("message") or "").strip(),
            "help": ", ".join(str(c) for c in ((extra.get("metadata") or {}).get("cwe") or [])[:3]),
        })
    return findings


def parse_trivy(text):
    data = _load(text)
    if not isinstance(data, dict):
        raise ParseError("format Trivy inattendu")
    findings = []
    for result in data.get("Results") or []:
        target = result.get("Target")
        for vuln in result.get("Vulnerabilities") or []:
            fixed = vuln.get("FixedVersion")
            findings.append({
                "rule_id": vuln.get("VulnerabilityID", "trivy-vuln"),
                "title": "%s %s : %s" % (vuln.get("PkgName"), vuln.get("InstalledVersion"), vuln.get("VulnerabilityID")),
                "severity": _sev_word(vuln.get("Severity")),
                "file": target,
                "line": None,
                "message": (vuln.get("Title") or "").strip(),
                "help": ("version corrigée : %s" % fixed) if fixed else "aucune version corrigée publiée",
            })
        for misconf in result.get("Misconfigurations") or []:
            if misconf.get("Status") not in (None, "FAIL"):
                continue
            findings.append({
                "rule_id": misconf.get("AVDID") or misconf.get("ID") or "trivy-config",
                "title": (misconf.get("Title") or misconf.get("ID") or "").strip(),
                "severity": _sev_word(misconf.get("Severity")),
                "file": target,
                "line": (misconf.get("CauseMetadata") or {}).get("StartLine"),
                "message": (misconf.get("Message") or "").strip(),
                "help": (misconf.get("Resolution") or "").strip(),
            })
        for secret in result.get("Secrets") or []:
            findings.append({
                "rule_id": secret.get("RuleID", "trivy-secret"),
                "title": (secret.get("Title") or "secret détecté").strip(),
                "severity": _sev_word(secret.get("Severity"), "high"),
                "file": target,
                "line": secret.get("StartLine"),
                "message": "secret potentiel détecté (valeur non reproduite)",
                "help": "",
            })
    return findings


def parse_gitleaks(text):
    data = _load(text) if text.strip() else []
    if not isinstance(data, list):
        raise ParseError("format gitleaks inattendu (liste attendue)")
    findings = []
    for leak in data:
        findings.append({
            "rule_id": leak.get("RuleID", "gitleaks"),
            "title": "Secret potentiel : %s" % (leak.get("Description") or leak.get("RuleID")),
            "severity": "critical",
            "file": leak.get("File"),
            "line": leak.get("StartLine"),
            "message": "Valeur ressemblant à un secret (%s)%s. La valeur n'est pas reproduite dans ce rapport." % (
                leak.get("RuleID"), (", commit %s" % leak["Commit"][:12]) if leak.get("Commit") else ""),
            "help": "Révoquer et remplacer le secret s'il est réel, puis le retirer de l'historique si nécessaire.",
        })
    return findings


def parse_npm_audit(text):
    data = _load(text)
    if not isinstance(data, dict):
        raise ParseError("format npm audit inattendu")
    findings = []
    if "vulnerabilities" in data:  # npm >= 7
        for name, vuln in sorted(data["vulnerabilities"].items()):
            titles = [v.get("title") for v in vuln.get("via") or [] if isinstance(v, dict) and v.get("title")]
            fix = vuln.get("fixAvailable")
            findings.append({
                "rule_id": "npm-audit:%s" % name,
                "title": "%s %s : %s" % (name, vuln.get("range", ""), titles[0] if titles else "dépendance vulnérable (transitive)"),
                "severity": _sev_word(vuln.get("severity")),
                "file": "package-lock.json",
                "line": None,
                "message": "; ".join(titles) or "vulnérable via : %s" % ", ".join(str(v) for v in vuln.get("via") or []),
                "help": "correctif disponible" if fix else "aucun correctif automatique",
            })
    elif "advisories" in data:  # npm 6
        for advisory in data["advisories"].values():
            findings.append({
                "rule_id": "npm-audit:%s" % advisory.get("id"),
                "title": "%s : %s" % (advisory.get("module_name"), advisory.get("title")),
                "severity": _sev_word(advisory.get("severity")),
                "file": "package-lock.json",
                "line": None,
                "message": advisory.get("overview", "")[:500],
                "help": advisory.get("recommendation", ""),
            })
    else:
        raise ParseError("format npm audit inattendu (ni `vulnerabilities` ni `advisories`)")
    return findings


def _security_severity(score):
    try:
        value = float(score)
    except (TypeError, ValueError):
        return None
    if value >= 9.0:
        return "critical"
    if value >= 7.0:
        return "high"
    if value >= 4.0:
        return "medium"
    if value > 0:
        return "low"
    return "info"


def parse_sarif(text):
    data = _load(text)
    if not isinstance(data, dict) or "runs" not in data:
        raise ParseError("format SARIF inattendu (clé `runs` absente)")
    findings = []
    for run in data["runs"]:
        rules = {}
        for rule in ((run.get("tool") or {}).get("driver") or {}).get("rules") or []:
            rules[rule.get("id")] = rule
        for result in run.get("results") or []:
            rule_id = result.get("ruleId") or "sarif"
            rule = rules.get(rule_id) or {}
            severity = _security_severity((rule.get("properties") or {}).get("security-severity"))
            if severity is None:
                severity = _sev_word(result.get("level") or (rule.get("defaultConfiguration") or {}).get("level") or "warning")
            location = ((result.get("locations") or [{}])[0].get("physicalLocation") or {})
            message = ((result.get("message") or {}).get("text") or "").strip()
            findings.append({
                "rule_id": rule_id,
                "title": message.split("\n")[0][:200] or rule_id,
                "severity": severity,
                "file": (location.get("artifactLocation") or {}).get("uri"),
                "line": (location.get("region") or {}).get("startLine"),
                "message": message,
                "help": ((rule.get("help") or {}).get("text") or "")[:300],
            })
    return findings


PARSERS = {
    "semgrep-json": parse_semgrep,
    "trivy-json": parse_trivy,
    "gitleaks-json": parse_gitleaks,
    "npm-audit-json": parse_npm_audit,
    "sarif": parse_sarif,
}
