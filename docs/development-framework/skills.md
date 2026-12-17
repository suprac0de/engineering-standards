# Catalogue des skills

22 skills sont installées sous `.claude/skills/`. En général, vous n'en appelez qu'une, `development-workflow`, qui
sollicite les autres au bon moment. Chacune peut aussi être appelée seule, avec un périmètre : `/nom-de-la-skill
<objet>`.

## Développer

| Skill | L'appeler seule pour… | Ce qu'elle rend |
|---|---|---|
| `development-workflow` | commencer une tâche non triviale | classification annoncée, puis exécution du workflow |
| `requirements-engineer` | clarifier une demande floue | critères d'acceptation, cas limites, règles d'accès, questions ouvertes |
| `feature-architect` | comparer des solutions avant de coder | impacts, options, solution retenue, risques, stratégie de tests, ADR si la décision est structurante |
| `api-designer` | définir ou faire évoluer un contrat d'API | ressources, codes de statut, erreurs, autorisation par opération, pagination, compatibilité |
| `database-engineer` | préparer un changement de schéma | modèle, contraintes, index, migration compatible et réversible |
| `secure-coding-guardian` | écrire du code qui touche une frontière de confiance | pratiques de sécurité appliquées au code en cours |
| `test-engineer` | définir et écrire les tests d'un changement | cas nominaux, négatifs et limites, refus d'accès, non-régression |
| `documentation-engineer` | mettre à jour la documentation touchée | API, configuration, déploiement, ADR |
| `feature-completion` | vérifier qu'une tâche est finie | compte rendu, état, vérifications `NOT_RUN`, audits recommandés |

## Implémenter avec une technologie

| Skill | Couvre | Versions prises en charge |
|---|---|---|
| `spring-boot-baseline` | Java, Spring Boot, Spring Security, tests, persistance | [pack `java/spring-boot`](../../engineering-framework/technology-packs/java/spring-boot/development/README.md) |
| `angular-baseline` | TypeScript, Angular, sécurité, tests | [pack `typescript/angular`](../../engineering-framework/technology-packs/typescript/angular/development/README.md) |

Elles lisent les versions réelles du projet et ne chargent que les guides utiles à la tâche. Si une version est
inconnue ou hors plage, elles le signalent au lieu de supposer.

## Challenger

`/engineering-challenge <angle> <objet>` questionne une conception ou un diff, sans rien modifier et sans verdict. Par
exemple : `/engineering-challenge security le diff de ma branche`.

| Angle | Questionne |
|---|---|
| `architecture` | responsabilités, dépendances, complexité, existence d'une solution plus simple |
| `security` | surface d'attaque, permissions, validations, données sensibles, secrets |
| `design` | abstractions, duplication, couplage, lisibilité |
| `performance` | requêtes coûteuses, accès répétés, concurrence, mémoire |
| `tests` | comportements non testés, cas négatifs, assertions trop faibles |
| `technical-debt` | raccourcis, dépendances vieillissantes, incohérences |

## Auditer et corriger

| Skill | Usage |
|---|---|
| `code-review` | relire un changement avant de fusionner |
| `ai-code-challenge` | examiner du code largement écrit par une IA |
| `security-audit` | changement sensible, ou avant une mise en production |
| `architecture-review` | décision structurante |
| `performance-audit` | parcours critique ou montée en charge |
| `testing-audit` | doute sur la valeur des tests |
| `full-audit` | état complet du projet |
| `project-assessment` | risque, maturité et plan d'amélioration |
| `release-readiness` | mise en production d'un commit précis |
| `remediate-findings` | corriger des findings que vous avez sélectionnés |

Aide au choix et format des rapports : [guide des audits](../audits/README.md).

## Skills proches : laquelle choisir ?

| Hésitation | Choix |
|---|---|
| `feature-architect` ou `architecture-review` | la première **conçoit** une solution ; la seconde **évalue** une architecture et rend un verdict |
| `engineering-challenge` ou `code-review` | la première pendant le travail, par l'auteur s'il le souhaite ; la seconde après, par quelqu'un d'autre |
| `test-engineer` ou `testing-audit` | la première **écrit** les tests ; la seconde **juge** la stratégie de test |
| `secure-coding-guardian` ou `security-audit` | la première pendant l'écriture ; la seconde une fois le changement terminé |
| `feature-completion` ou `release-readiness` | la première clôt une **tâche** ; la seconde évalue une **version** à mettre en production |
