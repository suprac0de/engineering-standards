"""Cohérence de l'installation dans un projet : fichiers Claude Code livrés par le framework, présents ou non.

Un installateur plus ancien que la version installée ignore ce qu'il ne connaît pas (celui de la 2.0.0 n'installe ni
agents ni rules), sans erreur : le moteur, lui, est à jour et peut le signaler.
"""

import os

from .errors import EngstdError
from .paths import FRAMEWORK_DIRNAME
from .yamlio import load_yaml

# (liste d'integration.yml, dossier déclaré, dossier par défaut, fichier attendu)
DELIVERED = (
    ("skills", "skills_dir", ".claude/skills", "%s/SKILL.md"),
    ("agents", "agents_dir", ".claude/agents/engineering-framework", "%s.md"),
    ("rules", "rules_dir", ".claude/rules/engineering-framework", "%s.md"),
)


def missing_files(paths):
    """Fichiers déclarés dans integration.yml et absents du projet.

    Liste vide si le framework n'a pas été posé par un installateur dans ce projet (dépôt source, --framework) ou si
    integration.yml est illisible : ce contrôle est une aide, il n'empêche jamais une commande.
    """
    root = paths.framework_root
    if os.path.normcase(root) != os.path.normcase(os.path.join(paths.project_root, FRAMEWORK_DIRNAME)) \
            or not os.path.isfile(os.path.join(root, ".install-manifest")):
        return []
    try:
        data = load_yaml(os.path.join(root, "integrations", "claude-code", "integration.yml"))
    except (OSError, ValueError, EngstdError):
        return []
    missing = []
    for key, directory_key, default, pattern in DELIVERED:
        names = data.get(key) if isinstance(data, dict) else None
        for name in names if isinstance(names, list) else []:
            rel = "%s/%s" % (data.get(directory_key) or default, pattern % name)
            if not os.path.isfile(os.path.join(paths.project_root, *rel.split("/"))):
                missing.append(rel)
    return missing


def notice(paths):
    """Avertissement à afficher, ou None."""
    missing = missing_files(paths)
    if not missing:
        return None
    return ("installation incomplète : %d fichier(s) Claude Code du framework absent(s) (%s%s). Cause probable : "
            "installateur plus ancien que la version installée. Retélécharger l'installateur et le relancer sur ce "
            "projet, sans option." % (len(missing), ", ".join(missing[:2]), "…" if len(missing) > 2 else ""))
