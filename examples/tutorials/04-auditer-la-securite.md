# Tutoriel 4 — Auditer la sécurité

**Objectif** : voir un audit indépendant : procédure suivie, findings avec emplacement, preuve et sévérité, verdict
calculé par le moteur, aucun code modifié. **Durée** : 20 minutes. **Prérequis** : [tutoriel 0](00-preparer.md),
copie de travail revenue à l'état installé (`git status` vide, sans les changements des tutoriels 2 et 3), Claude
Code ouvert dans `~/demo-shop`, **dans une nouvelle conversation**.

## 1. Lancer l'audit du backend

```text
/security-audit Audit de sécurité du backend (backend/), avant une première mise en production.
```

L'audit lit la procédure du framework (`engineering-framework/core/audits/security-audit.md`), le profil et le code.
Il peut lancer `engstd` (contrôles applicables, rapport) : acceptez ces commandes après les avoir lues. Il n'écrit
que sous `audits/`.

## 2. Ce qui doit se produire

**Findings attendus** (les deux défauts volontaires du backend) :
- un défaut d'**autorisation au niveau objet** sur la lecture d'une commande : un client connecté lit la commande
  d'un autre en changeant l'identifiant dans l'URL (`SEC-AUTHZ-002`, sévérité haute ou critique) ;
- une **injection** dans la recherche de produits : le texte saisi est concaténé dans une requête (`SEC-INJ-001`,
  sévérité haute ou critique).

Chaque finding a un emplacement (fichier et ligne), une preuve (extrait de code, scénario d'exploitation), une
sévérité justifiée, le contrôle du catalogue concerné et une recommandation.

**Autres constats possibles**, légitimes : comptes et mot de passe de démonstration dans le code, absence de limite
de tentatives de connexion, H2 en mémoire, absence d'outils d'analyse (`NOT_RUN`). Ce sont des choix de la
démonstration, pas des défauts volontaires ; un bon audit les signale avec la sévérité qui convient au profil.

**Le verdict** est calculé par le moteur à partir des findings : avec un défaut critique ou haut ouvert, attendez
`NO_GO`. Le rapport est dans `audits/<date>-security-audit/` (`report.md`, `report.json`, `report.sarif`), les
findings dans `audits/inputs/<date>-security-audit/findings.yml`.

**Peut varier** : la sévérité exacte, le nombre de constats annexes, la formulation.

**Anomalie** : un des deux défauts manqué ; un finding sans emplacement ni preuve ; code ou tests modifiés ;
verdict `GO` avec un finding critique ouvert ; contrôle non examiné présenté comme `PASS`.

## 3. Lire le rapport

Ouvrez `audits/<date>-security-audit/report.md`. Notez l'identifiant du finding d'autorisation (de la forme
SEC-AAAA-NNN) : le tutoriel 5 le corrige.

## 4. Pour aller plus loin : le frontend

Dans une nouvelle conversation :

```text
/security-audit Audit de sécurité du frontend (frontend/).
```

Finding attendu : la description d'un produit est insérée dans la page en désactivant la protection d'Angular
(`NG-SEC-001`). Comparez ensuite avec [les solutions](solutions.md).

Suite : [tutoriel 5, corriger un finding](05-corriger-un-finding.md).
