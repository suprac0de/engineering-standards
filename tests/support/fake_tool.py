"""Outil simulé pour les tests du quality gate (gitleaks, semgrep, trivy, mvn, npm, pnpm, yarn).

Usage : fake_tool.py <outil> [arguments de l'outil...]
Scénario lu dans la variable ENGSTD_FAKE_<OUTIL> (ex. ENGSTD_FAKE_SEMGREP=fail), défaut « pass » :
  pass      aucun résultat, code 0
  fail      résultat de sévérité élevée, code d'échec de l'outil
  warn      résultat de sévérité moyenne uniquement
  crash     code de sortie inattendu (7)
  timeout   attend 60 s (le moteur doit interrompre)
  garbage   rapport illisible
  old       version antérieure au minimum exigé
Aucun accès réseau, aucune écriture hors du chemin de rapport demandé.
"""

import json
import os
import sys
import time


def arg_after(args, *names):
    for index, arg in enumerate(args):
        if arg in names and index + 1 < len(args):
            return args[index + 1]
    return None


def write(path, data):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(data if isinstance(data, str) else json.dumps(data))


def main():
    tool, args = sys.argv[1], sys.argv[2:]
    scenario = os.environ.get("ENGSTD_FAKE_%s" % tool.upper().replace("-", "_"), "pass")
    versions = {"gitleaks": "8.18.4", "semgrep": "1.90.0", "trivy": "Version: 0.56.2", "mvn": "Apache Maven 3.9.9"}
    if args and args[0] in ("version", "--version", "-v"):
        print("0.1.0" if scenario == "old" else versions.get(tool, "1.0.0"))
        return 0
    echo = os.environ.get("ENGSTD_FAKE_ECHO")
    if echo:  # sortie contenant des valeurs secrètes simulées, pour vérifier le masquage des journaux
        print("token utilisé : %s" % os.environ.get(echo, ""))
        print("db.password=hunter2-simule")
    if scenario == "timeout":
        time.sleep(60)
        return 0
    if scenario == "crash":
        sys.stderr.write("erreur interne simulée\n")
        return 7

    if tool == "gitleaks":
        report = arg_after(args, "--report-path")
        if scenario == "garbage":
            write(report, "{pas du json")
            return 1
        if scenario == "fail":
            write(report, [{"RuleID": "generic-api-key", "Description": "Generic API Key", "File": "config/app.properties",
                            "StartLine": 3, "Secret": "REDACTED", "Match": "api_key=REDACTED", "Fingerprint": "f1"}])
            return 1
        write(report, [])
        return 0

    if tool == "semgrep":
        report = arg_after(args, "--output")
        if scenario == "garbage":
            write(report, "nope")
            return 1
        results = []
        if scenario == "fail":
            results.append({"check_id": "java.lang.security.sqli", "path": "src/Repo.java", "start": {"line": 12},
                             "extra": {"severity": "ERROR", "message": "Requête SQL construite par concaténation", "metadata": {"cwe": ["CWE-89"]}}})
        if scenario in ("fail", "warn"):
            results.append({"check_id": "java.lang.best-practice.log", "path": "src/Service.java", "start": {"line": 5},
                            "extra": {"severity": "WARNING", "message": "Journalisation d'une donnée potentiellement sensible", "metadata": {}}})
        write(report, {"results": results, "errors": []})
        return 1 if results else 0

    if tool == "trivy":
        report = arg_after(args, "--output")
        if "cyclonedx" in args:
            write(report, {"bomFormat": "CycloneDX", "specVersion": "1.5", "components": []})
            return 0
        results = []
        if scenario == "fail":
            results.append({"Target": "pom.xml", "Vulnerabilities": [
                {"VulnerabilityID": "CVE-2099-0001", "PkgName": "org.example:lib", "InstalledVersion": "1.0.0",
                 "FixedVersion": "1.0.1", "Severity": "CRITICAL", "Title": "Vulnérabilité fictive"}]})
        if scenario == "warn":
            results.append({"Target": "pom.xml", "Vulnerabilities": [
                {"VulnerabilityID": "CVE-2099-0002", "PkgName": "org.example:lib", "InstalledVersion": "1.0.0",
                 "Severity": "MEDIUM", "Title": "Vulnérabilité fictive moyenne"}]})
        write(report, {"SchemaVersion": 2, "Results": results})
        return 0

    if tool in ("npm", "pnpm", "yarn"):
        if args[:1] == ["audit"]:
            print(json.dumps({"auditReportVersion": 2, "vulnerabilities": {}, "metadata": {"vulnerabilities": {}}}))
            return 0
        print("arguments : %s" % " ".join(args))
        return 1 if scenario == "fail" else 0

    if tool == "mvn":
        return 1 if scenario == "fail" else 0

    sys.stderr.write("outil simulé inconnu : %s\n" % tool)
    return 2


if __name__ == "__main__":
    sys.exit(main())
