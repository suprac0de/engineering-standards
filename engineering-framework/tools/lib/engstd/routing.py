"""Routage du développement : table core/development/routing.yml, validation croisée et sélection (`engstd route`).

La classification (type de tâche, taille, signaux) est fournie par l'appelant ; ce module en déduit de façon
déterministe le workflow, les skills, les angles de challenge, les agents proposés, les audits recommandés, les
contrôles à garder en vue et les points de décision humaine, avec la raison de chaque élément.
"""

import os

from .errors import ConfigError

SIZES = ("trivial", "small", "standard", "complex")
COMPONENTS = ("backend", "frontend", "mobile", "infrastructure")
ROUTING_FILE = os.path.join("core", "development", "routing.yml")
CHALLENGES_DIR = "core/development/challenges"


def load_routing(cat):
    """Charge et valide la table de routage ; enregistre les problèmes dans le catalogue.

    La table retournée ne garde que les contrôles et les skills technologiques des packs installés.
    """
    path = os.path.join(cat.framework_root, ROUTING_FILE)
    if not os.path.isfile(path):
        cat.error(cat.rel(path), "table de routage du développement absente")
        return None
    data = cat.load_validated(path, "routing.schema.json")
    if not data:
        return None
    location = cat.rel(path)

    sizes = [size["id"] for size in data["sizes"]]
    if tuple(sizes) != SIZES:
        cat.error(location, "tailles attendues, dans cet ordre : %s (trouvées : %s)" % (", ".join(SIZES), ", ".join(sizes)))

    for key in ("task_types", "signals", "agents"):
        seen = set()
        for entry in data[key]:
            if entry["id"] in seen:
                cat.error(location, "%s : identifiant dupliqué %s" % (key, entry["id"]))
            seen.add(entry["id"])

    skills, audits = set(data["skills"]), set(data["audits"])
    angles = set(data["challenges"]["angles"])
    tech_skills = set(tech["skill"] for tech in data["technologies"])

    challenge_dir = os.path.join(cat.framework_root, *CHALLENGES_DIR.split("/"))
    for angle in data["challenges"]["angles"]:
        if not os.path.isfile(os.path.join(challenge_dir, angle + ".md")):
            cat.error(location, "angle de challenge %s : fichier introuvable %s/%s.md" % (angle, CHALLENGES_DIR, angle))
    if os.path.isdir(challenge_dir):
        for name in sorted(os.listdir(challenge_dir)):
            if name.endswith(".md") and name != "README.md" and name[:-3] not in angles:
                cat.error(location, "angle de challenge absent de la table : %s/%s" % (CHALLENGES_DIR, name))

    for agent in data["agents"]:
        if agent["min_size"] == "trivial":
            cat.error(location, "agent %s : jamais proposé pour une tâche triviale (min_size)" % agent["id"])

    def check_names(names, known, kind, owner):
        for name in names:
            if name not in known:
                cat.error(location, "%s : %s %s absente de la liste `%s` de la table" % (owner, kind, name, kind))

    for size, entries in (data.get("optional_skills") or {}).items():
        names = [entry["skill"] for entry in entries]
        check_names(names, skills, "skills", "optional_skills (%s)" % size)
        for name in sorted(set(n for n in names if names.count(n) > 1)):
            cat.error(location, "optional_skills (%s) : skill %s déclarée plusieurs fois" % (size, name))

    for task in data["task_types"]:
        for size, names in task["skills"].items():
            check_names(names, skills, "skills", "type %s (%s)" % (task["id"], size))
        for size, names in (task.get("audits") or {}).items():
            check_names(names, audits, "audits", "type %s (%s)" % (task["id"], size))
        for size, names in (task.get("challenges") or {}).items():
            check_names(names, angles, "angles", "type %s (%s)" % (task["id"], size))
            if size == "trivial":
                cat.error(location, "type %s : angles de challenge déclarés pour une tâche triviale" % task["id"])
        if not os.path.isfile(os.path.join(cat.framework_root, task["workflow"])):
            cat.error(location, "type %s : workflow introuvable %s" % (task["id"], task["workflow"]))
        minimum = task.get("min_size")
        if minimum:
            for key in ("skills", "challenges"):
                below = [size for size in (task.get(key) or {}) if SIZES.index(size) < SIZES.index(minimum)]
                if below:
                    cat.error(location, "type %s : %s déclarés sous la taille minimale %s (%s)"
                              % (task["id"], key, minimum, ", ".join(below)))

    # Un projet peut n'installer qu'une partie des packs (`--packs`) : une référence à un pack absent n'y est pas une
    # erreur. Un identifiant inconnu d'un préfixe connu (Core, pack ou profil présent) en reste une ; un préfixe ou un
    # pack absent donne un avertissement (`validate --strict` l'interdit dans le dépôt source, où tout est présent).
    prefixes = set(d["prefix"] for d in cat.domains.values())
    prefixes |= set(p["control_prefix"] for p in list(cat.packs.values()) + list(cat.profiles.values()))
    absent = []
    for signal in data["signals"]:
        check_names(signal.get("skills", []), skills, "skills", "signal %s" % signal["id"])
        check_names(signal["audits"], audits, "audits", "signal %s" % signal["id"])
        check_names(signal.get("challenges", []), angles, "angles", "signal %s" % signal["id"])
        for control_id in signal["controls"]:
            if control_id in cat.controls:
                continue
            if control_id.split("-")[0] in prefixes:
                cat.error(location, "signal %s : contrôle inconnu %s" % (signal["id"], control_id))
            else:
                absent.append(control_id)
        signal["controls"] = [c for c in signal["controls"] if c in cat.controls]
    if absent:
        cat.warning(location, "contrôles d'un pack ou d'un profil non installé, ignorés : %s"
                    % ", ".join(sorted(set(absent))))

    for name in sorted(tech_skills & skills):
        cat.error(location, "technologies : %s est déjà une skill de développement" % name)

    components = set()
    installed = []
    for tech in data["technologies"]:
        if tech["component"] in components:
            cat.error(location, "technologies : plusieurs skills pour le composant %s" % tech["component"])
        components.add(tech["component"])
        pack = cat.packs.get(tech["pack"])
        if pack is None:
            cat.warning(location, "technologies : pack %s non installé, skill %s jamais proposée" % (tech["pack"], tech["skill"]))
            continue
        installed.append(tech)
        if pack.get("status") != "implemented":
            cat.error(location, "technologies : le pack %s n'est pas implémenté (%s)" % (tech["pack"], pack.get("status")))
        elif pack.get("component") != tech["component"]:
            cat.error(location, "technologies : le pack %s est de type %s, pas %s" % (tech["pack"], pack.get("component"), tech["component"]))
    data["technologies"] = installed
    return data


