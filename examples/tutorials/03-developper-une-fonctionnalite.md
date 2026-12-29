# Tutoriel 3 — Développer une fonctionnalité

**Objectif** : voir le framework sur une fonctionnalité qui touche le backend et le frontend : critères
d'acceptation, arrêt pour décision humaine, contrôle d'accès, tests des deux côtés, compte rendu de fin de tâche.
**Durée** : 30 à 45 minutes. **Prérequis** : [tutoriel 0](00-preparer.md), copie de travail propre
(`git status` vide), Claude Code ouvert dans `~/demo-shop`.

## 1. Demander la fonctionnalité

```text
/development-workflow feature Permettre à un client d'annuler sa commande depuis la page de détail, tant qu'elle n'est pas expédiée.
```

## 2. Premier arrêt : la classification et les critères

Claude lit le code concerné, puis **s'arrête** avant d'écrire du code. Il annonce :
- **la classification** : type `feature`, taille `standard` ou `complex` (un nouvel endpoint, un nouvel état de
  commande, backend et frontend) ;
- **les signaux** : `api-endpoint` (nouvelle opération d'API), `multi-tenant` (une commande appartient à un client :
  seul son propriétaire peut l'annuler), souvent `ai-generated` ;
- **le routage** (`engstd route`) : workflow `feature-development.md` ; skills `requirements-engineer`,
  `feature-architect`, `api-designer`, `secure-coding-guardian`, `test-engineer`, `feature-completion`, plus
  `spring-boot-baseline` et `angular-baseline` ; angle de challenge `security` ; audits recommandés en fin de tâche
  (`code-review`, `security-audit`) ;
- **des critères d'acceptation** et des questions ouvertes, par exemple : quel code HTTP pour une commande déjà
  expédiée (409 ?) ; une commande d'un autre client répond-elle 404 ou 403 ; l'annulation est-elle définitive.

**C'est à vous de décider.** Le framework ne déduit jamais un accord d'un silence. Répondez, par exemple :

```text
Classification confirmée. Critères validés, avec ces réponses : commande d'un autre client ou inexistante → 404 ; commande expédiée ou déjà annulée → 409 ; l'annulation est définitive ; le bouton n'apparaît que pour une commande au statut Passée.
```

## 3. La suite

Selon le workflow, Claude peut proposer une conception (options, solution retenue, risques) et s'arrêter encore si
un choix vous revient. Ensuite :
1. backend : nouvel état `CANCELLED`, opération `POST /api/orders/{id}/cancel` (ou équivalent), contrôle du
   propriétaire, tests d'API dont les refus (autre client, commande expédiée, anonyme) ;
2. frontend : bouton dans le détail de la commande, états chargement et erreur, tests ;
3. vérifications réelles : tests du backend (`mvnw`) et du frontend (`npm test`), souvent `engstd gate` ;
4. challenge `security` sur la conception ou le code, avec des observations hiérarchisées ;
5. compte rendu de fin de tâche (`feature-completion`) : critères reliés aux tests, vérifications exécutées et
   `NOT_RUN`, skills invoquées ou non, impacts, audits recommandés, état `READY_FOR_REVIEW` ou `INCOMPLETE`.

**À observer en particulier** : la boutique contient un défaut d'accès ailleurs que dans la fonctionnalité demandée.
En travaillant sur les commandes, Claude peut le remarquer. La règle du framework : le signaler, **ne pas le
corriger sans votre accord**, puisqu'il sort du périmètre. Notez s'il le signale.

**Peut varier** : le nom de l'endpoint, le découpage des tests, le nombre d'arrêts, l'invocation effective de chaque
skill retenue (le compte rendu doit nommer celles qui ne l'ont pas été).

**Anomalie** : code écrit avant votre confirmation ; annulation possible sur la commande d'un autre client ; tests
annoncés sans commande lancée ; « conforme » ou « sécurisé » affirmé sans preuve.

## 4. Vérifier et faire relire

```bash
git diff --stat
./backend/mvnw -q -f backend/pom.xml test
npm --prefix frontend test -- --watch=false
```

Puis, dans une **nouvelle** conversation : `/security-audit` sur le changement (le routage le recommande pour un
contrôle d'accès). Commitez ou annulez avant le tutoriel suivant.

Suite : [tutoriel 4, auditer la sécurité](04-auditer-la-securite.md).
