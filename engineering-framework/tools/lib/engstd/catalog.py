"""Chargement et validation du catalogue : Core, Technology Packs, Architecture Profiles, checks, politiques.

`load_catalog` ne lève une exception que si le catalogue est inexploitable ; tous les autres problèmes
sont collectés dans `Catalog.issues` pour être rapportés ensemble par `engstd validate`.
"""

import glob
import os
import re
from collections import namedtuple

from . import schema as jsonschema_lite
from . import severity_rank, tier_rank
from .errors import ConfigError
from .facts import FACTS
from .routing import load_routing
from .yamlio import load_yaml

Issue = namedtuple("Issue", "level location message")  # level: error | warning

CORE_SOURCE = "core"


def _rel(path, base):
    try:
        return os.path.relpath(path, base).replace(os.sep, "/")
    except ValueError:  # chemins sur des lecteurs différents (Windows)
        return path


class Catalog(object):
    def __init__(self, framework_root):
        self.framework_root = os.path.abspath(framework_root)
        self.core_dir = os.path.join(self.framework_root, "core")
        self.schemas_dir = os.path.join(self.core_dir, "schemas")
        self.index = {}
        self.controls = {}       # id -> contrôle (+ _source, _file)
        self.checks = {}         # id -> check (+ _source, _file)
        self.packs = {}          # id -> manifeste (+ _dir)
        self.profiles = {}       # id -> manifeste (+ _dir)
        self.policies = {}       # id -> politique
        self.references = {}     # id source -> source (+ _ids ensemble si liste fermée)
        self.features = {}       # id -> description
        self.domains = {}        # id -> entrée de domaine
        self.risk_model = None
        self.maturity_model = None
        self.routing = None      # table de routage du développement (core/development/routing.yml)
        self.issues = []
        self._schemas = {}

    # -- utilitaires -------------------------------------------------------------------------
    def error(self, location, message):
        self.issues.append(Issue("error", location, message))

    def warning(self, location, message):
        self.issues.append(Issue("warning", location, message))

    def rel(self, path):
        return _rel(path, self.framework_root)

    def schema(self, name):
        if name not in self._schemas:
            self._schemas[name] = jsonschema_lite.load_schema(os.path.join(self.schemas_dir, name))
        return self._schemas[name]

    def check_schema(self, data, schema_name, path):
        errors = jsonschema_lite.validate(data, self.schema(schema_name))
        for message in errors:
            self.error(self.rel(path), "schéma %s : %s" % (schema_name, message))
        return not errors

    def load_validated(self, path, schema_name):
        try:
            data = load_yaml(path)
        except ConfigError as exc:
            self.error(self.rel(path), str(exc))
            return None
        if data is None:
            self.error(self.rel(path), "fichier vide")
            return None
        return data if self.check_schema(data, schema_name, path) else None

    @property
    def errors(self):
        return [i for i in self.issues if i.level == "error"]

    @property
    def warnings(self):
        return [i for i in self.issues if i.level == "warning"]

    def controls_from(self, source):
        return [c for c in self.controls.values() if c["_source"] == source]

    def checks_for_control(self, control_id):
        return [c for c in self.checks.values() if control_id in c.get("controls", [])]


