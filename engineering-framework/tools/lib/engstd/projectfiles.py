"""Fichiers propres au projet : exceptions, findings, évaluations, validations humaines, configuration des gates.

Tous sont validés par schéma. Un fichier explicitement fourni et invalide est une erreur de configuration
(code retour 2) : le moteur ne travaille jamais sur des données qu'il n'a pas pu valider.
"""

import datetime
import os

from . import schema as jsonschema_lite
from . import severity_rank
from .errors import ConfigError
from .yamlio import load_data


def _schema(framework_root, name):
    return jsonschema_lite.load_schema(os.path.join(framework_root, "core", "schemas", name))


def load_validated(path, framework_root, schema_name):
    data = load_data(path)
    if data is None:
        raise ConfigError("fichier vide : %s" % path)
    errors = jsonschema_lite.validate(data, _schema(framework_root, schema_name))
    if errors:
        raise ConfigError("%s invalide (%s) :\n  - %s" % (path, schema_name, "\n  - ".join(errors[:20])))
    return data


def parse_date(text):
    return datetime.date.fromisoformat(str(text)[:10])


# -- exceptions --------------------------------------------------------------------------------

def load_exceptions(path, framework_root, policy, as_of, catalog=None):
    """Retourne la liste des exceptions enrichies de `state` (active | expired | invalid) et `problems`."""
    if not path or not os.path.isfile(path):
        return []
    data = load_validated(path, framework_root, "exceptions.schema.json")
    rules = policy["exceptions"]
    seen = set()
    result = []
    for raw in data["exceptions"]:
        exc = dict(raw)
        problems = []
        if exc["id"] in seen:
            problems.append("identifiant dupliqué")
        seen.add(exc["id"])
        approved, expires = parse_date(exc["approved_at"]), parse_date(exc["expires_at"])
        targets = exc.get("targets") or {}
        if not any(targets.get(key) for key in ("control_ids", "check_ids", "finding_ids")):
            problems.append("aucune cible (control_ids, check_ids ou finding_ids)")
        if expires < approved:
            problems.append("expiration antérieure à l'approbation")
        if approved > as_of:
            problems.append("date d'approbation dans le futur")
        duration = (expires - approved).days
        if duration > rules["max_duration_days"]:
            problems.append("durée %d jours > maximum de la politique %s (%d jours)" % (duration, policy["id"], rules["max_duration_days"]))
        if rules["require_approver"] and not str(exc.get("approved_by", "")).strip():
            problems.append("approbateur requis par la politique")
        if catalog is not None:
            for control_id in targets.get("control_ids") or []:
                control = catalog.controls.get(control_id)
                if control is None:
                    problems.append("contrôle inconnu : %s" % control_id)
                elif control["severity"] not in rules["allowed_severities"]:
                    problems.append("la politique %s n'autorise pas d'exception sur un contrôle %s (%s)" % (policy["id"], control["severity"], control_id))
            for check_id in targets.get("check_ids") or []:
                check = catalog.checks.get(check_id.split("@")[0])
                if check is not None and check["severity"] not in rules["allowed_severities"]:
                    problems.append("la politique %s n'autorise pas d'exception sur un check %s (%s)" % (policy["id"], check["severity"], check_id))
        if problems:
            exc["state"] = "invalid"
        elif expires < as_of:
            exc["state"] = "expired"
            problems.append("expirée le %s" % exc["expires_at"])
        else:
            exc["state"] = "active"
        exc["problems"] = problems
        result.append(exc)
    return result


def covering_exception(exceptions, control_id=None, check_ids=(), finding_id=None, finding_severity=None, policy=None):
    """Première exception active couvrant la cible, ou None. Une exception ne change jamais un statut."""
    for exc in exceptions:
        if exc.get("state") != "active":
            continue
        targets = exc.get("targets") or {}
        if control_id and control_id in (targets.get("control_ids") or []):
            return exc
        if finding_id and finding_id in (targets.get("finding_ids") or []):
            if policy and finding_severity and finding_severity not in policy["exceptions"]["allowed_severities"]:
                continue
            return exc
        for check_id in check_ids:
            if check_id in (targets.get("check_ids") or []) or check_id.split("@")[0] in (targets.get("check_ids") or []):
                return exc
    return None


