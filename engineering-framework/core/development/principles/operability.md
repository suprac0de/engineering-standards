# Principes d'exploitabilité

Un changement doit pouvoir être exploité : diagnostiqué, configuré, surveillé et arrêté proprement. Ces principes
s'appliquent au code écrit pendant la tâche ; l'infrastructure d'observabilité du projet (outils, tableaux de bord) est
celle qui existe déjà.

## Observabilité
- **Objet** : comprendre le comportement en production à partir des journaux, métriques et traces : parcours
  critiques mesurés, erreurs visibles, corrélation des requêtes.
- **Quand l'appliquer** : nouveau parcours critique, nouvel appel à une dépendance externe, nouveau traitement
  asynchrone.
- **Quand s'en abstenir** : instrumenter chaque méthode ; ajouter un second outil d'observabilité à côté de celui du
  projet.
- **Risques d'une application mécanique** : volume et coût de télémétrie disproportionnés, métriques à forte
  cardinalité (identifiant utilisateur en étiquette), alertes sans action possible.
- **Contrôles liés** : `OBS-METRIC-001`, `OBS-LOG-001`, `MSVC-TRACE-001`.

## Journalisation
- **Objet** : journaux structurés, corrélés, au bon niveau, utiles au diagnostic, sans donnée sensible.
- **Quand l'appliquer** : erreurs, décisions de sécurité (refus d'accès, échecs d'authentification), étapes d'un
  traitement long ou asynchrone.
- **Quand s'en abstenir** : journaliser les données d'entrée complètes, les jetons, les mots de passe, les données
  personnelles ou financières ; journaliser puis relancer la même erreur à chaque couche.
- **Risques d'une application mécanique** : bruit qui masque l'utile, fuite de données, injection dans les journaux.
- **Contrôles liés** : `OBS-LOG-001`, `SEC-LOG-001`, `SEC-AUDIT-001`, `OBS-PROTECT-001`.

## Gestion des erreurs
- **Objet** : chaque erreur est traitée là où une décision est possible, sinon propagée ; un modèle d'erreur unique
  vers les clients ; échec sûr (refuser plutôt qu'accepter en cas de doute).
- **Quand l'appliquer** : toute frontière (API, appel externe, traitement de message) et tout `catch`.
- **Quand s'en abstenir** : capturer une erreur sans pouvoir la traiter « pour que ça ne plante pas ».
- **Risques d'une application mécanique** : erreurs silencieuses, codes de retour génériques, traces de pile exposées.
- **Contrôles liés** : `CQ-ERR-001`, `SEC-ERR-001`, `REL-FAIL-001`.

## Configuration
- **Objet** : configuration externalisée, validée au démarrage, secrets fournis par le mécanisme du projet, valeurs par
  défaut sûres.
- **Quand l'appliquer** : toute valeur qui change selon l'environnement (URL, délai, taille, drapeau).
- **Quand s'en abstenir** : rendre configurable une constante métier ou de sécurité qui ne doit pas varier.
- **Risques d'une application mécanique** : options non documentées, combinaisons non testées, valeur de développement
  active en production.
- **Contrôles liés** : `REL-CONF-001`, `SEC-CONF-001`, `SEC-SECRET-001`, `SEC-SECRET-002`, `DOC-OPS-001`.

## Résilience et ressources bornées
- **Objet** : délais, tentatives bornées, pagination, tailles maximales, pools dimensionnés ; dégradation maîtrisée
  quand une dépendance échoue ; arrêt gracieux.
- **Quand l'appliquer** : appel réseau, requête sur une collection qui grandit, file ou cache, traitement de fichiers.
- **Quand s'en abstenir** : ajouter des disjoncteurs et des files d'attente sur un appel local et fiable.
- **Risques d'une application mécanique** : tentatives qui amplifient une panne, délais incohérents entre appelant et
  appelé.
- **Contrôles liés** : `REL-TIMEOUT-001`, `PERF-RES-001`, `PERF-DB-001`, `REL-SHUTDOWN-001`, `REL-HEALTH-001`.

## Scalabilité
- **Objet** : supporter la charge attendue, issue d'un objectif mesurable, sans réécriture : traitements sans état,
  accès aux données bornés, travail long hors du chemin de requête.
- **Quand l'appliquer** : un objectif de charge ou de volume existe, ou un traitement est manifestement non borné.
- **Quand s'en abstenir** : optimiser pour une charge hypothétique sans objectif ni mesure.
- **Risques d'une application mécanique** : cache sans stratégie d'invalidation, asynchronisme qui casse la cohérence
  attendue par l'utilisateur.
- **Contrôles liés** : `PERF-SLO-001`, `PERF-MEASURE-001`, `PERF-LOAD-001`.
