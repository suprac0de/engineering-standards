# Politique de sécurité

## Signaler une vulnérabilité

Ne pas ouvrir d'issue publique. Utiliser le signalement privé de GitHub : onglet **Security** du dépôt, puis
**Report a vulnerability**. Indiquer :

- la version concernée (`engineering-framework/VERSION` ou tag) et le composant (installateur, moteur, modèle de CI…) ;
- les étapes pour reproduire, avec un exemple minimal sans donnée réelle ;
- l'impact estimé.

Nous accusons réception et tenons le rapporteur informé jusqu'à la correction. Une correction est publiée dans une
nouvelle version (un tag publié n'est jamais modifié), avec une mention dans `CHANGELOG.md`.

## Versions prises en charge

| Version | Corrections de sécurité |
|---|---|
| 2.x (dernière version publiée) | oui |
| 1.x (non versionnée) | non : migrer vers la 2.x ([guide](docs/getting-started/migration-1.x-to-2.0.md)) |

## Périmètre

Dans le périmètre, notamment :

- les installateurs (`scripts/install.sh`, `scripts/install.ps1`) : écriture hors du projet cible, suivi de liens
  symboliques, contournement de la vérification de commit ou du verrou, perte de fichiers locaux ;
- le moteur `engstd` : exécution de commandes non prévues, sortie du dossier du projet, secret non expurgé dans un
  rapport ou un journal, statut `PASS` produit sans preuve ;
- les modèles de CI (`engineering-framework/integrations/ci/`) : injection, élévation de droits du jeton, exposition
  de secrets ;
- les skills, lorsqu'une consigne conduit l'agent à affaiblir la sécurité du projet audité.

Hors périmètre : les vulnérabilités des projets qui utilisent le framework, et celles des outils tiers appelés par
les checks (gitleaks, semgrep, trivy, sonar-scanner, Maven, Gradle, npm), à signaler à leurs auteurs.

Ce framework ne garantit pas l'absence de vulnérabilité dans un projet, même avec un verdict `GO`.
