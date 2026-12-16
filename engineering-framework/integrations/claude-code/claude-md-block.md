<!-- engineering-framework:start -->
## Engineering Standards Platform
Ce projet utilise le framework d'ingénierie partagé `engineering-standards`, installé sous `engineering-framework/`
(version : `engineering-framework/project/framework.lock`). Lire `engineering-framework/CLAUDE.md` (mission,
vérification, compte rendu, autorité) avant tout travail non trivial sur le backend ou le frontend.

Skills (`.claude/skills/`) :
- implémentation : `spring-boot-baseline`, `angular-baseline` ;
- revue indépendante, sans modification du code ni auto-approbation : `code-review`, `security-audit`,
  `architecture-review`, `performance-audit`, `testing-audit`, `ai-code-challenge`, `full-audit`,
  `project-assessment`, `release-readiness` ;
- correction d'un finding explicitement sélectionné : `remediate-findings`.

Moteur de contrôle : `python3 engineering-framework/tools/engstd.py --help` (Python 3.9 ou plus récent, PyYAML).
Ce bloc est géré par l'installateur : il est remplacé à chaque installation, le reste de ce fichier n'est pas modifié.
<!-- engineering-framework:end -->
