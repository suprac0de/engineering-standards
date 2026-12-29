# Boutique de démonstration

Application fictive qui accompagne les tutoriels du framework `engineering-standards`
(`examples/tutorials/` dans le dépôt du framework). **Démonstration seulement : ne jamais la déployer.** Elle
contient des défauts introduits volontairement, pour que les tutoriels de revue et de correction aient quelque chose
à trouver. Toutes les données sont fictives.

- `backend/` : API Spring Boot 4.2 (Java 17 ou plus récent, Maven Wrapper), base H2 en mémoire remplie par Flyway.
- `frontend/` : application Angular 22 (Node.js 22.22 ou plus récent dans la branche 22, ou 24.15 ou plus récent),
  tests avec Vitest.
- `engineering-framework/project/project-profile.yml` : profil du projet, déjà rempli (valeurs fictives).

## Lancer les tests

Depuis la racine de la boutique, une commande à la fois :

```bash
./backend/mvnw -f backend/pom.xml test          # Windows : .\backend\mvnw.cmd -f backend\pom.xml test
npm --prefix frontend ci
npm --prefix frontend test -- --watch=false
```

Le premier lancement télécharge Maven et les dépendances : quelques minutes. Tous les tests doivent réussir.

## Lancer l'application

Dans deux terminaux ouverts à la racine de la boutique :

```bash
./backend/mvnw -f backend/pom.xml spring-boot:run   # API sur http://localhost:8080
npm --prefix frontend start                         # http://localhost:4200
```

Ouvrir http://localhost:4200, puis « Connexion » : comptes `alice` et `bob`, mot de passe `demo`. Le serveur de
développement d'Angular transmet `/api`, `/login` et `/logout` au backend (`frontend/proxy.conf.json`) : le
navigateur ne voit qu'une origine.

## Fonctionnement
- Catalogue : `GET /api/products?q=texte`.
- Commandes : `GET /api/orders` (celles du client connecté), `GET /api/orders/{id}`, `POST /api/orders` (lignes et
  code promo facultatif `BIENVENUE10`, 10 % de remise).
- Prix : frais de livraison de 4,90 EUR, offerts à partir de 50,00 EUR après remise.
- Sécurité : session serveur et cookie après connexion par formulaire ; toute l'API exige d'être connecté ; jeton
  CSRF dans le cookie `XSRF-TOKEN`, renvoyé par Angular dans l'en-tête `X-XSRF-TOKEN`.
