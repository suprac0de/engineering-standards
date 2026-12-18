"""Quality gate : sélection, exécution et classement des checks.

Statuts : PASS, FAIL, WARNING, NOT_APPLICABLE, NOT_RUN, ERROR. Un check non exécuté n'est jamais PASS.

Attribution aux contrôles (`control_statuses`) :
- check à code de sortie : le statut s'applique à tous ses contrôles ;
- check avec analyse de rapport : le statut s'applique au premier contrôle déclaré ; pour les autres,
  un FAIL devient WARNING (« résultats à trier ») car l'outil ne dit pas quel contrôle est en cause ;
- fitness functions : statut par contrôle selon les règles qui le visent.
"""

import fnmatch
import glob
import hashlib
import json
import os
import re

from . import runner, severity_rank, versions
from .fitness import FitnessConfigError, run_fitness
from .parsers import PARSERS, ParseError
from .projectfiles import load_validated

# Motif des checks qu'une simulation n'exécute pas ; `engstd gate --dry-run` s'en sert pour les distinguer.
DRY_RUN_REASON = "simulation (--dry-run) : non exécuté"
_PLACEHOLDER = re.compile(r"\{(exe|workdir|out_dir|pm|param:[A-Za-z0-9_.-]+|first:[^}]+)\}")


class _MissingParam(Exception):
    pass


def _safe_name(text):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", text).strip("_") or "check"


def _fingerprint(*parts):
    return hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:16]


