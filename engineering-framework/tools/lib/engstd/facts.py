"""Registre des faits du profil projet utilisables dans les conditions d'applicabilité et le modèle de risque.

Un fait vaut UNKNOWN lorsqu'il est absent, vide (pour un scalaire) ou à REPLACE_ME.
Les conditions portant sur un fait inconnu sont traitées de manière prudente par l'appelant.
"""


class _Unknown(object):
    """Sentinelle : valeur non renseignée dans le profil."""

    def __repr__(self):
        return "UNKNOWN"

    def __bool__(self):
        return False


UNKNOWN = _Unknown()

PLACEHOLDER = "REPLACE_ME"

# fait -> (type, valeurs admises ou None)
FACTS = {
    "project.business_criticality": ("enum", ["low", "medium", "high", "critical"]),
    "project.data_classification": ("enum", ["public", "internal", "confidential", "restricted"]),
    "project.network_exposure": ("enum", ["isolated", "internal", "partner", "internet"]),
    "project.application_type": ("enum", ["web-application", "api", "spa-frontend", "mobile-app", "cli", "library", "batch", "desktop", "internal-tool"]),
    "project.availability_target": ("enum", ["best-effort", "business-hours", "high", "critical"]),
    "project.multi_tenant": ("bool", None),
    "project.regulated_or_contractual_requirements": ("list", None),
    "project.features": ("list", None),
    "project.components": ("list", ["backend", "frontend", "mobile", "infrastructure"]),
    "deployment.containerized": ("bool", None),
    "architecture.style": ("enum", ["monolith", "modular-monolith", "microservices", "hybrid", "serverless"]),
    "architecture.internal_structure": ("enum", ["layered", "hexagonal", "clean", "none"]),
}


def is_unknown(value):
    return value is UNKNOWN


def matches(value, condition):
    """Évalue une condition {fact, equals|in} sur une valeur connue.

    Pour une valeur de type liste, `in` est vrai si au moins un élément appartient à l'ensemble
    et `equals` si la liste contient la valeur.
    """
    if "equals" in condition:
        expected = condition["equals"]
        if isinstance(value, list):
            return expected in value
        return value == expected
    if "in" in condition:
        allowed = condition["in"]
        if isinstance(value, list):
            return any(item in allowed for item in value)
        return value in allowed
    return False
