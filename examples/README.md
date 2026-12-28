# Essayer le framework sur une application de démonstration

Pour décider d'adopter le framework sans toucher à votre projet : une petite boutique fictive, Spring Boot et
Angular, et des tutoriels déjà écrits qui montrent le framework au travail sur des tâches courantes. Ce dossier
n'est jamais installé dans un projet.

| Dossier | Contenu |
|---|---|
| [`demo-shop/`](demo-shop/README.md) | boutique fictive : API Spring Boot 4.2 (Java 17), frontend Angular 22, profil du projet déjà rempli. Contient des défauts volontaires. **Ne jamais la déployer.** |
| [`tutorials/`](tutorials/) | tutoriels pas à pas, à suivre dans l'ordre |

## Tutoriels

| N° | Tutoriel | Ce que vous voyez | Claude Code | Durée |
|---|---|---|---|---|
| 0 | [Préparer la copie de travail](tutorials/00-preparer.md) | copier la boutique, installer le framework | non | 10 min |
| 1 | [Le moteur seul](tutorials/01-moteur.md) | détection, profil, contrôles applicables, quality gate | non | 10 min |
| 2 | [Corriger un bug](tutorials/02-corriger-un-bug.md) | classement de la tâche, test qui reproduit le bug, correction, compte rendu | oui | 15 min |
| 3 | [Développer une fonctionnalité](tutorials/03-developper-une-fonctionnalite.md) | critères d'acceptation, arrêt pour décision humaine, backend et frontend, tests | oui | 30 à 45 min |
| 4 | [Auditer la sécurité](tutorials/04-auditer-la-securite.md) | audit indépendant, findings avec preuves, verdict calculé | oui | 20 min |
| 5 | [Corriger un finding](tutorials/05-corriger-un-finding.md) | correction d'un finding choisi, test de non-régression, finding mis à jour | oui | 15 min |
| 6 | [Activer les garde-fous](tutorials/06-garde-fous.md) | hooks : confirmation avant une action risquée | oui | 10 min |

Les défauts volontaires et ce que les tutoriels doivent trouver sont décrits dans
[`tutorials/solutions.md`](tutorials/solutions.md). Ne le lisez qu'après les tutoriels 2, 4 et 5, sinon vous ne
jugerez plus ce que le framework trouve seul.

## Prérequis
- Git ; Python 3.9 ou plus récent avec PyYAML (le moteur `engstd`).
- Java 17 ou plus récent ; Maven n'est pas nécessaire (Maven Wrapper fourni).
- Node.js 22.22 ou plus récent dans la branche 22, ou 24.15 ou plus récent (exigence d'Angular 22), et npm.
- [Claude Code](https://code.claude.com/docs/en/overview) pour les tutoriels 2 à 6. Les sessions consomment le quota de votre
  abonnement ou des crédits d'API, selon votre compte.
- Un accès à Internet au premier lancement : Maven, les dépendances Java et les paquets npm sont téléchargés.

## Ce que les tutoriels montrent, et ce qu'ils ne montrent pas
- Ils montrent le comportement attendu : classer une tâche, s'arrêter quand une décision vous revient, écrire des
  tests qui échouent avant la correction, lancer les vraies commandes de vérification, rendre un compte rendu
  qui distingue ce qui a été vérifié de ce qui ne l'a pas été (`NOT_RUN`), recommander une revue indépendante.
- Le modèle n'est pas déterministe : le texte, l'ordre des étapes et le nombre de tests varient d'une session à
  l'autre. Chaque tutoriel dit ce qui doit se produire et ce qui peut varier.
- Le framework ne certifie rien : un audit `GO` ne prouve pas l'absence de défaut, et un compte rendu
  `READY_FOR_REVIEW` n'est pas une approbation.
- La boutique est petite : la durée et le coût d'une session sur un vrai projet sont plus élevés.

## Pour décider
Après les tutoriels, posez-vous ces questions :
- Les arrêts pour décision humaine sont-ils au bon endroit, ou trop fréquents pour votre équipe ?
- Les comptes rendus et les rapports d'audit sont-ils assez précis pour qu'un relecteur s'y fie ?
- Le profil du projet (`engineering-framework/project/project-profile.yml`) correspond-il à ce que vous savez
  décrire de votre application ?
- Les contrôles du catalogue (`engstd controls --explain`) correspondent-ils à vos exigences, ou faudra-t-il en
  déclarer non applicables ?

Ensuite : [prise en main sur votre projet](../docs/getting-started/README.md).
