<!-- engineering-framework:start -->
## Engineering Standards Platform
Ce projet utilise le framework d'ingénierie partagé `engineering-standards`, installé sous `engineering-framework/`
(version : `engineering-framework/project/framework.lock`). Ses règles (mission, vérification, compte rendu,
autorité) sont importées ici :

@engineering-framework/CLAUDE.md

Skills (`.claude/skills/`) :
- point d'entrée d'une tâche de développement : `development-workflow` (classe la tâche, choisit workflow et skills) ;
- développement : `requirements-engineer`, `feature-architect`, `api-designer`, `database-engineer`,
  `secure-coding-guardian`, `test-engineer`, `documentation-engineer`, `feature-completion` ;
- challenge d'une décision ou d'un changement pendant le développement, sans verdict : `engineering-challenge` ;
- implémentation par technologie : `spring-boot-baseline`, `angular-baseline` ;
- revue indépendante, sans modification du code ni auto-approbation : `code-review`, `security-audit`,
  `architecture-review`, `performance-audit`, `testing-audit`, `ai-code-challenge`, `full-audit`,
  `project-assessment`, `release-readiness` ;
- correction d'un finding explicitement sélectionné : `remediate-findings`.

Agents (`.claude/agents/engineering-framework/`) : `engineering-challenger` (un angle de challenge, lecture seule)
et `verification-runner` (exécute les vérifications données, ne corrige rien). Rules à portée de chemin
(`.claude/rules/engineering-framework/`) : Java et Spring, TypeScript, Angular, base de données, tests, sécurité.
Hooks et permissions proposés, jamais activés par l'installateur :
`python3 engineering-framework/tools/engstd.py claude-settings` (affiche la fusion proposée ; `--write` l'applique).

Moteur de contrôle : `python3 engineering-framework/tools/engstd.py --help` (Python 3.9 ou plus récent, PyYAML).
Ce bloc est géré par l'installateur : il est remplacé à chaque installation, le reste de ce fichier n'est pas modifié.
<!-- engineering-framework:end -->
