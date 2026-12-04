# Fitness functions d'architecture

Une fitness function est une règle d'architecture **exécutable** : elle échoue quand le code s'écarte de l'architecture décidée. Les contrôles `ARC-BOUND-001`, `ARC-DEP-001`, `ARC-LAYER-001`, `ARC-DATA-001`, `ARC-NAME-001` et les contrôles des profils (`MODMONO-BOUND-001`, `MONO-STRUCT-001`…) s'appuient sur elles comme preuve.

Trois moyens complémentaires, aucun n'est obligatoire :

| Moyen | Langages | Exécuté par | Contrôles couverts |
|---|---|---|---|
| `engstd fitness` + [`architecture-rules.example.yml`](architecture-rules.example.yml) | Java, TypeScript, JavaScript (imports statiques) | check `core.architecture.fitness` | ARC-BOUND/DEP/LAYER/DATA/NAME, contrôles de profil cités par `control` |
| ArchUnit / Spring Modulith | Java (bytecode) | les tests du projet (`java.maven.verify`, `java.gradle.build`) | idem, côté backend, avec une analyse plus fine (réflexion exclue) |
| dependency-cruiser | TypeScript, JavaScript | check `angular.depcruise` | ARC-BOUND-001, ARC-DEP-001 |

Chaque règle doit citer le contrôle qu'elle prouve : `control:` dans `architecture-rules.yml`, un commentaire dans les tests ArchUnit ou dans la configuration dependency-cruiser.

## 1. `engstd fitness` (sans dépendance externe)
1. Copier `architecture-rules.example.yml` vers `engineering-framework/project/architecture-rules.yml`.
2. Déclarer les modules réels (paquets Java ou dossiers) et les règles.
3. Exécuter `python3 engineering-framework/tools/engstd.py fitness` ; chaque violation devient un finding rattaché au contrôle de la règle, avec fichier et ligne de l'import.

Le check `core.architecture.fitness` est `NOT_RUN` tant que ce fichier n'existe pas.

## 2. ArchUnit (Java)
Dépendance de test `com.tngtech.archunit:archunit-junit5`. Exemple à adapter :

```java
import com.tngtech.archunit.core.importer.ImportOption;
import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;
import static com.tngtech.archunit.library.dependencies.SlicesRuleDefinition.slices;

@AnalyzeClasses(packages = "com.example.shop", importOptions = ImportOption.DoNotIncludeTests.class)
class ArchitectureTest {

    // ARC-DEP-001 : aucun cycle entre modules de premier niveau
    @ArchTest
    static final ArchRule no_cycles_between_modules =
            slices().matching("com.example.shop.(*)..").should().beFreeOfCycles();

    // MODMONO-BOUND-001 : l'intérieur du module orders est privé
    @ArchTest
    static final ArchRule orders_internal_is_private =
            noClasses().that().resideOutsideOfPackage("com.example.shop.orders..")
                    .should().dependOnClassesThat().resideInAPackage("com.example.shop.orders.internal..");

    // ARC-LAYER-001 : le domaine ne dépend ni du web ni de la persistance
    @ArchTest
    static final ArchRule domain_is_independent =
            noClasses().that().resideInAPackage("..domain..")
                    .should().dependOnClassesThat()
                    .resideInAnyPackage("..web..", "..persistence..", "org.springframework.web..");
}
```

Avec **Spring Modulith**, la vérification des modules (API publique, cycles) tient en un test :

```java
import org.junit.jupiter.api.Test;
import org.springframework.modulith.core.ApplicationModules;

class ModularityTest {
    @Test
    void verifiesModularStructure() {           // MODMONO-BOUND-001, ARC-DEP-001
        ApplicationModules.of(ShopApplication.class).verify();
    }
}
```

## 3. dependency-cruiser (TypeScript / Angular)
Fichier `.dependency-cruiser.cjs` à la racine du composant frontend ; le check `angular.depcruise` l'exécute s'il existe et si `node_modules` est installé.

```js
/** @type {import('dependency-cruiser').IConfiguration} */
module.exports = {
  forbidden: [
    { // ARC-DEP-001
      name: 'no-circular',
      severity: 'error',
      from: {},
      to: { circular: true },
    },
    { // ARC-LAYER-001
      name: 'core-does-not-import-features',
      severity: 'error',
      from: { path: '^src/app/core/' },
      to: { path: '^src/app/features/' },
    },
    { // ARC-BOUND-001 : une fonctionnalité n'importe pas l'intérieur d'une autre
      name: 'feature-internals-are-private',
      severity: 'error',
      from: { path: '^src/app/features/([^/]+)/' },
      to: { path: '^src/app/features/[^/]+/internal/', pathNot: '^src/app/features/$1/' },
    },
  ],
  options: {
    doNotFollow: { path: 'node_modules' },
    tsConfig: { fileName: 'tsconfig.json' },
  },
};
```

## Ce que ces outils ne prouvent pas
- Les dépendances par réflexion, injection par nom, configuration ou base de données partagée.
- La pertinence des frontières elles-mêmes : une règle juste sur un mauvais découpage reste un mauvais découpage (`ARC-SIMPLE-001`, revue d'architecture).