def _by_id(entries):
    return dict((entry["id"], entry) for entry in entries)


def _bigger(a, b):
    return a if SIZES.index(a) >= SIZES.index(b) else b


class _Collector(object):
    """Liste ordonnée sans doublon, chaque élément avec ses raisons."""

    def __init__(self):
        self.items = []
        self._index = {}

    def add(self, name, reason):
        if name not in self._index:
            self._index[name] = {"id": name, "reasons": []}
            self.items.append(self._index[name])
        if reason not in self._index[name]["reasons"]:
            self._index[name]["reasons"].append(reason)


def route(routing, task_type, size, signals=(), components=None, detection=None, selection=None):
    """Sélection pour une tâche classée. `components` : composants touchés (backend, frontend…) ou None si inconnus.

    `detection` (résultat de detect) et `selection` (contrôles du projet) sont facultatifs : sans eux, les skills
    technologiques restent conditionnelles et l'applicabilité des contrôles n'est pas résolue.
    """
    types = _by_id(routing["task_types"])
    known_signals = _by_id(routing["signals"])
    sizes = _by_id(routing["sizes"])
    if task_type not in types:
        raise ConfigError("type de tâche inconnu : %s (types : %s)" % (task_type, ", ".join(sorted(types))))
    if size not in SIZES:
        raise ConfigError("taille inconnue : %s (tailles : %s)" % (size, ", ".join(SIZES)))
    unknown = [s for s in signals if s not in known_signals]
    if unknown:
        raise ConfigError("signal inconnu : %s (signaux : %s)" % (", ".join(unknown), ", ".join(sorted(known_signals))))
    wrong = [c for c in (components or []) if c not in COMPONENTS]
    if wrong:
        raise ConfigError("composant inconnu : %s (composants : %s)" % (", ".join(wrong), ", ".join(COMPONENTS)))
    task = types[task_type]
    signals = list(dict.fromkeys(signals))

    effective, size_reasons = size, []
    if task.get("min_size") and _bigger(task["min_size"], effective) != effective:
        effective = task["min_size"]
        size_reasons.append("taille minimale du type %s : %s" % (task_type, effective))
    for signal_id in signals:
        minimum = known_signals[signal_id].get("min_size")
        if minimum and _bigger(minimum, effective) != effective:
            effective = minimum
            size_reasons.append("taille minimale du signal %s : %s" % (signal_id, effective))

    skills = _Collector()
    for name in task["skills"].get(effective, []):
        skills.add(name, "type %s, taille %s" % (task_type, effective))
    for signal_id in signals:
        for name in known_signals[signal_id].get("skills", []):
            skills.add(name, "signal %s" % signal_id)
    order = routing["skills"]
    skills.items.sort(key=lambda item: order.index(item["id"]))
    optional = dict((entry["skill"], entry["rule"])
                    for entry in (routing.get("optional_skills") or {}).get(effective, []))
    for item in skills.items:
        item["invocation"] = "optional" if item["id"] in optional else "required"
        if item["id"] in optional:
            item["rule"] = optional[item["id"]]

    technology, warnings = _technology_skills(routing, task, components, detection)

    challenges = _Collector()
    if effective != "trivial":
        for name in (task.get("challenges") or {}).get(effective, []):
            challenges.add(name, "type %s, taille %s" % (task_type, effective))
        for signal_id in signals:
            for name in known_signals[signal_id].get("challenges", []):
                challenges.add(name, "signal %s" % signal_id)
    angles = routing["challenges"]["angles"]
    challenges.items.sort(key=lambda item: angles.index(item["id"]))
    for item in challenges.items:
        item["file"] = "%s/%s.md" % (CHALLENGES_DIR, item["id"])

    agents = []
    for agent in routing["agents"]:
        if SIZES.index(effective) < SIZES.index(agent["min_size"]):
            continue
        if agent.get("with_challenges") and not challenges.items:
            continue
        reason = "taille %s (proposé à partir de %s)" % (effective, agent["min_size"])
        if agent.get("with_challenges"):
            reason += ", angles de challenge retenus"
        agents.append({"id": agent["id"], "usage": agent["usage"], "reasons": [reason]})

    audits = _Collector()
    for name in (task.get("audits") or {}).get(effective, []):
        audits.add(name, "type %s, taille %s" % (task_type, effective))
    for signal_id in signals:
        for name in known_signals[signal_id]["audits"]:
            audits.add(name, "signal %s" % signal_id)

    applicable = dict((entry["id"], entry) for entry in (selection or []))
    controls = []
    for signal_id in signals:
        for control_id in known_signals[signal_id]["controls"]:
            if any(c["id"] == control_id for c in controls):
                continue
            entry = applicable.get(control_id)
            controls.append({
                "id": control_id,
                "title": entry["title"] if entry else None,
                "applicable": entry["applicable"] if entry else None,
                "reason": "signal %s" % signal_id,
            })

    checkpoints = list((routing.get("human_checkpoints") or {}).get(effective, []))
    for signal_id in signals:
        for text in known_signals[signal_id].get("human_checkpoints", []):
            if text not in checkpoints:
                checkpoints.append(text)

    return {
        "classification": {"type": task_type, "type_title": task["title"], "size_requested": size, "size": effective,
                           "size_reasons": size_reasons, "signals": signals},
        "workflow": {"file": task["workflow"], "follow": bool(sizes[effective]["follow_workflow"])},
        "skills": skills.items,
        "technology_skills": technology,
        "challenge_skill": routing["challenges"]["skill"],
        "challenges": challenges.items,
        "agents": agents,
        "audits": audits.items,
        "controls": controls,
        "human_checkpoints": checkpoints,
        "warnings": warnings,
    }


