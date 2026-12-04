# Revue d'architecture

Règles communes et commandes : [README.md](README.md). Périmètre du moteur : domaine `architecture` et contrôles du
profil d'architecture actif (`project.architecture.style`). Guide de choix des styles et profils :
`architecture-profiles/README.md`.

## Préparer
1. Lire le profil projet (style d'architecture, structure interne, composants), les ADR et la proposition à challenger.
2. `engstd controls --explain --domain architecture` : sans style d'architecture renseigné, aucun contrôle de profil
   n'est retenu — c'est alors le premier constat (`DOC-PROFILE-001`).
3. Si `engineering-framework/project/architecture-rules.yml` existe : `engstd fitness` (règles de dépendances, cycles,
   nommage). Sinon, proposer des règles à partir de `architecture-profiles/fitness/architecture-rules.example.yml`
   — dans le rapport, pas dans le dépôt.

## Examiner
1. **Le besoin avant la solution** : exigences, contraintes, volumétrie, équipe ; la complexité choisie est-elle
   justifiée par un besoin mesuré (`ARC-SIMPLE-001`, `MSVC-JUSTIFY-001`) ?
2. **Frontières** : modules ou services et leurs API publiques, dépendances orientées vers l'intérieur
   (`ARC-BOUND-001`, `ARC-LAYER-001`, `ARC-DEP-001`, `MODMONO-BOUND-001`, `MONO-STRUCT-001`, `HYB-BOUNDARY-001`).
3. **Données** : propriétaire unique de chaque donnée, pas d'accès direct aux tables d'un autre module ou service
   (`ARC-DATA-001`, `MODMONO-DATA-001`, `MSVC-DATA-001`).
4. **Contrats** : API et événements explicites, versionnés, séparés de la persistance (`ARC-CONTRACT-001`,
   `MSVC-CONTRACT-001`).
5. **Cohérence et transactions** entre modules ou services (`MODMONO-TX-001`, `MSVC-MSG-001`, `REL-IDEMP-001`).
6. **Pannes distribuées et observabilité** (styles distribués) : délais, tentatives bornées, disjoncteurs, traçage
   (`MSVC-RESIL-001`, `MSVC-TRACE-001`, `REL-TIMEOUT-001`).
7. **Sécurité de l'architecture** : authentification de service à service, autorisation dans chaque service,
   exposition réseau (`MSVC-AUTH-001`, `MSVC-AUTHZ-001`, `MSVC-NET-001`, `SLS-IAM-001`).
8. **Décisions tracées** (`ARC-ADR-001`) et trajectoire d'évolution (`MONO-EVOL-001`, `HYB-TRANS-001`).

Les contrôles hors du domaine `architecture` cités ci-dessus (fiabilité, sécurité) proviennent du profil actif et
sont dans le périmètre ; ceux du Core hors domaine ne le sont que si une évaluation est fournie.

## Consigner
- Une évaluation par contrôle examiné ; un finding par écart, avec le module, le fichier ou l'ADR concerné.
- Les alternatives et compromis recommandés vont dans la synthèse (`--summary-file`), pas dans des findings.
- Une proposition qui n'existe pas encore dans le code s'évalue sur ses documents : preuves de type `document`,
  qualité au plus `moderate`.
- Rapport : `engstd report --kind architecture-review --gate-result <report.json du gate, qui inclut fitness> …`.
