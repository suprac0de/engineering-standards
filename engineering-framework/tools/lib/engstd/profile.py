"""Lecture du profil projet (formats 1.x et 2) et extraction des faits.

Principes :
- `REPLACE_ME`, une valeur absente ou vide signifie « non renseigné » (UNKNOWN), jamais une valeur réelle ;
- un profil 1.x est lu sans être modifié : il est converti en mémoire vers le format 2, et les valeurs
  identiques au modèle 1.x par défaut sont signalées comme hypothèses à confirmer ;
- le moteur n'écrit jamais le profil ; `engstd profile migrate` produit un nouveau fichier séparé.
"""

import copy
import os

from .errors import ConfigError
from .facts import FACTS, PLACEHOLDER, UNKNOWN
from .yamlio import load_yaml, yaml, require_yaml

LANGUAGES = ("fr", "en")

# Champs exigés pour qu'un profil soit considéré comme complet (check core.profile.complete).
REQUIRED_FIELDS = [
    ("project.name", "nom du projet"),
    ("project.application_type", "type d'application"),
    ("project.business_criticality", "criticité métier"),
    ("project.data_classification", "classification des données"),
    ("project.network_exposure", "exposition réseau"),
    ("project.availability_target", "disponibilité attendue"),
    ("project.multi_tenant", "multi-tenant"),
    ("project.regulated_or_contractual_requirements", "exigences réglementaires ou contractuelles"),
    ("project.features", "fonctionnalités"),
    ("architecture.style", "style d'architecture"),
    ("ownership.technical_owner", "responsable technique"),
    ("ownership.security_approver", "approbateur sécurité"),
    ("ownership.release_approver", "approbateur de mise en production"),
]

# Valeurs pré-remplies par le modèle 1.x : impossibles à distinguer d'une décision humaine.
_V1_TEMPLATE_DEFAULTS = [
    ("project.business_criticality", "medium"),
    ("project.data_classification", "internal"),
    ("project.multi_tenant", False),
    ("architecture.style", "modular-monolith"),
]


def get_path(data, dotted):
    node = data
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def _set_path(data, dotted, value):
    node = data
    parts = dotted.split(".")
    for part in parts[:-1]:
        node = node.setdefault(part, {})
    node[parts[-1]] = value


def is_placeholder(value):
    if value is None:
        return True
    if isinstance(value, str) and value.strip() in ("", PLACEHOLDER):
        return True
    if isinstance(value, list) and any(item == PLACEHOLDER for item in value):
        return True
    return False


def normalize_fact(name, value):
    """Valeur exploitable d'un fait, ou UNKNOWN (non renseigné ou invalide)."""
    kind, allowed = FACTS[name]
    if is_placeholder(value) or value == "auto":
        return UNKNOWN
    if kind == "list":
        if not isinstance(value, list):
            return UNKNOWN
        items = [str(item) for item in value]
        if allowed and any(item not in allowed for item in items):
            return UNKNOWN
        return items
    if kind == "bool":
        return value if isinstance(value, bool) else UNKNOWN
    if kind == "enum":
        text = str(value).strip()
        if allowed and text not in allowed:
            return UNKNOWN
        return text
    return value


def empty_v2():
    return {
        "profile_version": 2,
        "project": {}, "stack": {}, "deployment": {}, "architecture": {}, "security": {},
        "controls": {"include": [], "not_applicable": []}, "quality": {}, "ownership": {},
    }


def v1_to_v2(raw):
    """Convertit un profil 1.x en structure 2 (en mémoire). Retourne (données, notes)."""
    notes = []
    project = raw.get("project") or {}
    stack = raw.get("stack") or {}
    architecture = raw.get("architecture") or {}
    quality = dict(raw.get("quality") or {})
    ownership = dict(raw.get("ownership") or {})

    exposure = project.get("internet_exposed", PLACEHOLDER)
    if exposure is True:
        network = "internet"
    elif exposure is False:
        network = "internal"
        notes.append("internet_exposed=false (format 1.x) interprété comme network_exposure=internal : préciser isolated, internal ou partner.")
    else:
        network = PLACEHOLDER

    style = architecture.get("style", PLACEHOLDER)
    internal = PLACEHOLDER
    if style in ("layered", "hexagonal"):
        internal = style
        style = PLACEHOLDER
        notes.append("style « %s » (format 1.x) est une structure interne : architecture.internal_structure=%s, "
                     "architecture.style reste à renseigner." % (internal, internal))

    quality.setdefault("gate_policy", "auto")
    ownership.setdefault("risk_owner", PLACEHOLDER)
    data = {
        "profile_version": 2,
        "project": {
            "name": project.get("name", PLACEHOLDER),
            "description": PLACEHOLDER,
            "application_type": PLACEHOLDER,
            "business_criticality": project.get("business_criticality", PLACEHOLDER),
            "data_classification": project.get("data_classification", PLACEHOLDER),
            "network_exposure": network,
            "users": PLACEHOLDER,
            "availability_target": PLACEHOLDER,
            "multi_tenant": project.get("multi_tenant", PLACEHOLDER),
            "regulated_or_contractual_requirements": project.get("regulated_or_contractual_requirements", PLACEHOLDER),
            "environments": PLACEHOLDER,
            "features": PLACEHOLDER,
            "components": "auto",
            "reporting_language": project.get("reporting_language", PLACEHOLDER),
        },
        "stack": {
            "technology_packs": "auto",
            "backend": stack.get("backend") or {},
            "frontend": stack.get("frontend") or {},
        },
        "deployment": stack.get("deployment") or {},
        "architecture": {
            "style": style,
            "internal_structure": internal,
            "services": architecture.get("services") or [],
            "modules": architecture.get("modules") or [],
        },
        "security": raw.get("security") or {},
        "controls": {"include": [], "not_applicable": []},
        "quality": quality,
        "ownership": ownership,
    }
    for dotted, default in _V1_TEMPLATE_DEFAULTS:
        if get_path(data, dotted) == default:
            notes.append("%s = %r : valeur identique au modèle 1.x par défaut, à confirmer par une décision explicite." % (dotted, default))
    if exposure is True:
        notes.append("project.internet_exposed = true : valeur identique au modèle 1.x par défaut, à confirmer.")
    return data, notes


