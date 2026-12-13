"""Réglages Claude Code proposés par le framework : hooks et permissions `ask` (`engstd claude-settings`).

Les installateurs ne modifient jamais un fichier de réglages de Claude Code. Cette commande affiche la fusion
proposée et ne l'écrit qu'avec --write, après sauvegarde ; --remove retire les entrées identiques à celles du
fragment. Fusion : les règles `permissions.ask` manquantes sont ajoutées ; un groupe de hooks est ajouté, ou complété
s'il existe déjà un groupe de même `matcher` ; aucune autre clé n'est touchée. Architecture :
docs/architecture/development-framework.md (DF3, §12, §13).
"""

import copy
import json
import os

from .errors import ConfigError

FRAGMENT = os.path.join("integrations", "claude-code", "settings.fragment.json")
LOCAL_FILE = os.path.join(".claude", "settings.local.json")
SHARED_FILE = os.path.join(".claude", "settings.json")


def load_fragment(framework_root):
    path = os.path.join(framework_root, FRAGMENT)
    try:
        with open(path, encoding="utf-8") as handle:
            fragment = json.load(handle)
    except OSError:
        raise ConfigError("fragment de réglages introuvable : %s" % path)
    except ValueError as exc:
        raise ConfigError("fragment de réglages illisible (%s) : %s" % (exc, path))
    problems = fragment_problems(fragment)
    if problems:
        raise ConfigError("fragment de réglages invalide (%s) : %s" % (path, "; ".join(problems)))
    return fragment


def fragment_problems(fragment):
    """Le fragment ne propose que des règles `ask` et des hooks de type `command` avec délai."""
    problems = []
    if not isinstance(fragment, dict) or set(fragment) - {"permissions", "hooks"}:
        return ["seules les clés permissions et hooks sont admises"]
    permissions = fragment.get("permissions", {})
    if not isinstance(permissions, dict) or set(permissions) - {"ask"}:
        problems.append("permissions : seule la liste ask est admise")
    elif not all(isinstance(rule, str) and rule for rule in permissions.get("ask", [])):
        problems.append("permissions.ask : règles textuelles attendues")
    hooks = fragment.get("hooks", {})
    if not isinstance(hooks, dict):
        return problems + ["hooks : objet attendu"]
    for event, groups in hooks.items():
        if not isinstance(groups, list):
            problems.append("hooks.%s : liste attendue" % event)
            continue
        for group in groups:
            if not isinstance(group, dict) or set(group) != {"matcher", "hooks"} or not isinstance(group["hooks"], list):
                problems.append("hooks.%s : groupe {matcher, hooks} attendu" % event)
                continue
            for handler in group["hooks"]:
                if not isinstance(handler, dict) or handler.get("type") != "command" or \
                        not isinstance(handler.get("command"), str) or not isinstance(handler.get("timeout"), int):
                    problems.append("hooks.%s : hook de type command avec command et timeout attendu" % event)
    return problems


def read_settings(path):
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except ValueError as exc:
        raise ConfigError("%s : JSON invalide (%s) ; aucune modification" % (path, exc))
    except OSError as exc:
        raise ConfigError("%s : lecture impossible (%s)" % (path, exc))
    if not isinstance(data, dict):
        raise ConfigError("%s : objet JSON attendu ; aucune modification" % path)
    return data


def _section(container, key, kind, label):
    value = container.get(key)
    if value is None:
        value = kind()
        container[key] = value
    elif not isinstance(value, kind):
        raise ConfigError("%s : type inattendu dans les réglages existants ; aucune modification" % label)
    return value


