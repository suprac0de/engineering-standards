# Packs technologiques

Un pack raffine les contrôles universels du Core pour une technologie et fournit les checks automatisés qui
produisent la preuve. Référence complète (structure, convention d'ajout, versionnage d'un pack) :
[`engineering-framework/technology-packs/README.md`](../../engineering-framework/technology-packs/README.md).

## État en 2.0

| Pack | Statut | Composant | Contrôles | Documentation |
|---|---|---|---|---|
| `java/spring-boot` | **implémenté** | backend | 13 `SPRING-*` | [README](../../engineering-framework/technology-packs/java/spring-boot/README.md), [guides de développement](../../engineering-framework/technology-packs/java/spring-boot/development/README.md) |
| `typescript/angular` | **implémenté** | frontend | 11 `NG-*` | [README](../../engineering-framework/technology-packs/typescript/angular/README.md), [guides de développement](../../engineering-framework/technology-packs/typescript/angular/development/README.md) |
| `python/django` | planifié | backend | — | [README](../../engineering-framework/technology-packs/python/django/README.md) |
| `dart/flutter` | planifié | mobile | — | [README](../../engineering-framework/technology-packs/dart/flutter/README.md) |
| `typescript/react` | planifié | frontend | — | [README](../../engineering-framework/technology-packs/typescript/react/README.md) |
| `javascript/nodejs` | planifié | backend | — | [README](../../engineering-framework/technology-packs/javascript/nodejs/README.md) |

Un pack **planifié** est seulement détecté : le moteur signale le composant et indique que seuls les contrôles du Core
s'y appliquent. Aucune couverture propre à cette technologie n'est revendiquée, et le validateur refuse qu'un pack
planifié déclare des contrôles ou des checks `implemented`.

## Détection

`engstd detect` parcourt le projet en lecture seule, sur trois niveaux de dossiers, en ignorant les dossiers cachés,
générés ou de dépendances (`node_modules`, `target`, `build`, `dist`…), et applique les marqueurs déclarés dans chaque
`pack.yml` (`detection.markers` : fichier et contenu discriminant). Pour chaque composant détecté, il lit les versions
(`detection.versions`, expressions régulières sur les fichiers de build) et les compare aux plages supportées
(`technologies[].supported`) : une version hors plage est signalée, pas ignorée.

```bash
python3 engineering-framework/tools/engstd.py detect
python3 engineering-framework/tools/engstd.py detect --json
```

Le profil projet peut fixer la liste des packs (`stack.technology_packs`) ; par défaut (`auto`), ce sont les packs
détectés. À l'installation, `--packs` limite les packs copiés dans le projet ; le choix est enregistré dans le verrou.

Projets de démonstration utilisés par les tests : [`tests/fixtures/`](../../tests/fixtures/README.md) (Maven, Gradle,
Angular, multi-stack, Django planifié, pile inconnue, plusieurs fichiers de configuration).

## Limites communes

- Les versions sont lues par expressions régulières : une version héritée d'un BOM, d'un catalogue de versions Gradle
  ou d'un espace de travail npm peut ne pas être vue.
- Un check de build réussi signifie que la commande du projet a réussi avec sa propre configuration (règles, seuils) ;
  le pack ne juge pas cette configuration.
- Sans la chaîne de build (JDK, Node) sur le poste ou dans l'image de CI, les checks du pack sont `NOT_RUN`.

## Guides de développement

Les packs implémentés fournissent des guides de développement (`development/`) : Java, Spring Boot, Spring Security,
tests Spring et persistance pour `java/spring-boot` ; TypeScript, Angular, sécurité Angular et tests Angular pour
`typescript/angular`. Chacun commence par une section « Versions » (plages prises en charge, différences entre
versions majeures, conduite à tenir si la version est inconnue) et cite la documentation officielle consultée. Ils
sont chargés à la demande par `spring-boot-baseline` et `angular-baseline` et, pour leur partie, par les skills de
développement du Core. Les packs planifiés n'ont pas de guide.

## Ajouter une technologie

Trois niveaux, du plus léger au plus complet. Chacun est utilisable seul, à condition d'annoncer ce qui manque.

| Niveau | À fournir | Ce que le projet obtient |
|---|---|---|
| 1. Détection | `pack.yml` en `status: planned`, projet de démonstration, test de détection | composant et versions signalés, contrôles du Core |
| 2. Guides de développement | `development/` (un `README.md` qui sert de carte, puis un fichier par sujet) et une skill technologique ou un renvoi depuis une skill existante | aide à l'écriture du code |
| 3. Pack implémenté | contrôles, checks, documentation et tests | vérifications propres à la technologie |

Pour les guides de développement (niveau 2) :

1. Lire la documentation officielle des versions visées. Chaque guide commence par « Versions » et finit par
   « Sources », avec la date de consultation.
2. Expliquer comment satisfaire les contrôles existants dans cette technologie, sans définir d'exigence.
3. Déclarer les fichiers dans `documents` de `pack.yml`.
4. Créer la skill technologique sur le modèle de `spring-boot-baseline` et la déclarer : voir « Skills » dans
   [CONTRIBUTING.md](../../CONTRIBUTING.md#règles-du-dépôt).
5. Ajouter au besoin une rule à portée de chemin dans `.claude/rules/engineering-framework/`.

Le routage automatique vers la skill (`technologies` de `core/development/routing.yml`) exige un pack `implemented` :
le validateur refuse un pack planifié. Avant le niveau 3, la skill s'appelle donc par son nom.

## Ajouter un pack ou faire passer un pack planifié à « implémenté »

Suivre la convention de [`technology-packs/README.md`](../../engineering-framework/technology-packs/README.md#ajouter-un-pack--convention),
le [guide d'ajout de contrôle](../controls/adding-a-control.md), et la skill interne `/standards-maintenance`. Le
passage à `implemented` exige contrôles, checks, documentation, projet de démonstration et tests ; c'est une évolution
mineure du framework, signalée dans `CHANGELOG.md`.
