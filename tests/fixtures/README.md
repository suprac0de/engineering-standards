# Projets de démonstration

Projets minimaux et fictifs utilisés par les tests (`tests/`). Ils ne sont jamais modifiés par les tests :
chaque test en copie un dans un dossier temporaire avant d'exécuter le moteur.

| Projet | Cas couvert |
|---|---|
| `java-spring-maven` | Spring Boot (Maven), profil format 2 complet, règles d'architecture avec une violation, CI GitHub Actions |
| `angular-app` | Angular + npm (lockfile), sans profil |
| `multi-stack` | backend Spring + frontend Angular (pnpm), Dockerfile, GitLab CI, profil au format 1.x |
| `unknown-stack` | aucune technologie reconnue |
| `multi-config` | `pom.xml` et `build.gradle` dans le même dossier |
| `planned-django` | technologie couverte par un pack planifié (détection seule) |
