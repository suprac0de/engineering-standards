---
paths:
  - "**/*.java"
  - "**/pom.xml"
  - "**/build.gradle*"
  - "**/application*.{yml,yaml,properties}"
---

# Code Java et Spring Boot

Rule du framework `engineering-standards`, chargée pour les sources Java, le build et la configuration Spring.

- Écrire ou modifier ce code avec la skill `spring-boot-baseline` : elle charge les guides du pack
  `java/spring-boot` utiles à la tâche.
- Garder les versions de Java et de Spring Boot déclarées par le build ; aucune montée de version ni nouvelle
  dépendance sans demande ou justification (`MNT-DEPS-001`).
- Frontières transactionnelles dans la couche application (`SPRING-TX-001`) ; DTO distincts des entités exposées.
- Un seul modèle d'erreur, sans trace de pile exposée (`SPRING-ERR-001`).
- Aucun secret dans `application*.yml` ou `.properties` (`SEC-SECRET-001`) ; pools et délais bornés
  (`SPRING-OPS-001`).
- Montants en `BigDecimal` (`SPRING-MONEY-001`).
- Vérifier avec les vraies commandes du build (Maven ou Gradle) et en rapporter le résultat.
