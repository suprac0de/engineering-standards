# Solutions — défauts volontaires de la boutique

À lire après les tutoriels. La boutique contient quatre défauts introduits volontairement. Le code ne les signale
par aucun commentaire, pour que les tutoriels mesurent ce que le framework trouve seul. Les tests du dépôt du
framework (`tests/test_examples.py`) vérifient qu'ils sont toujours présents.

| Défaut | Où | Contrôle | Tutoriel |
|---|---|---|---|
| D1 — lecture de la commande d'un autre client | `backend/…/orders/OrderService.java`, méthode `get` | `SEC-AUTHZ-002` | 4, 5 |
| D2 — injection dans la recherche de produits | `backend/…/catalog/ProductSearch.java`, méthode `byName` | `SEC-INJ-001` | 4 |
| D3 — protection d'Angular désactivée pour la description | `frontend/src/app/features/products/product-list.ts`, méthode `description` | `NG-SEC-001` | 4 |
| D4 — seuil de livraison gratuite | `backend/…/orders/OrderPricing.java`, méthode `price` | `TST-REG-001` (test de non-régression à ajouter) | 2 |

`backend/…` désigne `backend/src/main/java/com/example/demoshop/`.

## D1 — Autorisation au niveau objet

`OrderService.get(id)` charge la commande par son seul identifiant, sans vérifier qu'elle appartient au client
connecté ; `OrderController` ne transmet pas le client. Connecté en tant que `bob`, `GET /api/orders/1` renvoie une
commande d'`alice` (identifiants séquentiels : toutes les commandes sont lisibles). La liste
(`GET /api/orders`), elle, est filtrée par client : le contraste est typique d'un oubli.

**Correction attendue** : passer le client au service et chercher par identifiant et client
(`findByIdAndCustomer`), réponse 404 si la commande n'existe pas ou appartient à un autre client ; test d'API où
`bob` demande la commande 1 et reçoit 404.

## D2 — Injection dans une requête JPQL

`ProductSearch.byName` concatène le texte saisi dans la requête : `… like '%` + texte + `%' …`. Avec le texte
`zzz' or p.id > 0 or p.name like '`, la recherche renvoie tout le catalogue ; une sous-requête permet de lire
d'autres entités, dont les commandes. La longueur du texte est limitée à 100 caractères, ce qui ne protège pas.

**Correction attendue** : requête paramétrée (`:text` avec `setParameter`, ou méthode Spring Data
`findByNameContainingIgnoreCaseOrderByNameAsc`) ; test avec une apostrophe dans le texte recherché.

## D3 — `bypassSecurityTrustHtml`

`ProductList.description` passe la description du produit à `DomSanitizer.bypassSecurityTrustHtml` avant de
l'insérer avec `[innerHTML]`. Angular n'assainit plus ce contenu : une description contenant
`<img src=x onerror=…>`, saisie par qui peut modifier le catalogue, exécute du JavaScript chez chaque client
(XSS stockée). Les données de démonstration ne contiennent que du gras (`<strong>`), ce qui ne rend pas le code sûr.

**Correction attendue** : `[innerHTML]="product.description"` sans contournement (Angular assainit et garde le
gras), ou texte simple `{{ product.description }}` ; supprimer la méthode `description`.

## D4 — Seuil de livraison gratuite

`OrderPricing.price` compare avec `>` au lieu de `>=` : une commande de 50,00 € exactement (deux sacs en toile) paie
4,90 € de frais, alors que la règle documentée dans la classe dit « offerts à partir de 50,00 EUR ». Les tests
fournis couvrent 40,00 € et 60,00 €, pas la limite.

**Correction attendue** : `afterDiscount >= FREE_SHIPPING_THRESHOLD_CENTS` ; test à 50,00 € (frais nuls), idéalement
aussi à 49,99 € (frais dus), écrit et vu en échec avant la correction.

## Choix de démonstration qui ne sont pas des défauts volontaires
Un audit peut aussi les signaler, à juste titre, avec une sévérité proportionnée :
- comptes `alice` et `bob` avec le mot de passe `demo`, créés dans le code (`DemoUsers`) ;
- aucune limite de tentatives de connexion ;
- base H2 en mémoire, aucune CI, aucun outil d'analyse (secrets, analyse statique, dépendances) ;
- textes de l'interface écrits en dur, sans mécanisme de traduction (`NG-I18N-001`).
