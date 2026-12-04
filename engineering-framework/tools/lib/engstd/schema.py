"""Validateur JSON Schema minimal (sous-ensemble utilisé par le framework).

Mots-clés pris en charge : type, enum, const, pattern, minLength, minItems, maxItems, uniqueItems,
minimum, maximum, required, properties, additionalProperties, items, $ref (local), $defs, format
(date, date-time-or-date). Tout autre mot-clé présent dans un schéma est signalé comme non supporté,
pour éviter qu'une contrainte soit silencieusement ignorée.
"""

import datetime
import json
import os
import re

_SUPPORTED = {
    "$schema", "$id", "$defs", "$ref", "title", "description", "type", "enum", "const", "pattern",
    "minLength", "minItems", "maxItems", "uniqueItems", "minimum", "maximum", "required",
    "properties", "additionalProperties", "items", "format",
}

_TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


class SchemaError(Exception):
    """Le schéma lui-même utilise une construction non supportée."""


def _check_format(fmt, value):
    if not isinstance(value, str):
        return True
    try:
        if fmt == "date":
            datetime.date.fromisoformat(value)
            return True
        if fmt == "date-time-or-date":
            if re.match(r"^\d{4}-\d{2}-\d{2}$", value):
                datetime.date.fromisoformat(value)
                return True
            candidate = value[:-1] + "+00:00" if value.endswith("Z") else value
            datetime.datetime.fromisoformat(candidate)
            return True
    except ValueError:
        return False
    return True  # format inconnu : annotation seulement


def load_schema(path):
    with open(path, "r", encoding="utf-8") as handle:
        schema = json.load(handle)
    _assert_supported(schema, os.path.basename(path))
    return schema


def _assert_supported(node, where):
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("properties", "$defs"):
                if not isinstance(value, dict):
                    raise SchemaError("%s : %s doit être un objet" % (where, key))
                for sub in value.values():
                    _assert_supported(sub, where)
                continue
            if key not in _SUPPORTED:
                raise SchemaError("%s : mot-clé non supporté par le validateur intégré : %s" % (where, key))
            if key in ("items", "additionalProperties"):
                _assert_supported(value, where)


def validate(instance, schema, root=None, path="$"):
    """Retourne une liste de messages d'erreur (vide si valide)."""
    root = root if root is not None else schema
    errors = []
    _validate(instance, schema, root, path, errors)
    return errors


def _resolve(ref, root):
    if not ref.startswith("#/"):
        raise SchemaError("référence non locale non supportée : %s" % ref)
    node = root
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def _validate(value, schema, root, path, errors):
    if schema is True or schema == {}:
        return
    if schema is False:
        errors.append("%s : valeur non autorisée" % path)
        return
    if "$ref" in schema:
        _validate(value, _resolve(schema["$ref"], root), root, path, errors)
        return

    if "type" in schema:
        allowed = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_TYPES[t](value) for t in allowed):
            errors.append("%s : type attendu %s, obtenu %s" % (path, "/".join(allowed), type(value).__name__))
            return
    if "const" in schema and value != schema["const"]:
        errors.append("%s : valeur attendue %r, obtenu %r" % (path, schema["const"], value))
    if "enum" in schema and value not in schema["enum"]:
        errors.append("%s : valeur %r hors de %s" % (path, value, schema["enum"]))

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append("%s : longueur minimale %d" % (path, schema["minLength"]))
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append("%s : %r ne respecte pas le motif %s" % (path, value, schema["pattern"]))
        if "format" in schema and not _check_format(schema["format"], value):
            errors.append("%s : %r n'est pas au format %s" % (path, value, schema["format"]))

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append("%s : minimum %s" % (path, schema["minimum"]))
        if "maximum" in schema and value > schema["maximum"]:
            errors.append("%s : maximum %s" % (path, schema["maximum"]))

    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errors.append("%s : au moins %d élément(s) requis" % (path, schema["minItems"]))
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append("%s : au plus %d élément(s)" % (path, schema["maxItems"]))
        if schema.get("uniqueItems"):
            seen = []
            for item in value:
                marker = json.dumps(item, sort_keys=True, default=str)
                if marker in seen:
                    errors.append("%s : élément dupliqué %s" % (path, marker))
                seen.append(marker)
        if "items" in schema:
            for index, item in enumerate(value):
                _validate(item, schema["items"], root, "%s[%d]" % (path, index), errors)

    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append("%s : champ obligatoire manquant « %s »" % (path, key))
        properties = schema.get("properties", {})
        additional = schema.get("additionalProperties", True)
        for key, item in value.items():
            child = "%s.%s" % (path, key)
            if key in properties:
                _validate(item, properties[key], root, child, errors)
            elif additional is False:
                errors.append("%s : champ inconnu « %s »" % (path, key))
            elif isinstance(additional, dict):
                _validate(item, additional, root, child, errors)
