---
name: remediate-findings
description: Corriger des findings d'audit explicitement sélectionnés (remediate, fix findings) en respectant le périmètre, en ajoutant des tests de non-régression et en prouvant la correction.
---

# Correction de findings d'audit

Seul skill du framework qui modifie le code à la suite d'un audit, et uniquement pour les findings que l'utilisateur
a explicitement désignés (identifiant, fichier `findings.yml` ou rapport d'audit).

1. Lire le finding (rapport `report.json`/`report.md` ou `findings.yml`), le contrôle cité
   (`python3 engineering-framework/tools/engstd.py controls --explain`) et confirmer le périmètre et les critères
   d'acceptation. Un finding de confiance `low` est une hypothèse : la confirmer avant de corriger.
2. Reproduire le problème de façon sûre quand c'est possible, idéalement par un test qui échoue.
3. Exposer la correction minimale prévue avant tout changement large ou risqué ; demander avant une migration
   destructive, une suppression de données ou une modification incompatible.
4. Corriger sans affaiblir de contrôle de sécurité, sans supprimer ni désactiver de test, sans élargir le périmètre.
5. Ajouter des tests de non-régression couvrant le scénario d'échec et les cas limites voisins (`TST-REG-001`).
6. Exécuter les tests ciblés, puis les vérifications plus larges (`… gate --only <checks concernés>`, puis `… gate`).
7. Relire le diff final : aucun changement sans rapport avec le finding.
8. Mettre à jour le finding dans le fichier de findings : statut, preuves, commandes exécutées, risque résiduel,
   `updated_at`.
9. Statut `FIXED` uniquement après vérification réussie ; sinon laisser `OPEN` et dire ce qui reste. Ne jamais passer
   un finding en `ACCEPTED` (cela exige une exception approuvée par un humain) ni en `FALSE_POSITIVE` sans
   justification vérifiable dans `status_justification`.
10. La correction n'est pas auto-approuvée : recommander une nouvelle revue (`code-review`, `security-audit` pour un
    finding de sécurité), dans une nouvelle conversation.
11. Donner un texte prêt à coller dans la pull request : findings corrigés, encore ouverts, et décisions prises par
    l'utilisateur. Le fichier de findings est ignoré par Git par défaut.

Rédiger la mise à jour et la synthèse dans `project.reporting_language` du profil s'il est renseigné (pas
`REPLACE_ME`), sinon en français.
