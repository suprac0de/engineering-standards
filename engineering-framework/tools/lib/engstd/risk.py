"""Calcul explicable du niveau de risque à partir des faits du profil (modèle core/risk/risk-model.yml)."""

from . import tier_rank
from .facts import UNKNOWN, matches


def _display(value):
    if isinstance(value, list):
        return "[" + ", ".join(str(v) for v in value) + "]" if value else "[] (aucune)"
    if isinstance(value, bool):
        return "oui" if value else "non"
    return str(value)


def compute_risk(fact, model):
    """`fact(nom)` retourne la valeur d'un fait ou UNKNOWN.

    Retourne {tier, reasons, assumptions, factors, escalations, default_policy}.
    """
    unknown_tier = model["unknown_value_tier"]
    tier = "low"
    reasons, assumptions, factors, escalations = [], [], [], []
    for factor in model["factors"]:
        value = fact(factor["fact"])
        if value is UNKNOWN:
            factor_tier = unknown_tier
            assumptions.append("%s non renseigné : niveau « %s » retenu par prudence" % (factor["label"], unknown_tier))
        elif "non_empty_list_tier" in factor and isinstance(value, list):
            factor_tier = factor["non_empty_list_tier"] if value else factor.get("empty_list_tier", "low")
        else:
            factor_tier = factor["mapping"].get(str(value))
            if factor_tier is None:
                factor_tier = unknown_tier
                assumptions.append("%s = %s : valeur non prévue par le modèle, niveau « %s » retenu" % (factor["label"], _display(value), unknown_tier))
        factors.append({
            "id": factor["id"], "label": factor["label"], "fact": factor["fact"],
            "value": None if value is UNKNOWN else value, "known": value is not UNKNOWN, "tier": factor_tier,
        })
        reasons.append("%s = %s → %s" % (factor["label"], "non renseigné" if value is UNKNOWN else _display(value), factor_tier))
        if tier_rank(factor_tier) > tier_rank(tier):
            tier = factor_tier

    for escalation in model.get("escalations", []):
        values = [(cond, fact(cond["fact"])) for cond in escalation["when"]]
        if any(value is UNKNOWN for _, value in values):
            unknown = sorted(set(cond["fact"] for cond, value in values if value is UNKNOWN))
            escalations.append({"id": escalation["id"], "applied": False, "evaluable": False})
            assumptions.append("escalade « %s » non évaluable (%s non renseigné)" % (escalation["explanation"], ", ".join(unknown)))
            continue
        if all(matches(value, cond) for cond, value in values):
            applied = tier_rank(escalation["min_tier"]) > tier_rank(tier)
            escalations.append({"id": escalation["id"], "applied": True, "evaluable": True, "min_tier": escalation["min_tier"]})
            reasons.append("escalade : %s → au moins %s%s" % (
                escalation["explanation"], escalation["min_tier"], "" if applied else " (déjà atteint)"))
            if applied:
                tier = escalation["min_tier"]
        else:
            escalations.append({"id": escalation["id"], "applied": False, "evaluable": True})

    return {
        "tier": tier,
        "reasons": reasons,
        "assumptions": assumptions,
        "factors": factors,
        "escalations": escalations,
        "default_policy": model["default_policy_by_tier"][tier],
    }
