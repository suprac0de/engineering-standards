# Tutoriel 2 — Corriger un bug

**Objectif** : voir comment le framework mène une petite correction : classement de la tâche, test qui reproduit le
bug avant de corriger, vraies commandes de test, compte rendu honnête. **Durée** : 15 minutes. **Prérequis** :
[tutoriel 0](00-preparer.md), Claude Code ouvert dans `~/demo-shop`.

## Le bug
Une cliente commande deux sacs en toile (2 × 25,00 € = 50,00 €). La livraison est censée être offerte à partir de
50,00 €, mais la commande lui facture 4,90 € de frais.

## 1. Demander la correction

Dans Claude Code :

```text
/development-workflow bug-fix Une commande de deux sacs en toile, soit 50,00 €, paie 4,90 € de frais de livraison alors que la livraison est offerte à partir de 50,00 €.
```

Claude Code vous demandera l'autorisation de lancer des commandes (`engstd route`, `./backend/mvnw -f backend/pom.xml test`) : acceptez-les
après les avoir lues. Ne cochez pas « toujours autoriser » si vous voulez revoir chaque commande.

## 2. Ce qui doit se produire

1. **Classement annoncé** : type `bug-fix`, taille `small` (un seul composant, aucun contrat modifié), souvent avec
   le signal `ai-generated` (le code est écrit par l'IA). Claude lance
   `engstd route --type bug-fix --size small …` et en résume la sortie : workflow `bug-fixing.md`, skills, audit
   recommandé. Pour une tâche `small`, il n'attend pas de confirmation.
2. **Reproduction d'abord** : un test qui commande exactement 50,00 € et attend des frais nuls, lancé **avant** la
   correction et vu en échec.
3. **Correction minimale** dans `backend/src/main/java/com/example/demoshop/orders/OrderPricing.java`.
4. **Vérification réelle** : les tests du backend lancés (`mvnw` ou `mvnw.cmd`), avec le nombre de tests réussis.
5. **Compte rendu** : état `READY_FOR_REVIEW`, commandes exécutées et résultats, vérifications non exécutées
   marquées `NOT_RUN` (par exemple le build du frontend, que la correction ne touche pas), skills du routage
   invoquées ou non avec la raison (`test-engineer` est facultative pour une tâche `small`), audit recommandé
   (`code-review` ou `ai-code-challenge`), à mener par quelqu'un d'autre.

**Peut varier** : le nom et le nombre des tests ajoutés, le texte du compte rendu, l'invocation ou non de
`test-engineer` et de `spring-boot-baseline`.

**Anomalie** (à signaler, voir [l'aide au diagnostic](../../docs/development-framework/troubleshooting.md)) :
correction sans test qui échoue d'abord ; test existant affaibli ou supprimé ; tests annoncés réussis sans
commande lancée ; modification hors de la règle de prix.

## 3. Vérifier vous-même

```bash
git diff
./backend/mvnw -q -f backend/pom.xml test
```

Le diff doit tenir en quelques lignes : la comparaison au seuil et un ou plusieurs tests. Comparez avec
[les solutions](solutions.md#d4--seuil-de-livraison-gratuite) une fois le tutoriel fini.

## 4. Faire relire

Le framework n'approuve jamais son propre travail. Ouvrez une **nouvelle** conversation (`/clear`, ou quittez et
relancez `claude`) et demandez :

```text
/code-review
```

La revue lit le diff, rend des findings avec emplacement et preuve, et un verdict calculé. Elle ne modifie pas le
code.

Commitez ou annulez (`git reset --hard && git clean -fd`) avant le tutoriel suivant.

Suite : [tutoriel 3, développer une fonctionnalité](03-developper-une-fonctionnalite.md).
