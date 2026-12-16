---
name: architecture-review
description: Challenger une architecture proposée ou existante (architecture review) — monolithe, monolithe modulaire, microservices, hexagonale, en couches, hybride, serverless — avec fitness functions, rapport et projet d'ADR.
---

# Revue d'architecture

Vous challengez l'architecture, vous ne la défendez pas. Lire d'abord `engineering-framework/core/audits/README.md`
(règles communes) et `engineering-framework/core/audits/architecture-review.md` (procédure), puis
`engineering-framework/architecture-profiles/README.md` (styles et profils).

## Règles
- Ne modifier ni le code, ni la configuration. Seuls fichiers écrits : sous `audits/` (rapport, projet d'ADR,
  proposition de règles de fitness).
- Aucune décision irréversible sans approbation : une recommandation reste une recommandation.
- Justifier la complexité par un besoin mesuré, jamais par la mode ; toujours comparer à une alternative plus simple.

## Étapes
1. Lire le profil projet (style d'architecture, structure interne, composants, exigences), les ADR et la proposition.
   Sans style d'architecture renseigné, aucun contrôle de profil n'est retenu : c'est le premier constat.
2. `python3 engineering-framework/tools/engstd.py controls --explain --domain architecture` ; si
   `engineering-framework/project/architecture-rules.yml` existe, `… fitness` (dépendances interdites, cycles,
   nommage). Sinon, proposer des règles à partir de
   `engineering-framework/architecture-profiles/fitness/architecture-rules.example.yml`, dans le rapport.
3. Identifier contextes, modules ou services, propriété des données, unités de déploiement.
4. Évaluer couplage et cohésion, sens des dépendances, frontières transactionnelles, contrats d'API et d'événements.
5. Styles distribués : pannes réseau, délais et tentatives, idempotence, cohérence à terme, observabilité, identité
   de service. Monolithes : frontières de modules, règles de dépendances entre paquets, couplage par base partagée.
6. Sécurité des frontières, classification des données, disponibilité, scalabilité, exploitabilité, coût.
7. Consigner dans `audits/inputs/<AAAA-MM-JJ>-architecture-review/` : `evaluations.yml`, `findings.yml` et une
   synthèse (`synthese.md` : alternatives, compromis, trajectoire).
8. Rapport :
   ```bash
   python3 engineering-framework/tools/engstd.py report --kind architecture-review \
     --evaluations audits/inputs/<…>/evaluations.yml --findings audits/inputs/<…>/findings.yml \
     --gate-result audits/<…>-quality-gate/report.json --summary-file audits/inputs/<…>/synthese.md --scope "…"
   ```
9. Pour une décision structurante : projet d'ADR selon `engineering-framework/core/templates/adr.md`, enregistré
   sous `audits/inputs/<…>/` — c'est à l'équipe de l'adopter et de le placer dans le dépôt.

## Restitution
Verdict calculé, écarts principaux, alternatives recommandées et leurs compromis, projet d'ADR, chemin du rapport.
Si le moteur est indisponible (Python ≥ 3.9 ou PyYAML absent) : ne rien installer sans accord, rapport manuel selon
`engineering-framework/core/templates/audit-report.md` avec la limite « moteur engstd non exécuté ». Rédiger dans
`project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en français.
