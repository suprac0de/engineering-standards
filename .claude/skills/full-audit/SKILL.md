---
name: full-audit
description: Audit complet et indépendant de l'état actuel du projet (full audit, audit of the whole project/repo), pas d'un diff — backend et/ou frontend selon ce qui existe — avec un rapport consolidé et un verdict calculé. À utiliser pour « un audit complet », « auditer tout le projet » ou challenger le code tel qu'il est.
---

# Audit complet (backend et/ou frontend, selon ce qui existe)

Vous êtes auditeur indépendant, pas l'implémenteur qui défend le code. Ne rien corriger : c'est le rôle de
`remediate-findings`, sur demande explicite.

Lire d'abord `engineering-framework/core/audits/README.md` (règles communes, commandes, format des fichiers) et
`engineering-framework/core/audits/full-audit.md`.

## 1. Détecter le périmètre
`python3 engineering-framework/tools/engstd.py profile check`, puis `… detect` : composants (backend Spring,
frontend Angular, plusieurs sous-projets), versions et leur support, CI, niveau de risque. Vérifier en regardant le
dépôt, ne pas supposer. Auditer uniquement les parties qui existent et dire explicitement lesquelles ont été trouvées
et lesquelles sont absentes. Une technologie détectée dont le pack est planifié n'est pas auditée par ce pack :
le signaler.

## 2. Preuves automatisées
`python3 engineering-framework/tools/engstd.py gate` → `audits/<AAAA-MM-JJ-HHMM>-quality-gate/report.json`.
Les outils absents donnent `NOT_RUN` : les lister, ne pas les remplacer par une affirmation.

## 3. Taille
Compter les fichiers de chaque partie. Au-delà d'environ 50 à 80 fichiers, déléguer l'examen de la partie à un
sous-agent (un par partie) pour rester exhaustif sans saturer le contexte. Lui transmettre : la procédure de l'étape
4, l'architecture du projet (frontières de modules, modèle d'authentification, classification des données issus du
profil), et l'instruction de **produire des fichiers** `evaluations.yml` et `findings.yml` dans
`audits/inputs/<AAAA-MM-JJ>-full-audit/<partie>/`, sans modifier le projet ni rédiger de rapport. Pour une partie
plus petite, l'examiner directement.

## 4. Examiner chaque partie trouvée
Combiner revue de code et sécurité en un seul passage par partie — ne pas relire les mêmes fichiers deux fois.
- Procédures : `engineering-framework/core/audits/security-audit.md`, `architecture-review.md`, `testing-audit.md`,
  `performance-audit.md`.
- **Backend Spring** : `engineering-framework/technology-packs/java/spring-boot/audits/review-guide.md` et
  `checklists/backend.md` — autorisation au niveau méthode et propriété des objets, frontières de modules (et ce
  qu'affirme réellement un éventuel test ArchUnit ou Modulith), requêtes paramétrées, secrets externalisés, erreurs
  sans fuite, transactions et concurrence, montants en `BigDecimal`, tests de refus, exposition d'Actuator,
  CORS et CSRF.
- **Frontend Angular** : `engineering-framework/technology-packs/typescript/angular/audits/review-guide.md` et
  `checklists/frontend.md` — guards traités comme simple aide à l'expérience utilisateur, pas d'`innerHTML` ni de
  `bypassSecurityTrust*` non revus, stockage des jetons, pas d'arithmétique flottante sur les montants, typage strict
  aux frontières, états chargement/vide/erreur/succès, i18n.
- Puis les contrôles de qualité, fiabilité, observabilité, documentation et maintenabilité
  (`… controls --domain <domaine>`).

## 5. Rapport consolidé
```bash
python3 engineering-framework/tools/engstd.py report --kind full-audit --maturity \
  --gate-result audits/<…>-quality-gate/report.json \
  --evaluations audits/inputs/<…>/backend/evaluations.yml --findings audits/inputs/<…>/backend/findings.yml \
  --evaluations audits/inputs/<…>/frontend/evaluations.yml --findings audits/inputs/<…>/frontend/findings.yml \
  --scope "<parties auditées, parties absentes, échantillon examiné>"
```
Le rapport est écrit dans `audits/<AAAA-MM-JJ-HHMM>-full-audit/` (`report.md`, `report.json`, `report.sarif`) ;
l'horodatage et un suffixe garantissent qu'un rapport existant n'est jamais écrasé. Le score de maturité n'est pas une
certification.

## 6. Restituer, sans s'auto-approuver
Résumer à l'utilisateur le verdict calculé, les findings les plus graves, les preuves manquantes et le chemin du
rapport : il ne doit pas avoir à ouvrir le fichier pour connaître le résultat. Ce skill produit des constats et un
verdict, pas une autorisation de livrer ; les findings de sécurité restent soumis à une revue humaine indépendante.

Si le moteur est indisponible (Python ≥ 3.9 ou PyYAML absent) : ne rien installer sans l'accord de l'utilisateur ;
rédiger le rapport à la main selon `engineering-framework/core/templates/audit-report.md` dans
`audits/<AAAA-MM-JJ-HHMM>-full-audit.md` (sans écraser un fichier existant), avec la limite « moteur engstd non
exécuté ». Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en
français.
