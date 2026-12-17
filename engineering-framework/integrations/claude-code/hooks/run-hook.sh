#!/bin/sh
# Lanceur des hooks Claude Code du framework engineering-standards : exécute engstd_hook.py avec le premier
# interpréteur Python 3.9 ou plus récent trouvé (python3, puis python).
#
# Usage (réglages Claude Code, proposés par « engstd claude-settings ») :
#   sh "${CLAUDE_PROJECT_DIR}/engineering-framework/integrations/claude-code/hooks/run-hook.sh" pre-tool-use|post-tool-use
#
# Sans Python, le hook n'est pas exécuté : message sur la sortie d'erreur et code 1, que Claude Code affiche comme un
# échec non bloquant. Jamais de faux succès silencieux.

dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || {
  echo "engstd hook : dossier du hook introuvable : contrôle non exécuté (NOT_RUN)" >&2
  exit 1
}
for candidate in python3 python; do
  # -I -S : sonde rapide et isolée ; écarte aussi l'alias « python3 » de Windows qui ouvre le Microsoft Store.
  if command -v "$candidate" >/dev/null 2>&1 &&
    "$candidate" -I -S -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
    exec "$candidate" -I "$dir/engstd_hook.py" "$@"
  fi
done
echo "engstd hook : Python 3.9 ou plus récent introuvable : contrôle non exécuté (NOT_RUN)" >&2
exit 1
