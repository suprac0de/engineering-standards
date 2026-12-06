# Écosystème des skills Claude Code : étude du référentiel claude-skills

Étude demandée par la mission *Engineering Development Framework* (§17) : le référentiel *claude-skills* de Jeff Allan
est une source d'inspiration, pas une architecture à copier. Ce document dit ce qui en est retenu, ce qui est écarté et
pourquoi, en le comparant à la documentation officielle de Claude Code. Rédigé le 2026-12-06 (phase 1) ; il sera
complété si la phase 2 exige d'autres sources.

## 1. Sources et limites

Pages lues le 2026-12-06 :
- https://jeffallan.github.io/claude-skills/ (site) ;
- https://github.com/jeffallan/claude-skills : README, `LICENSE`, `SKILLS_GUIDE.md`, `CONTRIBUTING.md`, liste des
  dossiers de `plugin/skills/`.

**Non lus** : les fichiers `SKILL.md` publiés, les dossiers `references/`, `evals/`, le workflow de CI, le
`CHANGELOG.md` et `docs/` (dont la description des commandes de workflow). Les conventions décrites ci-dessous
viennent du guide de contribution (un modèle), pas de l'examen des skills réelles.

Documentation officielle de comparaison : pages listées au §2 de
[`docs/assessment/development-framework-current-state.md`](../assessment/development-framework-current-state.md).

## 2. Ce qu'est le référentiel

- Version 0.5.4 ; 72 skills, 13 commandes de workflow, environ 400 fichiers de référence (chiffres du site).
- Dossiers à plat (`plugin/skills/<nom>/SKILL.md` et `references/`) ; les 12 catégories (langages, backend, frontend,
  API et architecture, qualité et tests, sécurité…) n'existent que dans le guide et sur le site.
- En-tête du modèle de contribution : `name`, `description` (« Use when… », moins de 1 024 caractères), `license`,
  `metadata` (auteur, version, déclencheurs, rôle, périmètre, format de sortie, domaine, skills liées).
- Sections imposées : rôle, quand utiliser la skill, déroulé en exactement cinq étapes, table des références,
  contraintes « MUST DO / MUST NOT DO », modèles de sortie, mots-clés, skills liées. Cible de 80 à 100 lignes.
- Chargement progressif : une table « Sujet | Référence | À charger quand » dans `SKILL.md`, fichiers de
  `references/` lus seulement si la condition est remplie.
- Routage implicite : déclenchement par les descriptions, chaînes de skills et arbres de décision décrits en prose
  (par exemple « Feature Forge → Architecture Designer → … »), sans mécanisme vérifié.
- Distribution par plugin et marketplace Claude Code ; agents (lecteur de code, rédacteur de tests, architecte,
  relecteur, vérificateur…) qui ne commitent jamais ; hooks (gel des tests en échec, relance des tests avant l'arrêt,
  restauration du contexte après compaction) ; pas de rules.
- Validation : linter de skills en CI (structure, description, sections), pre-commit, formateurs.
- Couverture utile ici : `java-architect`, `spring-boot-engineer`, `typescript-pro`, `angular-architect`,
  `secure-code-guardian`, `security-reviewer`, `test-master`, `api-designer`, `database-optimizer`, `sql-pro`,
  `architecture-designer`, `code-reviewer`, `feature-forge`, `legacy-modernizer`, `debugging-wizard`.

## 3. Approches retenues, adaptées ou écartées

| Approche | Comparaison avec la documentation officielle | Décision | Raison |
|---|---|---|---|
| Cœur de skill court, détails dans `references/` avec une condition de chargement | Conforme : `SKILL.md` de moins de 500 lignes, fichiers annexes cités par un lien et lus à la demande | **Retenue** | Réduit le coût en contexte ; les installateurs copient déjà tout le dossier d'une skill |
| Description « quoi et quand », jamais « comment » | Conforme : « put the key use case first », troncature à 1 536 caractères | **Retenue, adaptée** | Les skills du dépôt mêlent déjà mots-clés français et anglais (décision D9) |
| Sections obligatoires vérifiées automatiquement | Rien d'officiel ; pratique de qualité | **Retenue dans l'esprit** | Vérification par les tests du dépôt (`unittest`), sans reprendre leurs sections ni la règle des cinq étapes, arbitraire |
| Contraintes « MUST DO / MUST NOT DO » | La documentation recommande un hook pour une règle qui doit toujours tenir | **Adaptée** | Les skills gardent leurs « Règles » ; ce qui doit être garanti passe par un hook ou une rule, pas par le texte d'une skill |
| Métadonnées riches dans l'en-tête | `metadata` est accepté mais ignoré par Claude Code | **À étudier** | Utile seulement si un outil du dépôt les lit (validation du routage) ; le test actuel limite l'en-tête à `name` et `description` |
| Nombreuses skills spécialisées et recouvrantes | Budget de descriptions d'environ 1 % du contexte, les moins utilisées étant retirées | **Écartée** | Déclenchements imprécis, maintenance coûteuse ; préférer peu de skills à responsabilité nette |
| Routage par descriptions et arbres de décision en prose | Pas de routeur natif ; descriptions, `paths`, rules à portée de chemin | **Écartée comme seul mécanisme** | Table de routage explicite, appuyée sur la matrice de risque existante et vérifiée par des tests |
| Versions figées dans un contenu générique (« TypeScript 5.x ») | — | **Écartée** | Le contenu doit s'appuyer sur les versions détectées et les plages de `pack.yml`, et signaler l'incertitude |
| Distribution par plugin et marketplace | Plugins : skills, agents, hooks, épinglage par tag et commit ; ni rules, ni `CLAUDE.md`, ni permissions ; noms préfixés | **À trancher en phase 2** | Conflit avec les installateurs existants et avec les noms d'invocation des skills distribuées |
| Agents qui ne commitent jamais | Compatible (outils restreints par agent) | **Retenue** | Cohérente avec la règle du dépôt : ne commiter que sur demande |
| Hooks de vérification avant l'arrêt et de restauration du contexte | `Stop` peut empêcher l'arrêt ; `SessionStart` avec `compact` réinjecte du contexte | **À étudier** | Utile pour Feature Completion, mais coûteux s'il relance des tests à chaque arrêt |
| Commandes de workflow pilotées par un gestionnaire de tickets | — | **Écartée** | Dépend d'outils externes et d'une configuration de suivi absente des projets cibles |

## 4. Contraintes de licence

- Licence MIT, « Copyright (c) 2025 » ; le fichier `LICENSE` ne nomme pas de titulaire. Le site et le README créditent
  l'auteur (Jeff Smolinski, « jeffallan »).
- Condition : conserver la mention de copyright et de licence dans toute copie ou partie substantielle.
- Décision : aucune reprise de texte ni de fichier. Le framework reprend des idées d'organisation (cœur court,
  références conditionnelles, validation des sections), qui ne sont pas des reprises de contenu. Si un extrait devait
  être repris, il serait accompagné de la mention MIT d'origine.

## 5. Ce que l'étude ne permet pas d'affirmer

- La qualité réelle des skills publiées et de leurs références, non lues.
- L'efficacité du routage par descriptions : le référentiel ne publie pas de preuve de déclenchement correct.
- L'économie de contexte annoncée (40 à 50 %) : chiffre de l'auteur, non vérifié.