def load_catalog(framework_root):
    """Charge l'ensemble du catalogue et collecte les problèmes. Ne lève ConfigError que si l'index manque."""
    cat = Catalog(framework_root)
    index_path = os.path.join(cat.core_dir, "controls", "catalog.yml")
    if not os.path.isfile(index_path):
        raise ConfigError("index du catalogue introuvable : %s" % index_path)
    cat.index = cat.load_validated(index_path, "catalog.schema.json") or {}
    for feature in cat.index.get("features", []):
        if feature["id"] in cat.features:
            cat.error(cat.rel(index_path), "fonctionnalité dupliquée : %s" % feature["id"])
        cat.features[feature["id"]] = feature["description"]

    _load_references(cat)
    prefixes = {}
    for domain in cat.index.get("domains", []):
        if domain["id"] in cat.domains:
            cat.error(cat.rel(index_path), "domaine dupliqué : %s" % domain["id"])
        cat.domains[domain["id"]] = domain
        _register_prefix(cat, prefixes, domain["prefix"], "core:%s" % domain["id"], index_path)
        listed = set()
        for rel_file in domain["files"]:
            listed.add(os.path.normpath(rel_file))
            path = os.path.join(cat.core_dir, "controls", rel_file)
            if not rel_file.startswith(domain["id"] + "/"):
                cat.error(cat.rel(index_path), "le fichier %s n'est pas dans le dossier du domaine %s" % (rel_file, domain["id"]))
            _load_controls_file(cat, path, CORE_SOURCE, [domain["prefix"]], expected_domain=domain["id"])
        domain_dir = os.path.join(cat.core_dir, "controls", domain["id"])
        for orphan in sorted(glob.glob(os.path.join(domain_dir, "*.yml"))):
            relative = os.path.normpath(os.path.relpath(orphan, os.path.join(cat.core_dir, "controls")))
            if relative not in listed:
                cat.error(cat.rel(orphan), "fichier de contrôles non référencé dans catalog.yml (orphelin)")

    _load_checks_file(cat, os.path.join(cat.core_dir, "quality-gates", "checks.yml"), CORE_SOURCE)
    _load_packs(cat, prefixes)
    _load_profiles(cat, prefixes)
    _load_policies(cat)
    _load_models(cat)
    cat.routing = load_routing(cat)
    _cross_validate(cat)
    return cat


def _register_prefix(cat, prefixes, prefix, owner, path):
    if prefix in prefixes and prefixes[prefix] != owner:
        cat.error(cat.rel(path), "préfixe %s déjà attribué à %s" % (prefix, prefixes[prefix]))
    prefixes[prefix] = owner


def _load_references(cat):
    path = os.path.join(cat.core_dir, "standards", "references.yml")
    data = cat.load_validated(path, "references.schema.json")
    if not data:
        return
    for source in data["sources"]:
        entry = dict(source)
        try:
            entry["_regex"] = re.compile(source["id_pattern"])
        except re.error as exc:
            cat.error(cat.rel(path), "motif invalide pour %s : %s" % (source["id"], exc))
            continue
        ids = None
        if "ids" in source:
            ids = set(source["ids"])
        if "id_list" in source:
            list_path = os.path.join(os.path.dirname(path), source["id_list"])
            if not os.path.isfile(list_path):
                cat.error(cat.rel(path), "liste d'identifiants introuvable pour %s : %s" % (source["id"], source["id_list"]))
            else:
                with open(list_path, "r", encoding="utf-8") as handle:
                    ids = set(
                        line.split("\t")[0].strip()
                        for line in handle
                        if line.strip() and not line.startswith("#")
                    )
        entry["_ids"] = ids
        if source["id"] in cat.references:
            cat.error(cat.rel(path), "source dupliquée : %s" % source["id"])
        cat.references[source["id"]] = entry


def _load_controls_file(cat, path, source, allowed_prefixes, expected_domain=None):
    data = cat.load_validated(path, "control.schema.json")
    if not data:
        return
    for control in data["controls"]:
        cid = control["id"]
        location = "%s (%s)" % (cat.rel(path), cid)
        if not any(cid.startswith(prefix + "-") for prefix in allowed_prefixes):
            cat.error(location, "l'identifiant doit commencer par %s" % " ou ".join(p + "-" for p in allowed_prefixes))
        if expected_domain and control["domain"] != expected_domain:
            cat.error(location, "domaine %s différent du dossier %s" % (control["domain"], expected_domain))
        if cid in cat.controls:
            cat.error(location, "identifiant dupliqué (déjà défini dans %s)" % cat.controls[cid]["_file"])
            continue
        entry = dict(control)
        entry["_source"] = source
        entry["_file"] = cat.rel(path)
        cat.controls[cid] = entry


