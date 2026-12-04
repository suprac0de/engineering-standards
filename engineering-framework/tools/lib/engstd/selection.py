"""Sélection explicable des contrôles applicables.

Chaque contrôle reçoit une décision (applicable ou non), une justification et la liste des hypothèses
faites lorsqu'une information manque. Règle de prudence : une information inconnue n'écarte jamais
un contrôle du Core ou d'un pack ; elle le retient et l'hypothèse est consignée.
Exception assumée : sans style d'architecture renseigné, aucun contrôle de profil n'est ajouté
(on ne peut pas choisir entre des profils incompatibles) et la limite est signalée.
"""

from . import tier_rank
from .catalog import sort_controls
from .facts import UNKNOWN, matches


class SelectionContext(object):
    def __init__(self, catalog, profile, detection, risk):
        self.catalog = catalog
        self.profile = profile
        self.detection = detection
        self.risk = risk
        self.notes = []

        detected_types = set(c["component"] for c in detection["components"])
        if detection["feature_hints"].get("iac"):
            detected_types.add("infrastructure")
        declared = profile.fact("project.components")
        if declared is UNKNOWN:
            self.components = detected_types if detected_types else UNKNOWN
            if self.components is UNKNOWN:
                self.notes.append("aucun composant déclaré ni détecté : les contrôles propres à un type de composant sont retenus par prudence")
        else:
            self.components = set(declared)
            for extra in sorted(detected_types - self.components):
                self.notes.append("composant « %s » détecté mais non déclaré dans project.components" % extra)

        hints = detection["feature_hints"]
        declared_features = profile.fact("project.features")
        if declared_features is UNKNOWN:
            self.features = UNKNOWN
            self.notes.append("project.features non renseigné : les contrôles conditionnels sont retenus par prudence")
        else:
            self.features = set(declared_features)
            for feature in sorted(set(hints) - self.features):
                self.features.add(feature)
                self.notes.append("fonctionnalité « %s » ajoutée car détectée (%s)" % (feature, ", ".join(hints[feature][:3])))

        self.style = profile.fact("architecture.style")
        if self.style is UNKNOWN:
            self.notes.append("architecture.style non renseigné : aucun contrôle de profil d'architecture n'est sélectionné")

        explicit = profile.technology_packs
        detected_packs = set(c["pack"] for c in detection["components"])
        self.active_packs = set(explicit) if explicit is not None else detected_packs
        for pack_id in sorted(self.active_packs):
            pack = catalog.packs.get(pack_id)
            if pack is None:
                self.notes.append("pack déclaré inconnu : %s" % pack_id)
            elif pack["status"] != "implemented":
                self.notes.append("pack %s planifié : aucun contrôle spécifique" % pack_id)

    def fact(self, name):
        if name == "project.features":
            return UNKNOWN if self.features is UNKNOWN else sorted(self.features)
        if name == "project.components":
            return UNKNOWN if self.components is UNKNOWN else sorted(self.components)
        return self.profile.fact(name)


def _describe(condition):
    if "equals" in condition:
        return "%s = %r" % (condition["fact"], condition["equals"])
    return "%s ∈ %s" % (condition["fact"], condition.get("in"))


def _evaluate(control, ctx):
    """Retourne (applicable, raisons, hypothèses)."""
    source = control["_source"]
    app = control["applicability"]
    reasons, assumptions = [], []

    if source.startswith("pack:"):
        pack_id = source[5:]
        if pack_id not in ctx.active_packs:
            return False, ["pack %s non détecté" % pack_id], []
        reasons.append("pack %s actif" % pack_id)
    architectures = app.get("architectures", ["any"])
    if "any" not in architectures:
        if ctx.style is UNKNOWN:
            if source.startswith("profile:"):
                return False, ["style d'architecture non renseigné"], []
            assumptions.append("style d'architecture non renseigné : contrôle retenu par prudence")
        elif ctx.style not in architectures:
            return False, ["style %s hors de %s" % (ctx.style, ", ".join(architectures))], []
        else:
            reasons.append("style d'architecture %s" % ctx.style)

    components = app.get("components", ["any"])
    if "any" not in components:
        if ctx.components is UNKNOWN:
            assumptions.append("composants inconnus : contrôle %s retenu par prudence" % "/".join(components))
        else:
            present = sorted(set(components) & ctx.components)
            if not present:
                return False, ["aucun composant %s" % "/".join(components)], []
            reasons.append("composant %s" % "/".join(present))

    min_tier = app.get("min_risk_tier")
    if min_tier:
        if tier_rank(ctx.risk["tier"]) < tier_rank(min_tier):
            return False, ["niveau de risque %s inférieur à %s" % (ctx.risk["tier"], min_tier)], []
        reasons.append("niveau de risque %s ≥ %s" % (ctx.risk["tier"], min_tier))

    features = app.get("features_any")
    if features:
        if ctx.features is UNKNOWN:
            assumptions.append("fonctionnalités non renseignées : contrôle retenu par prudence (%s)" % ", ".join(features))
        else:
            present = sorted(set(features) & ctx.features)
            if not present:
                return False, ["fonctionnalité absente (%s)" % ", ".join(features)], []
            reasons.append("fonctionnalité %s" % ", ".join(present))

    for condition in app.get("conditions", []):
        value = ctx.fact(condition["fact"])
        if value is UNKNOWN:
            assumptions.append("%s non renseigné : condition supposée vraie" % condition["fact"])
        elif not matches(value, condition):
            return False, ["condition non remplie : %s" % _describe(condition)], []
        else:
            reasons.append("condition remplie : %s" % _describe(condition))

    if not reasons:
        reasons.append("contrôle de base")
    return True, reasons, assumptions


def select_controls(catalog, ctx):
    """Retourne (entrées, avertissements). Une entrée par contrôle `implemented`."""
    warnings = list(ctx.notes)
    forced_na = dict((e["id"], e["justification"]) for e in ctx.profile.forced("not_applicable"))
    forced_in = dict((e["id"], e["justification"]) for e in ctx.profile.forced("include"))
    for control_id in sorted(set(forced_na) | set(forced_in)):
        if control_id not in catalog.controls:
            warnings.append("controls.include / not_applicable : contrôle inconnu %s (ignoré)" % control_id)
    for control_id in sorted(set(forced_na) & set(forced_in)):
        warnings.append("%s est à la fois inclus et déclaré non applicable : inclusion retenue" % control_id)

    entries = []
    for control in sort_controls(catalog.controls.values()):
        if control["status"] != "implemented":
            continue
        applicable, reasons, assumptions = _evaluate(control, ctx)
        forced = None
        if control["id"] in forced_in:
            forced = "include"
            if not applicable:
                reasons = ["inclus par le projet : %s" % forced_in[control["id"]]] + ["(sélection automatique : %s)" % "; ".join(reasons)]
            else:
                reasons.append("inclusion demandée par le projet")
            applicable = True
        elif control["id"] in forced_na:
            forced = "not_applicable"
            if applicable:
                reasons = ["déclaré non applicable par le projet : %s" % forced_na[control["id"]]]
                assumptions = []
            applicable = False
        checks = sorted(set(control["verification"].get("checks", [])) | set(c["id"] for c in catalog.checks_for_control(control["id"])))
        entries.append({
            "id": control["id"],
            "title": control["title"],
            "domain": control["domain"],
            "severity": control["severity"],
            "source": control["_source"],
            "verification_mode": control["verification"]["mode"],
            "checks": checks,
            "applicable": applicable,
            "justification": "; ".join(reasons),
            "assumptions": assumptions,
            "forced": forced,
        })
    return entries, warnings