def _technology_skills(routing, task, components, detection):
    """Skills technologiques : résolues par composant touché, ou conditionnelles quand les composants sont inconnus."""
    if task.get("code_change") is False:
        return [], []
    mapping = dict((tech["component"], tech) for tech in routing["technologies"])
    detected = (detection or {}).get("components", [])
    results, warnings = [], []

    if components:
        for component in dict.fromkeys(components):
            tech = mapping.get(component)
            found = [c for c in detected if c["component"] == component]
            if tech is None:
                warnings.append("composant %s : aucune skill technologique prévue ; appliquer les guides du Core" % component)
                continue
            if detection is not None and not any(c.get("pack") == tech["pack"] for c in found):
                packs_found = ", ".join(sorted(set("%s (%s)" % (c.get("pack") or "inconnu", c.get("pack_status") or "?") for c in found))) or "aucun"
                warnings.append("composant %s : pack %s non détecté (détecté : %s) ; skill %s à utiliser seulement si le "
                                "code touché relève de ce pack" % (component, tech["pack"], packs_found, tech["skill"]))
            results.append({"id": tech["skill"], "component": component, "pack": tech["pack"],
                            "paths": [c["path"] for c in found if c.get("pack") == tech["pack"]],
                            "applies": "yes", "reason": "composant %s touché" % component})
        return results, warnings

    if detection is None:
        for tech in routing["technologies"]:
            results.append({"id": tech["skill"], "component": tech["component"], "pack": tech["pack"], "paths": [],
                            "applies": "if-touched", "reason": "si le changement touche un composant %s (%s)" % (tech["component"], tech["pack"])})
        return results, warnings

    for component in detected:
        tech = mapping.get(component["component"])
        if tech is None or component.get("pack") != tech["pack"]:
            if component.get("pack_status") == "planned":
                warnings.append("composant %s : pack %s planifié, aucune skill technologique ; appliquer les guides du Core"
                                % (component["path"], component.get("pack")))
            continue
        existing = [r for r in results if r["id"] == tech["skill"]]
        if existing:
            existing[0]["paths"].append(component["path"])
            continue
        results.append({"id": tech["skill"], "component": tech["component"], "pack": tech["pack"],
                        "paths": [component["path"]], "applies": "if-touched",
                        "reason": "si le changement touche ce composant %s" % tech["component"]})
    if not detected:
        warnings.append("aucune technologie détectée : pas de skill technologique ; appliquer les guides du Core")
    return results, warnings
