#!/usr/bin/env python3
"""Génère scripts/legacy-checksums.txt : empreintes SHA-256 de toutes les versions 1.x des fichiers installés.

Les installations 1.x n'ont pas de manifeste. Pour savoir si un fichier installé a été personnalisé, l'installateur
compare son empreinte à toutes celles que ce fichier a eues dans l'historique 1.x. Les retours chariot sont retirés
avant calcul, comme dans les installateurs (un fichier converti en CRLF par git sous Windows reste reconnu).

Commits retenus : ceux qui ne contiennent pas de fichier VERSION à la racine (la 1.x n'en avait pas).
Fichiers retenus : ceux que les installateurs 1.x copiaient (.claude/skills/ et le contenu de engineering-framework/,
hors project/, qui appartient au projet).

Usage (depuis la racine du dépôt, historique complet nécessaire) :
    python3 scripts/dev/generate_legacy_checksums.py            # écrit scripts/legacy-checksums.txt
    python3 scripts/dev/generate_legacy_checksums.py --check    # code 1 si le fichier n'est pas à jour
"""

import argparse
import hashlib
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUTPUT = os.path.join(ROOT, "scripts", "legacy-checksums.txt")
HEADER = ("# Empreintes SHA-256 (retours chariot retirés) des fichiers installés par les versions 1.x.\n"
          "# Généré par scripts/dev/generate_legacy_checksums.py — ne pas modifier à la main.\n")


def git(*args, binary=False):
    out = subprocess.run(["git", "-C", ROOT] + list(args), check=True, stdout=subprocess.PIPE).stdout
    return out if binary else out.decode("utf-8")


def installed_by_1x(path):
    if path.startswith(".claude/skills/"):
        return True
    return path.startswith("engineering-framework/") and not path.startswith("engineering-framework/project/")


def generate():
    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        raise SystemExit("historique git incomplet (clone superficiel) : impossible de générer les empreintes 1.x")
    entries = set()
    for commit in git("rev-list", "HEAD").split():
        names = git("ls-tree", "-r", "--name-only", commit).splitlines()
        if "VERSION" in names:
            continue
        for path in names:
            if installed_by_1x(path):
                content = git("show", "%s:%s" % (commit, path), binary=True).replace(b"\r", b"")
                entries.add((path, hashlib.sha256(content).hexdigest()))
    lines = ["%s  %s\n" % (digest, path) for path, digest in sorted(entries)]
    return HEADER + "".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    text = generate()
    if args.check:
        with open(OUTPUT, encoding="utf-8") as handle:
            current = handle.read()
        if current != text:
            sys.stderr.write("scripts/legacy-checksums.txt n'est pas à jour : relancer le générateur\n")
            return 1
        return 0
    with open(OUTPUT, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    print("%s : %d empreintes" % (os.path.relpath(OUTPUT, ROOT), text.count("\n") - 2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
