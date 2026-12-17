# Angle — Architecture

Questionne la place de la solution dans l'architecture du projet. Règles communes et format des observations :
[README.md](README.md). Pour une décision structurante, recommander en fin de tâche l'audit `architecture-review`.

## Questions
1. **La solution respecte-t-elle l'architecture existante ?** Style du projet (`architecture.style` du profil), ADR
   approuvés, frontières de modules ou de services, règles d'architecture du projet.
2. **Introduit-elle une complexité inutile ?** Nouveau service, file de messages, cache, couche ou motif de
   conception sans besoin démontré par les exigences.
3. **Les responsabilités sont-elles bien séparées ?** Logique métier dans le domaine ou les cas d'usage, pas dans
   un contrôleur, une entité de persistance, un composant d'interface ou un filtre.
4. **Les dépendances sont-elles cohérentes ?** Sens des dépendances entre couches et modules, cycles, module qui lit
   ou écrit les données d'un autre, dépendance d'un module stable vers un détail d'implémentation.
5. **La solution est-elle évolutive ?** Contrats explicites et versionnés quand ils sont consommés par d'autres,
   couplage limité aux détails ; sans généralité spéculative pour des besoins non exprimés.
6. **Existe-t-il une solution plus simple ?** Comparer avec le plus petit changement qui satisfait les critères
   d'acceptation ; une option plus simple écartée doit l'être pour une raison écrite.
7. **La décision est-elle tracée ?** Une décision structurante sans ADR, ou contraire à un ADR, est une observation.

## Preuves à examiner
- La conception de la tâche (sortie de `feature-architect`) ou le diff.
- `project/project-profile.yml` (style, composants), les ADR concernés, le profil d'architecture du style
  (`architecture-profiles/<style>/`), `project/architecture-rules.yml` s'il existe.
- `engstd fitness` si Python est disponible : fitness functions du projet (non exécutées : `NOT_RUN`).
- Le code voisin : organisation des modules, sens des imports, contrats existants.

## Contrôles liés
| Question | Contrôles |
|---|---|
| 1, 4 | `ARC-BOUND-001`, `ARC-DEP-001`, `ARC-DATA-001`, et ceux du profil du projet (`MODMONO-BOUND-001`, `MSVC-DATA-001`…) |
| 2, 6 | `ARC-SIMPLE-001`, `MSVC-JUSTIFY-001` |
| 3 | `ARC-LAYER-001`, `ARC-DESIGN-001` |
| 5 | `ARC-CONTRACT-001`, `MSVC-CONTRACT-001` |
| 7 | `ARC-ADR-001` |

## Sévérité indicative
- `critical` : décision qui met en danger l'intégrité des données d'un autre module ou service (écriture directe dans
  sa base, transaction distribuée improvisée sur un flux critique).
- `high` : frontière de module ou couche imposée par un ADR contournée ; nouvelle dépendance cyclique ; nouveau
  service ou composant d'infrastructure structurant sans justification ni ADR.
- `medium` : responsabilité mal placée dans le périmètre du changement ; indirection ou abstraction sans besoin.
- `low` : organisation ou nommage incohérents avec les conventions du projet (`ARC-NAME-001`).

## Ne pas signaler
- Une préférence pour un autre style d'architecture que celui retenu par le projet : l'ADR prime.
- Une refonte de code non touché par la tâche : la signaler au plus comme dette, sans bloquer.
- Une évolution hypothétique que les exigences n'annoncent pas.
- Un motif « plus propre » sans conséquence identifiée pour la maintenance, la fiabilité ou la sécurité.