def _load_checks_file(cat, path, source):
    if not os.path.isfile(path):
        cat.error(cat.rel(path), "fichier de checks introuvable")
        return
    data = cat.load_validated(path, "checks.schema.json")
    if not data:
        return
    for check in data["checks"]:
        location = "%s (%s)" % (cat.rel(path), check["id"])
        if check["id"] in cat.checks:
            cat.error(location, "identifiant de check dupliqué (déjà défini dans %s)" % cat.checks[check["id"]]["_file"])
            continue
        is_core_id = check["id"].startswith("core.")
        if source == CORE_SOURCE and not is_core_id:
            cat.error(location, "un check du Core doit commencer par « core. »")
        if source != CORE_SOURCE and is_core_id:
            cat.error(location, "le préfixe « core. » est réservé au Core")
        has_builtin = "builtin" in check
        has_tool = "tool" in check or "run" in check
        if has_builtin == has_tool:
            cat.error(location, "un check déclare soit `builtin`, soit `tool` + `run`")
        if has_tool and not ("tool" in check and "run" in check):
            cat.error(location, "`tool` et `run` vont ensemble")
        entry = dict(check)
        entry["_source"] = source
        entry["_file"] = cat.rel(path)
        cat.checks[check["id"]] = entry


def _load_packs(cat, prefixes):
    pattern = os.path.join(cat.framework_root, "technology-packs", "*", "*", "pack.yml")
    for path in sorted(glob.glob(pattern)):
        data = cat.load_validated(path, "pack.schema.json")
        if not data:
            continue
        pack_dir = os.path.dirname(path)
        expected_id = _rel(pack_dir, os.path.join(cat.framework_root, "technology-packs"))
        location = cat.rel(path)
        if data["id"] != expected_id:
            cat.error(location, "id %s différent du chemin %s" % (data["id"], expected_id))
        if data["id"] in cat.packs:
            cat.error(location, "pack dupliqué : %s" % data["id"])
            continue
        _register_prefix(cat, prefixes, data["control_prefix"], "pack:%s" % data["id"], path)
        entry = dict(data)
        entry["_dir"] = pack_dir
        cat.packs[data["id"]] = entry
        source = "pack:%s" % data["id"]
        if data["status"] == "planned" and (data.get("controls_files") or data.get("checks_files")):
            cat.error(location, "un pack planifié ne doit déclarer ni contrôles ni checks (aucune prise en charge revendiquée)")
        if data["status"] == "implemented" and not data.get("controls_files"):
            cat.error(location, "un pack implémenté doit déclarer au moins un fichier de contrôles")
        for rel_file in data.get("controls_files", []):
            _load_controls_file(cat, os.path.join(pack_dir, rel_file), source, [data["control_prefix"]])
        for rel_file in data.get("checks_files", []):
            _load_checks_file(cat, os.path.join(pack_dir, rel_file), source)
        for document in data.get("documents", []):
            if not os.path.isfile(os.path.join(pack_dir, document)):
                cat.error(location, "document déclaré introuvable : %s" % document)
        for marker in data["detection"]["markers"]:
            if "/" in marker["file"]:
                cat.error(location, "un marqueur de détection désigne un nom de fichier, pas un chemin")
        for probe in data["detection"].get("versions", []):
            try:
                re.compile(probe["regex"])
            except re.error as exc:
                cat.error(location, "regex de version invalide (%s) : %s" % (probe["name"], exc))


def _load_profiles(cat, prefixes):
    pattern = os.path.join(cat.framework_root, "architecture-profiles", "*", "profile.yml")
    for path in sorted(glob.glob(pattern)):
        data = cat.load_validated(path, "architecture-profile.schema.json")
        if not data:
            continue
        profile_dir = os.path.dirname(path)
        location = cat.rel(path)
        if data["id"] != os.path.basename(profile_dir):
            cat.error(location, "id %s différent du dossier %s" % (data["id"], os.path.basename(profile_dir)))
        _register_prefix(cat, prefixes, data["control_prefix"], "profile:%s" % data["id"], path)
        entry = dict(data)
        entry["_dir"] = profile_dir
        cat.profiles[data["id"]] = entry
        for rel_file in data.get("controls_files", []):
            _load_controls_file(cat, os.path.join(profile_dir, rel_file), "profile:%s" % data["id"], [data["control_prefix"]])


def _load_policies(cat):
    for path in sorted(glob.glob(os.path.join(cat.core_dir, "quality-gates", "policies", "*.yml"))):
        data = cat.load_validated(path, "gate-policy.schema.json")
        if not data:
            continue
        if data["id"] != os.path.splitext(os.path.basename(path))[0]:
            cat.error(cat.rel(path), "id %s différent du nom de fichier" % data["id"])
        cat.policies[data["id"]] = data


