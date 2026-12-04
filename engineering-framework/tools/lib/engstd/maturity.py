"""Évaluation de maturité : indicateur de pilotage, jamais une certification.

Pour chaque domaine de maturité :
  poids = severity_weights[sévérité] ; crédit = poids × status_credit[statut] × facteur de qualité de preuve
  score = 100 × Σ crédits / Σ poids (contrôles applicables du périmètre)
  couverture = Σ poids évalués (statut ≠ NOT_RUN/ERROR) / Σ poids
Plafonds : un contrôle critique en échec ou non vérifié plafonne le domaine et le score global,
quel que soit le nombre de contrôles réussis. Sous la couverture minimale, aucun niveau n'est attribué.
"""


def _level(score, coverage, model):
    if score is None:
        return None, "non évalué"
    if coverage < model["minimum_coverage"]:
        return None, "preuves insuffisantes"
    for level in model["levels"]:
        if score >= level["min_score"]:
            return level["level"], level["label"]
    return None, "non évalué"


def assess(controls, catalog, model):
    weights = model["severity_weights"]
    credits = model["status_credit"]
    quality_factor = model["evidence_quality_factor"]
    titles = dict((d["id"], d["title"]) for d in model["domains"])
    buckets = dict((d["id"], {"weight": 0.0, "credit": 0.0, "evaluated": 0.0, "caps": [], "controls": 0}) for d in model["domains"])
    total = {"weight": 0.0, "credit": 0.0, "evaluated": 0.0, "caps": []}

    for control in controls:
        if not control["in_scope"] or control["status"] == "NOT_APPLICABLE":
            continue
        weight = float(weights.get(control["severity"], 0))
        if weight == 0:
            continue
        domain = catalog.domains.get(control["domain"], {}).get("maturity_domain", control["domain"])
        bucket = buckets.setdefault(domain, {"weight": 0.0, "credit": 0.0, "evaluated": 0.0, "caps": [], "controls": 0})
        factor = quality_factor.get(control.get("evidence_quality") or "moderate", 0.8)
        credit = weight * float(credits.get(control["status"], 0.0)) * factor
        evaluated = control["status"] not in ("NOT_RUN", "ERROR")
        for target in (bucket, total):
            target["weight"] += weight
            target["credit"] += credit
            target["evaluated"] += weight if evaluated else 0.0
        bucket["controls"] += 1
        for cap in model["caps"]:
            if control["severity"] == cap["severity"] and control["status"] in cap["statuses"]:
                bucket["caps"].append({"control": control["id"], "cap": cap["domain_cap"], "explanation": cap["explanation"]})
                total["caps"].append({"control": control["id"], "cap": cap["global_cap"], "explanation": cap["explanation"]})

    domains = []
    for domain_id in [d["id"] for d in model["domains"]] + sorted(set(buckets) - set(titles)):
        bucket = buckets[domain_id]
        if bucket["weight"] == 0:
            domains.append({"id": domain_id, "title": titles.get(domain_id, domain_id), "score": None, "raw_score": None,
                            "coverage": None, "level": None, "label": "non évalué", "controls": 0, "caps": []})
            continue
        raw = 100.0 * bucket["credit"] / bucket["weight"]
        score = min([raw] + [c["cap"] for c in bucket["caps"]])
        coverage = bucket["evaluated"] / bucket["weight"]
        level, label = _level(score, coverage, model)
        domains.append({"id": domain_id, "title": titles.get(domain_id, domain_id), "score": round(score, 1),
                        "raw_score": round(raw, 1), "coverage": round(coverage, 2), "level": level, "label": label,
                        "controls": bucket["controls"], "caps": bucket["caps"]})

    if total["weight"]:
        raw = 100.0 * total["credit"] / total["weight"]
        score = min([raw] + [c["cap"] for c in total["caps"]])
        coverage = total["evaluated"] / total["weight"]
        level, label = _level(score, coverage, model)
        overall = {"score": round(score, 1), "raw_score": round(raw, 1), "coverage": round(coverage, 2), "level": level, "label": label}
    else:
        overall = {"score": None, "raw_score": None, "coverage": None, "level": None, "label": "non évalué"}
    caps = sorted(dict((c["control"], c) for c in total["caps"]).values(), key=lambda c: (c["cap"], c["control"]))
    return {"global": overall, "domains": domains, "caps_applied": caps, "minimum_coverage": model["minimum_coverage"],
            "disclaimer": model["disclaimer"].strip()}