# -- findings, évaluations, validations ---------------------------------------------------------

def load_findings(paths, framework_root):
    findings, seen = [], set()
    for path in paths or []:
        data = load_validated(path, framework_root, "finding.schema.json")
        for finding in data["findings"]:
            if finding["id"] in seen:
                raise ConfigError("finding dupliqué %s (%s)" % (finding["id"], path))
            seen.add(finding["id"])
            item = dict(finding)
            item["_file"] = path
            findings.append(item)
    return findings


def load_evaluations(paths, framework_root, catalog):
    """Retourne (évaluations, avertissements). Chaque évaluation porte son évaluateur."""
    evaluations, warnings = [], []
    for path in paths or []:
        data = load_validated(path, framework_root, "evaluations.schema.json")
        evaluator = data["evaluator"]
        for raw in data["evaluations"]:
            item = dict(raw)
            item["evaluator"] = evaluator
            if item["control_id"] not in catalog.controls:
                warnings.append("%s : contrôle inconnu %s (évaluation ignorée)" % (path, item["control_id"]))
                continue
            if item["status"] in ("PASS", "FAIL", "WARNING") and not item.get("evidence"):
                warnings.append("%s : %s %s sans preuve — qualité de preuve « weak »" % (path, item["control_id"], item["status"]))
                item["evidence_quality"] = "weak"
            if item["status"] == "NOT_APPLICABLE" and len(str(item.get("justification") or "").strip()) < 10:
                warnings.append("%s : %s déclaré NOT_APPLICABLE sans justification — traité comme NOT_RUN" % (path, item["control_id"]))
                item["status"] = "NOT_RUN"
            evaluations.append(item)
    return evaluations, warnings


def load_approvals(path, framework_root):
    if not path or not os.path.isfile(path):
        return []
    return load_validated(path, framework_root, "approvals.schema.json")["approvals"]


# -- configuration des gates ----------------------------------------------------------------------

def load_project_gates(path, framework_root, catalog):
    """Retourne {params, disabled, overrides, checks, warnings}."""
    config = {"params": {}, "disabled": {}, "overrides": {}, "checks": [], "warnings": []}
    if not path or not os.path.isfile(path):
        return config
    data = load_validated(path, framework_root, "project-quality-gates.schema.json")
    for name, value in (data.get("params") or {}).items():
        if value.startswith("-") or any(ch in value for ch in "\r\n\x00"):
            raise ConfigError("paramètre %s refusé : une valeur ne commence pas par « - » et ne contient pas de saut de ligne" % name)
        config["params"][name] = value
    for entry in data.get("disabled") or []:
        config["disabled"][entry["check"]] = entry["justification"]
        if entry["check"] not in catalog.checks:
            config["warnings"].append("disabled : check inconnu %s" % entry["check"])
    for check_id, override in (data.get("overrides") or {}).items():
        if check_id not in catalog.checks:
            config["warnings"].append("overrides : check inconnu %s" % check_id)
        config["overrides"][check_id] = override
    custom = data.get("checks") or []
    if custom:
        wrapper = {"schema_version": 1, "checks": custom}
        errors = jsonschema_lite.validate(wrapper, _schema(framework_root, "checks.schema.json"))
        if errors:
            raise ConfigError("%s : checks du projet invalides :\n  - %s" % (path, "\n  - ".join(errors[:20])))
        for check in custom:
            if check["id"] in catalog.checks:
                raise ConfigError("%s : le check %s existe déjà dans le framework (utiliser `overrides`)" % (path, check["id"]))
            for control_id in check["controls"]:
                if control_id not in catalog.controls:
                    raise ConfigError("%s : check %s, contrôle inconnu %s" % (path, check["id"], control_id))
            item = dict(check)
            item["_source"] = "project"
            item["_file"] = path
            config["checks"].append(item)
    return config


def blocking_severities(policy):
    return set(policy["block_on_severity"])


def at_or_above(severity, threshold):
    return severity_rank(severity) >= severity_rank(threshold)
