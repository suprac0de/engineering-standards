"""engstd — moteur de l'Engineering Standards Platform.

Le moteur ne contient aucune règle propre à une technologie : il lit le catalogue de contrôles,
les Technology Packs, les Architecture Profiles et les fichiers du projet, puis exécute,
évalue et rend compte.
"""

ENGINE_VERSION = "2.0.0"
SCHEMA_VERSION = 1

STATUSES = ("PASS", "FAIL", "WARNING", "NOT_APPLICABLE", "NOT_RUN", "ERROR")
VERDICTS = ("GO", "GO_WITH_CONDITIONS", "NO_GO", "INSUFFICIENT_EVIDENCE")
SEVERITIES = ("critical", "high", "medium", "low", "info")
RISK_TIERS = ("low", "moderate", "high", "critical")
CONFIDENCES = ("high", "medium", "low")


def severity_rank(severity):
    """critical=4 … info=0 ; valeur inconnue = 0."""
    order = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}
    return order.get(severity, 0)


def tier_rank(tier):
    return {"low": 0, "moderate": 1, "high": 2, "critical": 3}.get(tier, 0)
