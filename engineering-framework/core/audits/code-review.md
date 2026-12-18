# Revue de code indépendante d'un changement

Règles communes et commandes : [README.md](README.md). Périmètre du moteur : les contrôles pour lesquels une preuve
est fournie — la revue porte sur le changement, pas sur l'état global du projet.

## Préparer
1. Identifier le changement : ticket ou critères d'acceptation, branche, commit de base, diff (`git diff <base>...HEAD`).
2. Classer le changement avec [change-risk-matrix.md](change-risk-matrix.md) : il fixe les contrôles à examiner au
   minimum et les audits complémentaires (sécurité, architecture…).
3. Lire le profil projet, les ADR concernés et le code voisin du diff.

## Examiner
1. Tracer le chemin d'exécution complet : appelants, persistance, consommation côté frontend.
2. Invariants métier et compatibilité ascendante des contrats (`ARC-CONTRACT-001`, `DOC-API-001`). Pour un état
   définitif ou une action unique, parcourir les autres opérations sur le même objet : aucune ne doit le contourner.
3. Autorisation côté serveur, au niveau fonction et objet (`SEC-AUTHZ-001`, `SEC-AUTHZ-002`, `SEC-AUTHZ-004`).
4. Validation des entrées, gestion des erreurs, concurrence, transactions (`SEC-INPUT-001`, `CQ-ERR-001`,
   `REL-IDEMP-001`, `SPRING-TX-001` si le pack Spring est actif).
5. Performance et bornes de ressources (`PERF-DB-001`, `PERF-RES-001`).
6. Lisibilité, duplication, cohérence avec les conventions (`CQ-SIZE-001`, `CQ-DUP-001`, `MNT-CONSIST-001`,
   `ARC-DESIGN-001`).
7. Tests : couvrent-ils le cas nominal, les erreurs, les refus d'accès et la régression ? Échoueraient-ils sans le
   changement ? (`TST-NEG-001`, `TST-REG-001`, `TST-QUAL-001`, `TST-AUTHZ-001`).
8. Critères d'acceptation observables et reliés à une vérification (`TST-ACCEPT-001`) ; commits à objet unique,
   reformatage séparé du comportement (`MNT-COMMIT-001`).
9. Vérifications automatisées : `engstd gate` (ou les commandes du projet dans
   `engineering-framework/quality-gates/commands.md`). Un check non exécuté reste `NOT_RUN`.

## Consigner
- Une évaluation par contrôle examiné, y compris les `PASS`, avec la preuve dans le diff.
- Un finding par défaut **actionnable** ; une préférence de style n'est pas un finding (au plus une remarque dans la
  synthèse).
- Rapport : `engstd report --kind code-review --scope "<branche> <base>..<tête>" …`.

## Après correction
Relire les lignes modifiées par la correction et mettre à jour le statut des findings (`FIXED` uniquement avec la
preuve : test de non-régression qui passe, ligne corrigée).
