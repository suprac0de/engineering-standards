"""Lecture des fichiers YAML et JSON avec messages d'erreur exploitables."""

import datetime
import json
import os

from .errors import ConfigError, DependencyError

try:  # PyYAML est la seule dépendance externe du moteur.
    import yaml  # type: ignore
except ImportError:  # pragma: no cover - dépend de l'environnement
    yaml = None


def require_yaml():
    if yaml is None:
        raise DependencyError(
            "PyYAML est requis : python3 -m pip install -r engineering-framework/tools/requirements.txt"
        )


def load_yaml(path):
    """Charge un fichier YAML (safe_load). Lève ConfigError si absent ou invalide."""
    require_yaml()
    if not os.path.isfile(path):
        raise ConfigError("fichier introuvable : %s" % path)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return normalize_scalars(yaml.safe_load(handle))
    except yaml.YAMLError as exc:  # type: ignore[union-attr]
        raise ConfigError("YAML invalide dans %s : %s" % (path, exc))
    except UnicodeDecodeError as exc:
        raise ConfigError("encodage non UTF-8 dans %s : %s" % (path, exc))


def normalize_scalars(value):
    """Convertit les dates YAML en chaînes ISO pour que la validation et le rendu soient uniformes."""
    if isinstance(value, datetime.datetime):
        return value.isoformat()
    if isinstance(value, datetime.date):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: normalize_scalars(item) for key, item in value.items()}
    if isinstance(value, list):
        return [normalize_scalars(item) for item in value]
    return value


def load_json(path):
    if not os.path.isfile(path):
        raise ConfigError("fichier introuvable : %s" % path)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ConfigError("JSON invalide dans %s : %s" % (path, exc))


def load_data(path):
    """Charge YAML ou JSON selon l'extension."""
    if path.endswith(".json"):
        return load_json(path)
    return load_yaml(path)


def dump_json(data, path):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=False)
        handle.write("\n")


def write_text(path, text):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
