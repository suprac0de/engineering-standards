---
name: development-workflow
description: Point d'entrée d'une tâche de développement (feature, bug fix, refactoring, API, migration, correctif de sécurité…) — classe la tâche par type, taille et signaux, en déduit workflow, skills, audits et contrôles (engstd route), puis suit le workflow.
argument-hint: "[type de tâche] <description de la tâche>"
---

# Workflow de développement

Point d'entrée d'une tâche de développement. Vous classez la tâche, vous annoncez la classification, vous en déduisez
ce qu'il faut solliciter, puis vous suivez le workflow. Vous ne vous déclarez jamais conforme : la tâche se termine
par un compte rendu et, selon le routage, par des audits menés par quelqu'un d'autre que l'auteur (`DSO-REVIEW-001`).

## 1. Classer
- **Type** : `feature`, `bug-fix`, `refactoring`, `legacy-modernization`, `api`, `database`, `security-fix`,
  `performance`, `technical-debt`, `review`, `completion`.
- **Taille** : `trivial`, `small`, `standard`, `complex` (définitions dans
  `engineering-framework/core/development/routing.yml`). Entre deux tailles, retenir la plus grande.
- **Signaux** : ce que touche le changement — `ui-text`, `frontend-feature`, `api-endpoint`, `authentication`,
  `multi-tenant`, `database-migration`, `file-transfer`, `payment`, `external-integration`, `infrastructure`,
  `new-service`, `ai-generated` (code produit ou fortement assisté par une IA, y compris par vous).
  `multi-tenant` couvre aussi la propriété des objets : des données propres à chaque client ou utilisateur (factures,
  commandes, dossiers), même avec un seul tenant. Le contrôle d'isolation entre tenants (`SEC-AUTHZ-003`) est écarté
  de lui-même quand le profil déclare `multi_tenant: false`.
- **Composants** touchés : `backend`, `frontend`…

Lire d'abord ce qu'il faut pour classer : la demande, `engineering-framework/project/project-profile.yml` et le code
concerné. Une information inconnue (`REPLACE_ME`) est traitée prudemment : signal retenu, hypothèse signalée.

## 2. Router
```bash
python3 engineering-framework/tools/engstd.py route --type <type> --size <taille> \
  --signal <signal1,signal2> --component <composant> --explain
```
`python` ou `py -3` selon le poste ; `route --list` affiche les valeurs possibles. La sortie donne la taille
effective (un type ou un signal peut la relever), le workflow, les skills, les skills technologiques, les angles de
challenge, les agents proposés, les audits recommandés, les contrôles à garder en vue et les points de décision
humaine, chacun avec sa raison.

Sans Python : lire `routing.yml` et appliquer la table à la main — taille effective = la plus grande entre la taille
estimée et les `min_size` du type et des signaux ; skills du type à cette taille, plus celles des signaux (celles
d'`optional_skills` à cette taille sont facultatives) ; angles
de challenge du type à cette taille et des signaux (aucun si la tâche est `trivial`) ; agents dont la `min_size` est
atteinte ; audits du type et des signaux ; contrôles des signaux. Le signaler dans l'annonce.

## 3. Annoncer
Présenter brièvement : classification et taille effective (et la raison d'un relèvement), workflow, skills retenues,
angles de challenge, audits recommandés en fin de tâche, points de décision humaine. Pour `standard` et `complex`, attendre que
l'utilisateur confirme ou corrige la classification avant d'implémenter.

## 4. Suivre le workflow
- `trivial` : pas de workflow. Lire le code touché, faire le plus petit changement, exécuter la vérification ciblée,
  rendre un compte rendu court (changement, vérification et résultat, `NOT_RUN`).
- Sinon : avant la première modification, lire le workflow désigné
  (`engineering-framework/core/development/workflows/`, règles communes dans
  `engineering-framework/core/development/workflows/README.md`) et exécuter, dans l'ordre, les étapes dont la taille
  est atteinte. Invoquer avec l'outil Skill chaque skill retenue au moment de son étape (`requirements-engineer`,
  `feature-architect`, `api-designer`, `database-engineer`, `secure-coding-guardian`, `test-engineer`,
  `documentation-engineer`) et la skill technologique du composant pour implémenter (`spring-boot-baseline`,
  `angular-baseline`). Une rule chargée d'elle-même ne remplace pas une skill à invoquer, sauf pour une skill que
  `engstd route` marque facultative à cette taille : la rule qu'il nomme en porte alors l'essentiel. À l'étape
  « Challenger », appliquer chaque angle retenu avec `engineering-challenge`.
- Agents proposés (facultatifs, s'ils sont installés sous `.claude/agents/engineering-framework/`) :
  `engineering-challenger` pour les angles d'une tâche `complex`, `verification-runner` pour une vérification longue.
  Leur donner tout le contexte (ils ne voient pas la conversation) ; vous seul modifiez les fichiers et consolidez.
- Pack planifié ou technologie inconnue : aucune skill technologique ; appliquer les guides du Core et le signaler.
- Reclasser si le travail révèle un nouveau signal ou une taille supérieure : relancer `route`, annoncer le changement.
- S'arrêter à chaque point de décision humaine ; ne jamais déduire un accord d'un silence.

## 5. Clore
À partir de `standard`, terminer par `feature-completion` ; pour `small`, compte rendu selon
`engineering-framework/core/templates/delivery-report.md` (rubriques sans objet : « aucun »). Le compte rendu
nomme les skills retenues invoquées et celles qui ne l'ont pas été, avec la raison. Lister les audits
recommandés (`code-review`, `security-audit`…) sans les mener vous-même sur votre propre changement.

## Exemples de classification
| Demande | Type, taille, signaux |
|---|---|
| « Corrige le libellé du bouton Valider » | `feature`, `trivial`, `ui-text` |
| « Le total est faux quand une remise s'applique » | `bug-fix`, `small` |
| « Ajoute un endpoint d'export des factures d'un client » | `api`, `standard`, `api-endpoint`, `multi-tenant` (chaque client ne voit que ses factures) |
| « Ajoute la connexion par SSO » | `feature`, `complex`, `authentication` |
| « Découpe le module de facturation » | `refactoring`, `complex` |
| « Relis ma branche » | `review` : la skill `code-review` directement |

## Règles
- Une étape exigée par la taille et non exécutée, ou une skill retenue non invoquée, est signalée avec sa raison ;
  une vérification non exécutée est `NOT_RUN`.
- Rester dans le périmètre ; un défaut repéré ailleurs est signalé, pas corrigé sans accord.
- Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en français.