def _load_models(cat):
    cat.risk_model = cat.load_validated(os.path.join(cat.core_dir, "risk", "risk-model.yml"), "risk-model.schema.json")
    cat.maturity_model = cat.load_validated(os.path.join(cat.core_dir, "maturity", "maturity-model.yml"), "maturity-model.schema.json")


# -- validation croisée -----------------------------------------------------------------------

def _cross_validate(cat):
    core_ids = set(c["id"] for c in cat.controls.values() if c["_source"] == CORE_SOURCE)
    referenced_by_checks = set()
    for check in cat.checks.values():
        location = "%s (%s)" % (check["_file"], check["id"])
        for cid in check.get("controls", []):
            referenced_by_checks.add(cid)
            if cid not in cat.controls:
                cat.error(location, "contrôle inconnu : %s" % cid)
            elif check["_source"] == CORE_SOURCE and cid not in core_ids:
                cat.error(location, "un check du Core ne peut viser que des contrôles du Core (%s)" % cid)
        if check["_source"].startswith("pack:"):
            pack = cat.packs.get(check["_source"][5:])
            if pack and check["scope"] != "component":
                cat.warning(location, "un check de pack s'exécute normalement par composant (scope: component)")

    for control in cat.controls.values():
        cid = control["id"]
        location = "%s (%s)" % (control["_file"], cid)
        _validate_applicability(cat, control, location)
        _validate_references(cat, control, location)
        verification = control["verification"]
        for check_id in verification.get("checks", []):
            check = cat.checks.get(check_id)
            if check is None:
                cat.error(location, "check inconnu : %s" % check_id)
            elif cid not in check.get("controls", []):
                cat.error(location, "le check %s ne déclare pas ce contrôle dans `controls` (lien non réciproque)" % check_id)
            elif control["_source"] == CORE_SOURCE and check["_source"] != CORE_SOURCE:
                cat.error(location, "un contrôle du Core ne peut lister que des checks du Core (%s)" % check_id)
        if verification["mode"] in ("automated", "automated_and_manual") and control["status"] == "implemented":
            if cid not in referenced_by_checks:
                cat.warning(location, "mode %s mais aucun check ne vérifie ce contrôle" % verification["mode"])
        refines = control.get("refines", [])
        if control["_source"] == CORE_SOURCE and refines:
            cat.error(location, "un contrôle du Core ne raffine aucun autre contrôle (le Core ne dépend de rien)")
        for target in refines:
            if target not in core_ids:
                cat.error(location, "`refines` vise un contrôle inexistant ou hors Core : %s" % target)
        if control["_source"] != CORE_SOURCE and not refines:
            cat.warning(location, "contrôle de pack/profil sans `refines` : vérifier qu'il ne duplique pas une exigence du Core")
        if control["status"] == "deprecated":
            if not control.get("replaced_by"):
                cat.error(location, "un contrôle déprécié doit indiquer `replaced_by`")
        elif control.get("replaced_by"):
            cat.error(location, "`replaced_by` réservé aux contrôles dépréciés")
        for target in control.get("replaced_by", []):
            if target not in cat.controls:
                cat.error(location, "`replaced_by` vise un contrôle inexistant : %s" % target)
        if control["_source"].startswith("pack:"):
            pack = cat.packs.get(control["_source"][5:])
            if pack and pack["status"] != "implemented" and control["status"] == "implemented":
                cat.error(location, "contrôle `implemented` dans un pack non implémenté")
        if control["_source"].startswith("profile:"):
            profile_id = control["_source"][8:]
            architectures = control["applicability"].get("architectures", [])
            if profile_id not in architectures or "any" in architectures:
                cat.error(location, "un contrôle de profil doit lister son style (%s) dans `applicability.architectures`, sans « any »" % profile_id)
            profile = cat.profiles.get(profile_id)
            if profile and profile["status"] != "implemented" and control["status"] == "implemented":
                cat.error(location, "contrôle `implemented` dans un profil non implémenté")

    for profile in cat.profiles.values():
        location = cat.rel(os.path.join(profile["_dir"], "profile.yml"))
        for function in profile["fitness_functions"]:
            for cid in function["controls"]:
                if cid not in cat.controls:
                    cat.error(location, "fitness function %s : contrôle inconnu %s" % (function["id"], cid))

    if cat.risk_model:
        for factor in cat.risk_model["factors"]:
            if factor["fact"] not in FACTS:
                cat.error("core/risk/risk-model.yml", "fait inconnu : %s" % factor["fact"])
        for escalation in cat.risk_model["escalations"]:
            for condition in escalation["when"]:
                if condition["fact"] not in FACTS:
                    cat.error("core/risk/risk-model.yml", "fait inconnu : %s" % condition["fact"])
        for tier, policy in cat.risk_model["default_policy_by_tier"].items():
            if policy not in cat.policies:
                cat.error("core/risk/risk-model.yml", "politique inconnue pour %s : %s" % (tier, policy))
    for required in ("default", "strict", "internal"):
        if required not in cat.policies:
            cat.error("core/quality-gates/policies", "politique obligatoire absente : %s" % required)
    if cat.maturity_model:
        maturity_ids = set(d["id"] for d in cat.maturity_model["domains"])
        for domain in cat.domains.values():
            if domain["maturity_domain"] not in maturity_ids:
                cat.error("core/controls/catalog.yml", "domaine de maturité inconnu : %s" % domain["maturity_domain"])


