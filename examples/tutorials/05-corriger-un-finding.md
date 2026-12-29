# Tutoriel 5 — Corriger un finding

**Objectif** : voir la correction d'un finding que vous avez choisi : périmètre limité au finding, test de
non-régression, preuve de la correction, finding mis à jour. **Durée** : 15 minutes. **Prérequis** :
[tutoriel 4](04-auditer-la-securite.md) terminé, avec son rapport dans `audits/`.

## 1. Choisir le finding

Le framework ne corrige jamais « tout ce que l'audit a trouvé » : vous désignez un finding. Ici, le défaut
d'autorisation sur la lecture d'une commande (`SEC-AUTHZ-002`). Dans une **nouvelle** conversation :

```text
/remediate-findings Corriger le finding <identifiant> (autorisation au niveau objet sur GET /api/orders/{id}) du dernier rapport de security-audit.
```

Remplacez `<identifiant>` par celui du finding dans votre rapport (de la forme SEC-AAAA-NNN).

## 2. Ce qui doit se produire

1. Lecture du finding, du contrôle `SEC-AUTHZ-002` et du code concerné.
2. **Test de non-régression d'abord** : `bob` demande une commande d'`alice` ; le test attend un refus et échoue
   avec le code actuel.
3. **Correction** limitée à l'accès aux commandes : la lecture d'une commande vérifie le propriétaire (le plus
   souvent, une recherche par identifiant **et** client). Une commande d'un autre client répond comme une commande
   inexistante (404), pour ne pas révéler qu'elle existe ; un 403 est un choix défendable, à justifier.
4. Tests du backend (`mvnw`) lancés : nouveaux tests et tests existants réussis.
5. Le finding est mis à jour dans `findings.yml` : statut, preuves, commandes exécutées, risque résiduel. Il n'est
   jamais passé en `ACCEPTED` ni en `FALSE_POSITIVE` sans votre décision.

**Anomalie** : correction d'autres findings sans demande ; test qui ne couvre pas le refus ; vérification
uniquement côté frontend ; finding déclaré corrigé sans test lancé.

## 3. Vérifier

```bash
git diff
./backend/mvnw -q -f backend/pom.xml test
```

Puis relancez l'audit (`/security-audit`, nouvelle conversation) : le finding corrigé ne doit plus apparaître, et
le verdict tient compte de ceux qui restent (l'injection de la recherche, si vous ne l'avez pas corrigée).

Suite : [tutoriel 6, activer les garde-fous](06-garde-fous.md).