def merge(current, fragment):
    """Fusion idempotente : (réglages résultants, changements, remarques)."""
    result = copy.deepcopy(current or {})
    changes, notes = [], []
    rules = fragment.get("permissions", {}).get("ask", [])
    if rules:
        permissions = _section(result, "permissions", dict, "permissions")
        ask = _section(permissions, "ask", list, "permissions.ask")
        allow = permissions.get("allow") if isinstance(permissions.get("allow"), list) else []
        for rule in rules:
            if rule not in ask:
                ask.append(rule)
                changes.append("+ permissions.ask : %s" % rule)
            if rule in allow:
                notes.append("%s figure aussi dans permissions.allow : la règle ask prévaut (ordre deny, ask, allow)" % rule)
    if fragment.get("hooks"):
        hooks = _section(result, "hooks", dict, "hooks")
        for event, groups in fragment["hooks"].items():
            existing = _section(hooks, event, list, "hooks.%s" % event)
            for group in groups:
                same = [g for g in existing if isinstance(g, dict) and g.get("matcher") == group["matcher"]
                        and isinstance(g.get("hooks"), list)]
                if not same:
                    existing.append(copy.deepcopy(group))
                    for handler in group["hooks"]:
                        changes.append("+ hooks.%s [%s] : %s" % (event, group["matcher"], handler["command"]))
                    continue
                for handler in group["hooks"]:
                    if not any(isinstance(h, dict) and h.get("command") == handler["command"] for h in same[0]["hooks"]):
                        same[0]["hooks"].append(copy.deepcopy(handler))
                        changes.append("+ hooks.%s [%s] : %s" % (event, group["matcher"], handler["command"]))
        if result.get("disableAllHooks") is True:
            notes.append("disableAllHooks vaut true dans ce fichier : les hooks ajoutés resteront inactifs")
    return result, changes, notes


def remove(current, fragment):
    """Retire les entrées identiques à celles du fragment : (réglages résultants, changements)."""
    result = copy.deepcopy(current or {})
    changes = []
    rules = set(fragment.get("permissions", {}).get("ask", []))
    permissions = result.get("permissions")
    if isinstance(permissions, dict) and isinstance(permissions.get("ask"), list):
        kept = []
        for rule in permissions["ask"]:
            if rule in rules:
                changes.append("- permissions.ask : %s" % rule)
            else:
                kept.append(rule)
        permissions["ask"] = kept
        if not kept:
            del permissions["ask"]
        if not permissions:
            del result["permissions"]
    hooks = result.get("hooks")
    if isinstance(hooks, dict):
        for event, groups in fragment.get("hooks", {}).items():
            commands = set(h["command"] for g in groups for h in g["hooks"])
            existing = hooks.get(event)
            if not isinstance(existing, list):
                continue
            kept_groups = []
            for group in existing:
                if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                    kept_groups.append(group)
                    continue
                handlers = []
                for handler in group["hooks"]:
                    if isinstance(handler, dict) and handler.get("command") in commands:
                        changes.append("- hooks.%s [%s] : %s" % (event, group.get("matcher", ""), handler["command"]))
                    else:
                        handlers.append(handler)
                if handlers:
                    group["hooks"] = handlers
                    kept_groups.append(group)
            if kept_groups:
                hooks[event] = kept_groups
            else:
                del hooks[event]
        if not hooks:
            del result["hooks"]
    return result, changes


def render(settings):
    return json.dumps(settings, ensure_ascii=False, indent=2) + "\n"


def write_settings(path, settings, backup_root, stamp):
    """Écrit les réglages (remplacement atomique) après sauvegarde du fichier existant ; renvoie la sauvegarde."""
    backup = None
    if os.path.exists(path):
        # Jamais d'écrasement d'une sauvegarde antérieure (deux écritures dans la même seconde) : suffixe -2, -3…
        directory, number = os.path.join(backup_root, stamp), 2
        while os.path.exists(os.path.join(directory, ".claude", os.path.basename(path))):
            directory, number = "%s-%d" % (os.path.join(backup_root, stamp), number), number + 1
        backup = os.path.join(directory, ".claude", os.path.basename(path))
        os.makedirs(os.path.dirname(backup), exist_ok=True)
        with open(path, "rb") as source, open(backup, "wb") as target:
            target.write(source.read())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = path + ".engstd-tmp"
    with open(temporary, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(render(settings))
    os.replace(temporary, path)
    return backup