class Profile(object):
    def __init__(self, path, known_features=None):
        self.path = path
        self.exists = os.path.isfile(path)
        self.version = None
        self.data = empty_v2()
        self.issues = []   # (niveau, message) ; niveau : error | warning
        self.notes = []    # hypothèses et points à confirmer
        if not self.exists:
            self.issues.append(("warning", "profil projet absent (%s) : toutes les informations de risque sont inconnues" % path))
            return
        raw = load_yaml(path)
        if raw is None:
            raw = {}
        if not isinstance(raw, dict):
            raise ConfigError("profil projet invalide (objet YAML attendu) : %s" % path)
        version = raw.get("profile_version")
        if version is None:
            self.version = 1
            self.data, notes = v1_to_v2(raw)
            self.notes.extend(notes)
            self.issues.append(("warning", "profil au format 1.x : lu en compatibilité ; `engstd profile migrate` propose la version 2"))
        elif version == 2:
            self.version = 2
            self.data = raw
        else:
            raise ConfigError("profile_version %r non supportée (attendu : 2, ou absente pour le format 1.x)" % (version,))
        self._validate(known_features)

    # -- accès ------------------------------------------------------------------------------
    def get(self, dotted):
        return get_path(self.data, dotted)

    def fact(self, name):
        return normalize_fact(name, self.get(name))

    @property
    def name(self):
        value = self.get("project.name")
        return None if is_placeholder(value) else str(value)

    @property
    def reporting_language(self):
        value = self.get("project.reporting_language")
        return value if value in LANGUAGES else "fr"

    @property
    def gate_policy(self):
        value = self.get("quality.gate_policy")
        if is_placeholder(value) or value == "auto":
            return None
        return str(value)

    @property
    def technology_packs(self):
        value = self.get("stack.technology_packs")
        if isinstance(value, list) and not is_placeholder(value):
            return [str(item) for item in value]
        return None

    def forced(self, key):
        """Entrées `controls.include` ou `controls.not_applicable` valides : [{id, justification}]."""
        entries = (self.data.get("controls") or {}).get(key) or []
        return [e for e in entries if isinstance(e, dict) and e.get("id") and e.get("justification")]

    def missing_required(self):
        missing = []
        for dotted, label in REQUIRED_FIELDS:
            value = self.get(dotted)
            if dotted in FACTS:
                if self.fact(dotted) is UNKNOWN:
                    missing.append("%s (%s)" % (label, dotted))
            elif is_placeholder(value):
                missing.append("%s (%s)" % (label, dotted))
        return missing

    # -- validation -------------------------------------------------------------------------
    def _validate(self, known_features):
        for name, (kind, allowed) in FACTS.items():
            value = self.get(name)
            if is_placeholder(value) or value == "auto":
                continue
            if normalize_fact(name, value) is UNKNOWN:
                detail = (" ; valeurs admises : %s" % ", ".join(str(a) for a in allowed)) if allowed else ""
                self.issues.append(("error", "%s : valeur %r invalide (type %s)%s" % (name, value, kind, detail)))
        features = self.fact("project.features")
        if known_features is not None and features is not UNKNOWN:
            for feature in features:
                if feature not in known_features:
                    self.issues.append(("error", "project.features : fonctionnalité inconnue %r (voir core/controls/catalog.yml)" % feature))
        language = self.get("project.reporting_language")
        if not is_placeholder(language) and language not in LANGUAGES:
            self.issues.append(("warning", "project.reporting_language %r non pris en charge : rapports en français" % language))
        for key in ("include", "not_applicable"):
            entries = (self.data.get("controls") or {}).get(key) or []
            if not isinstance(entries, list):
                self.issues.append(("error", "controls.%s doit être une liste" % key))
                continue
            for entry in entries:
                if not isinstance(entry, dict) or not entry.get("id"):
                    self.issues.append(("error", "controls.%s : chaque entrée exige `id`" % key))
                elif len(str(entry.get("justification") or "").strip()) < 10:
                    self.issues.append(("error", "controls.%s : %s sans justification (10 caractères minimum) — entrée ignorée" % (key, entry.get("id"))))

    # -- migration --------------------------------------------------------------------------
    def to_v2_yaml(self):
        require_yaml()
        data = copy.deepcopy(self.data)
        _set_path(data, "profile_version", 2)
        header = (
            "# Profil projet au format 2, généré par `engstd profile migrate` à partir du profil existant.\n"
            "# Relire chaque valeur : REPLACE_ME signifie « non renseigné ». Les commentaires d'aide se trouvent\n"
            "# dans le modèle engineering-framework/core/templates/project-profile.yml.\n"
        )
        if self.notes:
            header += "#\n# Points à confirmer :\n" + "".join("#  - %s\n" % note for note in self.notes)
        body = yaml.safe_dump(data, sort_keys=False, allow_unicode=True, default_flow_style=False, width=120)
        return header + "\n" + body
