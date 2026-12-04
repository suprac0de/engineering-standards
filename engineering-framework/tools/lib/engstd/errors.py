"""Erreurs du moteur. Les erreurs de configuration donnent le code retour 2."""


class EngstdError(Exception):
    """Erreur générique du moteur."""


class ConfigError(EngstdError):
    """Fichier de configuration absent, illisible ou invalide."""


class DependencyError(EngstdError):
    """Dépendance Python manquante (PyYAML)."""
