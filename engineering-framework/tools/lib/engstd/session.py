"""Contexte commun à une exécution : catalogue, profil, détection, risque, sélection, politique."""

import datetime
import os

from .catalog import load_catalog
from .detect import detect
from .errors import ConfigError
from .paths import ProjectPaths, framework_version, git_info
from .profile import Profile
from .projectfiles import load_exceptions, load_project_gates
from .redact import Redactor
from .risk import compute_risk
from .selection import SelectionContext, select_controls


class Session(object):
    def __init__(self, project=None, framework=None, policy=None, as_of=None, language=None, exceptions_file=None):
        self.paths = ProjectPaths(project, framework)
        if not os.path.isdir(self.paths.project_root):
            raise ConfigError("dossier projet introuvable : %s" % self.paths.project_root)
        self.catalog = load_catalog(self.paths.framework_root)
        if self.catalog.errors:
            raise ConfigError("catalogue invalide (%d erreur(s)) : exécuter `engstd validate`" % len(self.catalog.errors))
        self.version = framework_version(self.paths.framework_root) or "inconnue"
        self.profile = Profile(self.paths.profile, known_features=set(self.catalog.features))
        self.detection = detect(self.paths.project_root, self.catalog)
        self.risk = compute_risk(self.profile.fact, self.catalog.risk_model)
        self.selection_ctx = SelectionContext(self.catalog, self.profile, self.detection, self.risk)
        self.selection, self.selection_warnings = select_controls(self.catalog, self.selection_ctx)

        if policy:
            policy_id, source = policy, "option --policy"
        elif self.profile.gate_policy:
            policy_id, source = self.profile.gate_policy, "profil (quality.gate_policy)"
        else:
            policy_id, source = self.risk["default_policy"], "niveau de risque %s" % self.risk["tier"]
        if policy_id not in self.catalog.policies:
            raise ConfigError("politique inconnue : %s (disponibles : %s)" % (policy_id, ", ".join(sorted(self.catalog.policies))))
        self.policy = self.catalog.policies[policy_id]
        self.policy_source = source

        self.now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
        self.as_of = as_of or datetime.date.today()
        self.language = language or self.profile.reporting_language
        self.exceptions = load_exceptions(exceptions_file or self.paths.exceptions, self.paths.framework_root,
                                          self.policy, self.as_of, self.catalog)
        self.project_gates = load_project_gates(self.paths.quality_gates, self.paths.framework_root, self.catalog)
        self.redactor = Redactor()
        self.git = git_info(self.paths.project_root)

    def new_report_dir(self, kind, out=None, create=True):
        """Nouveau dossier de rapport ; n'écrase jamais un dossier existant. `create=False` : chemin seulement."""
        base = out or self.paths.audits_dir
        stamp = datetime.datetime.now().strftime("%Y-%m-%d-%H%M")
        candidate = os.path.join(base, "%s-%s" % (stamp, kind))
        index = 2
        while os.path.exists(candidate):
            candidate = os.path.join(base, "%s-%s-%d" % (stamp, kind, index))
            index += 1
        if create:
            os.makedirs(candidate)
        return candidate