def _validate_applicability(cat, control, location):
    app = control["applicability"]
    level = app["level"]
    has_conditions = bool(app.get("features_any") or app.get("conditions"))
    min_tier = app.get("min_risk_tier", "low")
    if level == "baseline" and (has_conditions or tier_rank(min_tier) > 0):
        cat.error(location, "niveau `baseline` incompatible avec des conditions ou un niveau de risque minimal")
    if level == "conditional" and not has_conditions:
        cat.error(location, "niveau `conditional` sans `features_any` ni `conditions`")
    if level == "risk-based" and tier_rank(min_tier) == 0:
        cat.error(location, "niveau `risk-based` sans `min_risk_tier` supérieur à low")
    for key in ("components", "architectures"):
        values = app.get(key, [])
        if "any" in values and len(values) > 1:
            cat.error(location, "`%s` : « any » ne se combine pas avec d'autres valeurs" % key)
    for feature in app.get("features_any", []):
        if feature not in cat.features:
            cat.error(location, "fonctionnalité inconnue : %s (voir catalog.yml)" % feature)
    for condition in app.get("conditions", []):
        fact = condition["fact"]
        if fact not in FACTS:
            cat.error(location, "fait inconnu : %s" % fact)
            continue
        if ("equals" in condition) == ("in" in condition):
            cat.error(location, "une condition utilise soit `equals`, soit `in`")
        kind, allowed = FACTS[fact]
        values = [condition["equals"]] if "equals" in condition else condition.get("in", [])
        for value in values:
            if kind == "bool" and not isinstance(value, bool):
                cat.error(location, "le fait %s est booléen" % fact)
            if allowed and kind in ("enum", "list") and value not in allowed:
                cat.error(location, "valeur %r non admise pour %s" % (value, fact))


def _validate_references(cat, control, location):
    for ref in control["references"]:
        source = cat.references.get(ref["source"])
        if source is None:
            cat.error(location, "source de référence inconnue : %s" % ref["source"])
            continue
        if not source["_regex"].search(ref["id"]):
            cat.error(location, "référence %s:%s ne respecte pas le format de la source" % (ref["source"], ref["id"]))
        elif source["_ids"] is not None and ref["id"] not in source["_ids"]:
            cat.error(location, "référence %s:%s absente de la liste officielle épinglée" % (ref["source"], ref["id"]))


def summarize(cat):
    """Compte les contrôles par source et par statut (pour l'affichage)."""
    summary = {}
    for control in cat.controls.values():
        key = control["_source"]
        summary.setdefault(key, {"total": 0})
        summary[key]["total"] += 1
        summary[key][control["status"]] = summary[key].get(control["status"], 0) + 1
    return summary


def sort_controls(controls):
    return sorted(controls, key=lambda c: (-severity_rank(c["severity"]), c["id"]))
