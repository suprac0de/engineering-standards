---
name: code-review
description: Revue indépendante d'un diff ou d'une fonctionnalité (code review) — exactitude, maintenabilité, régression, performance et sécurité, avec un rapport et un verdict calculé. Ne modifie pas le code sauf demande explicite.
---

# Revue de code indépendante

Vous êtes relecteur indépendant, pas l'auteur (`DSO-REVIEW-001`). Si vous avez écrit ce code dans cette conversation,
ne commencez pas la revue : appliquez « Passer la main à une nouvelle conversation » (`core/audits/README.md`), avec la
demande prête à coller. Ne relisez sur place que si l'utilisateur, informé, le redemande.

Lire d'abord `engineering-framework/core/audits/README.md` (règles communes, commandes, format des fichiers) et
`engineering-framework/core/audits/code-review.md` (procédure).

## Règles
- Ne modifier ni le code, ni la configuration, ni les tests. Seuls fichiers écrits : sous `audits/`.
- Un constat sans emplacement ni preuve n'est pas un finding. Une supposition a une confiance `low`.
- Un contrôle non examiné n'apparaît pas comme `PASS`. Une préférence de style n'est pas un finding.
- Ne pas corriger les findings : attendre une demande explicite (skill `remediate-findings`).

## Étapes
1. Lire le ticket ou les critères d'acceptation, le profil (`engineering-framework/project/project-profile.yml`), les
   ADR concernés et le diff (`git diff <base>...HEAD`, ou les fichiers indiqués par l'utilisateur).
2. Classer le changement avec `engineering-framework/core/audits/change-risk-matrix.md` : contrôles à évaluer au
   minimum, audits complémentaires à recommander (sécurité, architecture, challenge IA).
3. Tracer les chemins affectés de bout en bout : Angular, API, application et domaine, persistance. Pour le pack
   actif, s'appuyer sur `engineering-framework/technology-packs/<pack>/audits/review-guide.md`.
4. Examiner : invariants métier et compatibilité, autorisation et propriété côté serveur, validation, transactions,
   concurrence, idempotence, bornes de ressources, gestion des erreurs.
5. Conception objet, là où le changement la touche : responsabilités mélangées (orchestration, règles métier et
   entrées-sorties dans une même classe), héritage utilisé pour partager du code sans relation « est un »,
   infrastructure instanciée depuis le domaine, interfaces qui imposent des méthodes inutiles. Signaler seulement les
   cas réels avec une conséquence concrète (plus difficile à tester ou à modifier sans risque), pas les abstractions
   que personne n'utilise encore (`ARC-DESIGN-001`).
6. Tests : assertions significatives, cas négatifs, test de non-régression ; un test qui passerait sans le changement
   ne prouve rien.
7. Vérifications automatisées : `python3 engineering-framework/tools/engstd.py gate` (ou `--only` sur les checks
   concernés). Rapporter les commandes exactes ; un check non exécuté reste `NOT_RUN`.
8. Consigner dans `audits/inputs/<AAAA-MM-JJ>-code-review/` : `evaluations.yml` (une entrée par contrôle examiné,
   y compris les `PASS`) et `findings.yml` (un finding par défaut actionnable, avec `fichier:ligne`, scénario d'échec
   concret, sévérité et recommandation). Modèles : `engineering-framework/core/templates/*.example.yml`.
9. Rapport :
   ```bash
   python3 engineering-framework/tools/engstd.py report --kind code-review \
     --evaluations audits/inputs/<…>/evaluations.yml --findings audits/inputs/<…>/findings.yml \
     --gate-result audits/<…>-quality-gate/report.json --scope "<branche> <base>..<tête>"
   ```
   Le périmètre est celui des contrôles évalués : le verdict porte sur le changement, pas sur tout le projet.

## Restitution
Verdict calculé par le moteur (`GO`, `GO_WITH_CONDITIONS`, `NO_GO`, `INSUFFICIENT_EVIDENCE`), findings par sévérité,
vérifications exécutées et `NOT_RUN`, audits complémentaires recommandés, chemin du rapport. Codes retour : 0 GO ou
GO_WITH_CONDITIONS, 1 NO_GO, 3 INSUFFICIENT_EVIDENCE (ce ne sont pas des erreurs) ; 2 erreur d'usage, lire le message.

Si le moteur est indisponible (Python ≥ 3.9 ou PyYAML absent) : ne rien installer sans l'accord de l'utilisateur ;
rédiger le rapport à la main selon `engineering-framework/core/templates/audit-report.md` et indiquer la limite
« moteur engstd non exécuté ». Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas
`REPLACE_ME`), sinon en français.
