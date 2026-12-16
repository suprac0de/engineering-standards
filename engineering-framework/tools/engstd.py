#!/usr/bin/env python3
"""Point d'entrée du moteur engstd (Python >= 3.9, dépendance unique : PyYAML).

Usage : python3 engineering-framework/tools/engstd.py <commande> [options]
        python3 engineering-framework/tools/engstd.py --help
"""

import os
import sys

if sys.version_info < (3, 9):
    sys.stderr.write("engstd requiert Python 3.9 ou plus récent (version actuelle : %s)\n" % sys.version.split()[0])
    sys.exit(2)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib"))

from engstd.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
