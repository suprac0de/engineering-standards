# Évaluation globale du projet

Règles communes et commandes : [README.md](README.md). Commande dédiée : `engstd assess` (tous les contrôles
applicables, avec score de maturité).

L'évaluation donne une **image de l'état du projet** et une trajectoire d'amélioration. Le score de maturité est un
outil de pilotage interne : il **n'est ni une certification, ni une attestation de conformité** et ne doit pas être
présenté comme tel.

## Déroulé
1. **Profil** : `engstd profile check`. Les champs `REPLACE_ME` sont listés comme hypothèses ; une information
   inconnue retient le contrôle et rend le risque plus élevé, jamais plus faible.
2. **Détection et risque** : `engstd detect` (technologies, versions supportées, CI, niveau de risque et ses facteurs).
3. **Preuves automatisées** : `engstd gate`.
4. **Examen manuel par domaine**, en suivant les procédures dédiées sur un échantillon représentatif :
   sécurité, architecture, tests, performance, puis code-quality, fiabilité, observabilité, documentation,
   maintenabilité. Chaque échantillon est décrit dans `--scope` (modules lus, endpoints, fichiers).
5. **Rapport** : `engstd assess --evaluations … --findings … --gate-result … --scope "…"`.

## Lire le score de maturité
- Un score global et un score par domaine, sur 100, calculés sur tous les contrôles applicables pondérés par leur
  sévérité : un contrôle `NOT_RUN` compte pour zéro, une preuve faible réduit le crédit d'un contrôle réussi.
- Couverture minimale : si moins de 60 % du poids des contrôles (pondéré par la sévérité) a été évalué, le domaine
  est « preuves insuffisantes », sans niveau.
- Plafonds : un contrôle critique en échec ou non vérifié, ou un contrôle élevé en échec, plafonne le domaine et le
  score global quel que soit le nombre de contrôles réussis (barème dans `core/maturity/maturity-model.yml`).
- Le score évolue avec les preuves : un même projet mieux documenté peut obtenir un meilleur score sans avoir changé ;
  le rapport l'indique dans ses limites.

## Recommandations
Classer les actions par risque réduit et par effort, en citant les contrôles concernés ; distinguer les preuves à
produire (contrôle `NOT_RUN`) des écarts à corriger (contrôle `FAIL`).