class Gate(object):
    def __init__(self, paths, catalog, detection, selection_ctx, policy, project_gates, exceptions,
                 redactor, out_dir, now, dry_run=False, only=None):
        self.paths = paths
        self.catalog = catalog
        self.detection = detection
        self.ctx = selection_ctx
        self.policy = policy
        self.config = project_gates
        self.exceptions = exceptions
        self.redactor = redactor
        self.out_dir = out_dir
        self.now = now
        self.dry_run = dry_run
        self.only = only or []
        self.notes = []

    # -- inventaire --------------------------------------------------------------------------
    def checks(self):
        selected = []
        for check in sorted(self.catalog.checks.values(), key=lambda c: c["id"]):
            source = check["_source"]
            if source.startswith("pack:"):
                pack_id = source[5:]
                pack = self.catalog.packs.get(pack_id)
                if pack_id not in self.ctx.active_packs or not pack or pack["status"] != "implemented":
                    continue
            selected.append(check)
        selected.extend(sorted(self.config["checks"], key=lambda c: c["id"]))
        return selected

    def instances(self, check):
        root = self.paths.project_root
        if check["scope"] == "repository":
            return [(None, root)]
        source = check["_source"]
        if source.startswith("pack:"):
            components = [c for c in self.detection["components"] if c["pack"] == source[5:]]
            if not components:
                self.notes.append("%s : pack déclaré mais aucun composant détecté, exécution à la racine" % check["id"])
                return [(None, root)]
        else:
            components = list(self.detection["components"]) or [None]
            if components == [None]:
                return [(None, root)]
        result = []
        for component in components:
            workdir = root if component["path"] == "." else os.path.join(root, component["path"])
            result.append((component, workdir))
        return result

    def _selected(self, check_id, instance_id):
        if not self.only:
            return True
        return any(fnmatch.fnmatchcase(check_id, p) or fnmatch.fnmatchcase(instance_id, p) for p in self.only)

    # -- conditions --------------------------------------------------------------------------
    def _conditions(self, conditions, workdir, component):
        """Retourne la liste des conditions non remplies (vide si toutes le sont)."""
        unmet = []
        exists = lambda name: os.path.exists(os.path.join(workdir, name))
        if "files_any" in conditions and not any(os.path.isfile(os.path.join(workdir, f)) for f in conditions["files_any"]):
            unmet.append("aucun des fichiers %s" % ", ".join(conditions["files_any"]))
        if "files_all" in conditions:
            missing = [f for f in conditions["files_all"] if not os.path.isfile(os.path.join(workdir, f))]
            if missing:
                unmet.append("fichiers absents : %s" % ", ".join(missing))
        if "dirs_any" in conditions and not any(os.path.isdir(os.path.join(workdir, d)) for d in conditions["dirs_any"]):
            unmet.append("aucun des dossiers %s" % ", ".join(conditions["dirs_any"]))
        if "globs_any" in conditions:
            if not any(glob.glob(os.path.join(glob.escape(workdir), pattern), recursive=True) for pattern in conditions["globs_any"]):
                unmet.append("aucun fichier ne correspond à %s" % ", ".join(conditions["globs_any"]))
        if "file_contains" in conditions:
            spec = conditions["file_contains"]
            found = False
            for name in spec["files"]:
                path = os.path.join(workdir, name)
                if os.path.isfile(path):
                    with open(path, "r", encoding="utf-8", errors="replace") as handle:
                        content = handle.read(4 * 1024 * 1024)
                    if any(token in content for token in spec["any"]):
                        found = True
                        break
            if not found:
                unmet.append("%s ne contient aucun de : %s" % ("/".join(spec["files"]), ", ".join(spec["any"])))
        if "npm_script" in conditions:
            scripts = {}
            if exists("package.json"):
                try:
                    with open(os.path.join(workdir, "package.json"), "r", encoding="utf-8") as handle:
                        scripts = (json.load(handle) or {}).get("scripts") or {}
                except (ValueError, OSError):
                    scripts = {}
            if conditions["npm_script"] not in scripts:
                unmet.append("script npm « %s » absent" % conditions["npm_script"])
        if "package_manager" in conditions:
            manager = (component or {}).get("package_manager")
            if manager not in conditions["package_manager"]:
                unmet.append("gestionnaire de paquets %s hors de %s" % (manager, ", ".join(conditions["package_manager"])))
        if "env_all" in conditions:
            missing = [v for v in conditions["env_all"] if not os.environ.get(v)]
            if missing:
                unmet.append("variables d'environnement absentes : %s" % ", ".join(missing))
        if "params" in conditions:
            missing = [p for p in conditions["params"] if not self.config["params"].get(p)]
            if missing:
                unmet.append("paramètres absents de quality-gates.yml : %s" % ", ".join(missing))
        return unmet

    # -- exécution ---------------------------------------------------------------------------
    def run(self):
        results = []
        for check in self.checks():
            for component, workdir in self.instances(check):
                instance_id = check["id"] if component is None else "%s@%s" % (check["id"], component["path"])
                if not self._selected(check["id"], instance_id):
                    continue
                results.append(self._run_instance(check, component, workdir, instance_id))
        return results

    def _base(self, check, component, workdir, instance_id):
        return {
            "id": instance_id, "check_id": check["id"], "title": check["title"], "domain": check["domain"],
            "severity": check["severity"], "controls": list(check["controls"]), "source": check["_source"],
            "component": component["id"] if component else None, "workdir": self.paths.rel(workdir),
            "status": None, "reason": "", "command": None, "exit_code": None, "duration_seconds": None,
            "tool": None, "tool_version": None, "log": None, "report_file": None, "findings": [],
            "control_statuses": {}, "control_notes": {}, "notes": [],
        }

    def _finish(self, result, status, reason, per_control=None):
        result["status"] = status
        result["reason"] = reason
        result["control_statuses"] = per_control or dict((c, status) for c in result["controls"])
        return result

    def _run_instance(self, check, component, workdir, instance_id):
        result = self._base(check, component, workdir, instance_id)
        if check["id"] in self.config["disabled"]:
            return self._finish(result, "NOT_RUN", "désactivé par le projet : %s" % self.config["disabled"][check["id"]])
        unmet = self._conditions(check.get("when") or {}, workdir, component)
        if unmet:
            return self._finish(result, "NOT_APPLICABLE", "; ".join(unmet))
        unmet = self._conditions(check.get("requires") or {}, workdir, component)
        if unmet:
            return self._finish(result, "NOT_RUN", "prérequis absent : %s" % "; ".join(unmet))
        if "builtin" in check:
            return self._run_builtin(check, result)
        return self._run_tool(check, component, workdir, result)

    def _run_tool(self, check, component, workdir, result):
        tool = check["tool"]
        result["tool"] = tool["name"]
        manager = (component or {}).get("package_manager") or "npm"
        names = [name.replace("{pm}", manager) for name in tool["executables"]]
        executable, notes = runner.resolve_executable(names, workdir)
        result["notes"].extend(notes)
        if executable is None:
            hint = (" — installation : %s" % tool["install_hint"]) if tool.get("install_hint") else ""
            return self._finish(result, "NOT_RUN", "outil introuvable (%s)%s" % (", ".join(names), hint))
        env = runner.tool_environment()
        if tool.get("version_args") is not None and not self.dry_run:
            probe = runner.run([executable] + list(tool["version_args"]), workdir, 120, env)
            output = (probe["stdout"] or "") + "\n" + (probe["stderr"] or "")
            match = re.search(tool.get("version_regex") or r"([0-9]+(?:\.[0-9]+)+)", output)
            result["tool_version"] = match.group(1) if match else None
            if tool.get("min_version"):
                ok = versions.at_least(result["tool_version"], tool["min_version"])
                if ok is False:
                    return self._finish(result, "NOT_RUN", "%s %s antérieur au minimum %s" % (tool["name"], result["tool_version"], tool["min_version"]))
                if ok is None:
                    result["notes"].append("version de %s non déterminée (minimum %s)" % (tool["name"], tool["min_version"]))
        override = self.config["overrides"].get(check["id"]) or {}
        args = override.get("args") or check["run"]["args"]
        timeout = override.get("timeout_seconds") or check["run"]["timeout_seconds"]
        if override.get("args"):
            result["notes"].append("commande remplacée par engineering-framework/project/quality-gates.yml")
        out_dir = os.path.join(self.out_dir, "checks", _safe_name(result["id"]))
        values = {
            "exe": executable, "workdir": workdir, "out_dir": out_dir,
            "pm": manager,
        }
        if "{pm}" in tool["executables"] and manager != "npm" and "--" in args:
            # Seul npm attend « -- » avant les arguments du script ; pnpm le transmet tel quel au script.
            args = list(args)
            args.remove("--")
        try:
            argv = [self._expand(arg, values, workdir) for arg in args]
        except _MissingParam as exc:
            return self._finish(result, "NOT_RUN", "paramètre absent de quality-gates.yml : %s" % exc)
        if not any("{exe}" in arg for arg in args):
            argv = [executable] + argv
        result["command"] = [self.redactor(self.paths.rel(a) if os.path.isabs(a) and a.startswith(self.paths.project_root) else a) for a in argv]
        unsafe = runner.unsafe_batch_argument(executable, argv[1:])
        if unsafe is not None:
            return self._finish(result, "ERROR", "argument refusé pour un script batch Windows (métacaractère cmd) : %s" % self.redactor(unsafe))
        if self.dry_run:
            return self._finish(result, "NOT_RUN", DRY_RUN_REASON)

        os.makedirs(out_dir, exist_ok=True)
        run = runner.run(argv, workdir, timeout, env)
        result["exit_code"] = run["exit_code"]
        result["duration_seconds"] = run["duration_seconds"]
        log_path = os.path.join(out_dir, "output.log")
        header = ["check: %s" % result["id"], "workdir: %s" % result["workdir"], "command: %s" % " ".join(result["command"]),
                  "tool_version: %s" % result["tool_version"]]
        runner.write_log(log_path, header, run, self.redactor)
        result["log"] = self.paths.rel(log_path)
        return self._classify(check, result, run, values, workdir)

    def _expand(self, arg, values, workdir):
        def replace(match):
            key = match.group(1)
            if key in values:
                return values[key]
            if key.startswith("param:"):
                name = key[6:]
                if not self.config["params"].get(name):
                    raise _MissingParam(name)
                return self.config["params"][name]
            options = key[6:].split("|")
            for option in options:
                if os.path.exists(os.path.join(workdir, option)):
                    return option
            return options[-1]
        return _PLACEHOLDER.sub(replace, arg)

    def _classify(self, check, result, run, values, workdir):
        spec = check.get("result") or {}
        if run["timed_out"]:
            return self._finish(result, "ERROR", "délai dépassé (%d s) : processus arrêté" % (check["run"]["timeout_seconds"]))
        if run["exit_code"] is None:
            return self._finish(result, "ERROR", run["error"] or "exécution impossible")
        code = run["exit_code"]
        if code in spec.get("pass_exit_codes", [0]):
            base = "PASS"
        elif code in spec.get("warn_exit_codes", []):
            base = "WARNING"
        elif code in spec.get("fail_exit_codes", []) or (spec.get("fail_exit_code_min") is not None and code >= spec["fail_exit_code_min"]):
            base = "FAIL"
        else:
            return self._finish(result, "ERROR", "code de sortie inattendu %s (voir le journal)" % code)
        reason = "code de sortie %d" % code
        status = base
        parser = spec.get("parser", "none")
        report_path = self._expand(spec["report_file"], values, workdir) if spec.get("report_file") else None
        if report_path:
            result["report_file"] = self.paths.rel(report_path)
        per_control = None
        if parser != "none":
            text = None
            if report_path is None:
                text = run["stdout"]
            elif os.path.isfile(report_path):
                with open(report_path, "r", encoding="utf-8", errors="replace") as handle:
                    text = handle.read()
            if text is None:
                result["notes"].append("rapport non produit : résultat fondé sur le code de sortie")
            else:
                try:
                    raw_findings = PARSERS[parser](text)
                except ParseError as exc:
                    return self._finish(result, "ERROR", "rapport illisible (%s) : %s" % (parser, exc))
                threshold = spec.get("fail_on_severity", "high")
                result["findings"] = self._to_findings(check, result, raw_findings, workdir)
                above = [f for f in raw_findings if severity_rank(f["severity"]) >= severity_rank(threshold)]
                if above:
                    status = "FAIL"
                    reason = "%d résultat(s) de sévérité ≥ %s sur %d" % (len(above), threshold, len(raw_findings))
                elif raw_findings:
                    status = "WARNING"
                    reason = "%d résultat(s), tous de sévérité < %s" % (len(raw_findings), threshold)
                elif base == "FAIL":
                    reason = "code d'échec %d sans résultat analysable (voir le journal)" % code
                else:
                    status = base
                    reason = "aucun résultat (%s)" % reason
            primary = result["controls"][0]
            per_control = dict((c, status if (c == primary or status != "FAIL") else "WARNING") for c in result["controls"])
            if status == "FAIL" and len(result["controls"]) > 1:
                result["notes"].append("résultats rattachés à %s ; pour %s, à trier (WARNING)" % (primary, ", ".join(result["controls"][1:])))
        if spec.get("require_report_file") and not (report_path and os.path.isfile(report_path)):
            return self._finish(result, "ERROR", "rapport attendu absent : %s" % (result["report_file"] or "?"))
        if status == "FAIL" and check.get("on_fail") == "warning":
            status = "WARNING"
            per_control = dict((c, "WARNING") for c in result["controls"])
            result["notes"].append("on_fail: warning — échec rapporté comme avertissement")
        return self._finish(result, status, reason, per_control)

    def _to_findings(self, check, result, raw_findings, workdir):
        findings, seen = [], {}
        stamp = self.now.isoformat(timespec="seconds")
        for raw in raw_findings:
            file_path = raw.get("file")
            if file_path and not os.path.isabs(file_path):
                file_path = self.paths.rel(os.path.join(workdir, file_path))
            elif file_path:
                file_path = self.paths.rel(file_path)
            base_fp = _fingerprint(check["id"], raw["rule_id"], file_path, raw.get("message"))
            seen[base_fp] = seen.get(base_fp, 0) + 1
            fingerprint = base_fp if seen[base_fp] == 1 else _fingerprint(base_fp, seen[base_fp])
            finding = {
                "id": "TOOL-%s" % fingerprint[:12],
                "control_id": check["controls"][0],
                "check_id": result["id"],
                "title": self.redactor(raw["title"] or raw["rule_id"])[:200],
                "domain": check["domain"],
                "severity": raw["severity"],
                "confidence": "medium",
                "location": {"file": file_path, "line": raw.get("line")},
                "description": self.redactor(raw.get("message") or raw["title"] or raw["rule_id"]) or raw["rule_id"],
                "impact": "Résultat d'outil non confirmé manuellement : impact et exploitabilité à évaluer.",
                "evidence": ["%s %s, règle %s%s" % (result["tool"], result["tool_version"] or "", raw["rule_id"],
                                                    (", rapport %s" % result["report_file"]) if result["report_file"] else "")],
                "recommendation": self.redactor(raw.get("help") or "Analyser le résultat, corriger ou documenter un faux positif."),
                "status": "OPEN",
                "source": "tool",
                "tool": result["tool"],
                "fingerprint": fingerprint,
                "owner": None,
                "created_at": stamp,
                "updated_at": None,
                "exception_expiry": None,
            }
            if result["component"]:
                finding["location"]["component"] = result["component"]
            findings.append(finding)
        return findings

    # -- vérifications intégrées -------------------------------------------------------------
    def _run_builtin(self, check, result):
        kind = check["builtin"]
        result["tool"] = "engstd:%s" % kind
        if self.dry_run and kind == "fitness":
            return self._finish(result, "NOT_RUN", DRY_RUN_REASON)
        handler = getattr(self, "_builtin_" + kind)
        return handler(check, result)

    def _builtin_profile_complete(self, check, result):
        profile = self.ctx.profile
        if not profile.exists:
            return self._finish(result, "FAIL", "profil projet absent (%s)" % self.paths.rel(profile.path))
        errors = [message for level, message in profile.issues if level == "error"]
        if errors:
            return self._finish(result, "FAIL", "valeurs invalides : %s" % "; ".join(errors))
        missing = profile.missing_required()
        if missing:
            return self._finish(result, "FAIL", "%d champ(s) non renseigné(s) : %s" % (len(missing), ", ".join(missing)))
        if profile.version == 1:
            return self._finish(result, "WARNING", "profil complet mais au format 1.x")
        return self._finish(result, "PASS", "champs de risque, d'architecture et de responsabilité renseignés")

    def _builtin_files_present(self, check, result):
        args = check.get("builtin_args") or {}
        root = self.paths.project_root
        present = lambda name: os.path.exists(os.path.join(root, name))
        if args.get("all"):
            missing = [f for f in args["all"] if not present(f)]
            if missing:
                return self._finish(result, "FAIL", "absents : %s" % ", ".join(missing))
        if args.get("any"):
            found = [f for f in args["any"] if present(f)]
            if not found:
                return self._finish(result, "FAIL", "aucun de : %s" % ", ".join(args["any"]))
            return self._finish(result, "PASS", "présent : %s" % found[0])
        return self._finish(result, "PASS", "fichiers présents")

    def _builtin_ci_config(self, check, result):
        systems = self.detection["ci"]
        if not systems:
            return self._finish(result, "FAIL", "aucune configuration d'intégration continue reconnue")
        return self._finish(result, "PASS", "CI détectée : %s" % ", ".join("%s (%s)" % (s["system"], s["file"]) for s in systems))

    def _builtin_exceptions_valid(self, check, result):
        if not self.exceptions:
            return self._finish(result, "PASS", "aucune exception déclarée")
        bad = [e for e in self.exceptions if e["state"] != "active"]
        if bad:
            return self._finish(result, "FAIL", "; ".join("%s %s (%s)" % (e["id"], e["state"], ", ".join(e["problems"])) for e in bad))
        return self._finish(result, "PASS", "%d exception(s) active(s), toutes valides" % len(self.exceptions))

    def _builtin_fitness(self, check, result):
        path = self.paths.architecture_rules
        try:
            config = load_validated(path, self.paths.framework_root, "architecture-rules.schema.json")
            outcome = run_fitness(self.paths.project_root, config)
        except FitnessConfigError as exc:
            return self._finish(result, "ERROR", "règles d'architecture incohérentes : %s" % exc)
        except Exception as exc:  # ConfigError compris : le check devient ERROR, jamais PASS
            return self._finish(result, "ERROR", str(exc))
        unknown = [c for c in outcome["rules_by_control"] if c not in self.catalog.controls]
        if unknown:
            return self._finish(result, "ERROR", "règles rattachées à des contrôles inconnus : %s" % ", ".join(unknown))
        stamp = self.now.isoformat(timespec="seconds")
        for violation in outcome["violations"]:
            fingerprint = _fingerprint("fitness", violation["rule_id"], violation["file"], violation["message"])
            control = self.catalog.controls[violation["control"]]
            result["findings"].append({
                "id": "FIT-%s" % fingerprint[:12], "control_id": violation["control"], "check_id": result["id"],
                "title": "Règle d'architecture %s non respectée" % violation["rule_id"], "domain": control["domain"],
                "severity": violation["severity"], "confidence": "high",
                "location": {"file": violation["file"], "line": violation["line"]},
                "description": violation["message"],
                "impact": "Écart à l'architecture décidée : couplage non maîtrisé entre modules.",
                "evidence": ["engstd fitness, règle %s (%s)" % (violation["rule_id"], self.paths.rel(path))],
                "recommendation": "Passer par l'API publique du module visé, ou modifier la règle par une décision d'architecture (ADR).",
                "status": "OPEN", "source": "tool", "tool": "engstd-fitness", "fingerprint": fingerprint,
                "owner": None, "created_at": stamp, "updated_at": None, "exception_expiry": None,
            })
        # Une règle prouve aussi le contrôle du Core que son contrôle raffine (MODMONO-BOUND-001 → ARC-BOUND-001).
        def with_refined(control_ids):
            expanded = set(control_ids)
            for control_id in control_ids:
                expanded.update(self.catalog.controls[control_id].get("refines", []))
            return expanded
        failing = with_refined(set(v["control"] for v in outcome["violations"]))
        covered = with_refined(set(outcome["rules_by_control"]))
        per_control = {}
        for control_id in set(result["controls"]) | covered:
            if control_id in failing:
                per_control[control_id] = "FAIL"
            elif control_id in covered:
                per_control[control_id] = "PASS"
            else:
                per_control[control_id] = "NOT_RUN"
                result["control_notes"][control_id] = "aucune règle d'architecture ne vise ce contrôle"
        result["controls"] = sorted(per_control)
        summary = "%d fichier(s) analysé(s), %d dépendance(s) inter-modules, %d violation(s)" % (
            outcome["files_scanned"], outcome["dependencies"], len(outcome["violations"]))
        if outcome["files_unassigned"]:
            result["notes"].append("%d fichier(s) hors de tout module déclaré" % outcome["files_unassigned"])
        status = "FAIL" if outcome["violations"] else "PASS"
        if outcome["files_scanned"] == 0:
            return self._finish(result, "NOT_RUN", "aucun fichier source trouvé dans source_roots", dict((c, "NOT_RUN") for c in per_control))
        return self._finish(result, status, summary, per_control)
