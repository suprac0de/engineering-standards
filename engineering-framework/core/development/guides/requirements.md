# Guide — Exigences et critères d'acceptation

Méthode de la skill `requirements-engineer`. Objectif : savoir ce qui doit être vrai quand la tâche sera finie, avant
d'écrire du code, avec une profondeur proportionnée à la tâche.

## Profondeur selon la taille
| Taille | Attendu |
|---|---|
| `small` | le comportement attendu en une ou deux phrases et le cas d'erreur principal ; pas de document |
| `standard` | critères d'acceptation vérifiables, cas limites, erreurs, règles d'accès, questions ouvertes |
| `complex` | en plus : exigences non fonctionnelles chiffrées, données et leur sensibilité, dépendances, hors-périmètre, validation explicite |

## Démarche
1. **Partir de la demande et de l'existant** — reformuler le besoin ; lire le code et la documentation du domaine ;
   ne pas inventer de règle métier.
2. **Identifier les acteurs et les accès** — qui fait quoi, sur quelles données, avec quels droits ; ce qui est
   refusé à qui (anonyme, autre rôle, autre propriétaire, autre tenant) (`SEC-AUTHZ-005`).
3. **Écrire les critères d'acceptation** — observables et vérifiables, un comportement par critère. La forme
   « Étant donné / Quand / Alors » est utile, pas obligatoire.
4. **Chercher les cas limites** — vide, absent, maximal, doublon, concurrent, ordre inattendu, caractères spéciaux,
   fuseaux horaires et arrondis, reprise après échec.

   **État définitif ou action unique** (« transmis », « payé », « clos », « une seule fois ») : lister toutes les
   autres opérations sur le même objet — supprimer, recréer, modifier, rouvrir, importer, recalculer — et dire pour
   chacune si elle reste permise. Une opération qui contourne la règle devient un critère de refus ou une question,
   pas une ligne « hors périmètre ». Demander aussi comment corriger une erreur de saisie.
5. **Décrire les erreurs** — ce que voit l'utilisateur ou le consommateur, sans détail interne.
6. **Exigences non fonctionnelles** — sécurité selon le risque (`SEC-REQ-001`), performance mesurable issue du besoin
   (`PERF-SLO-001`), données sensibles (`SEC-DATA-002`), accessibilité si une interface change.
7. **Lister les questions ouvertes** — chacune avec l'hypothèse de travail proposée et son impact si elle est fausse.
   Une question qui change la conception bloque l'implémentation jusqu'à réponse.
8. **Délimiter** — ce qui est hors périmètre, explicitement.
9. **Garder la trace des décisions** — chaque réponse validée est notée avec sa date, puis reprise dans le compte rendu
   et dans un endroit versionné (pull request, ADR ou journal de décisions du projet). Un commentaire de code ne
   cite une décision que si elle y est consultable.

## Sortie
```text
Besoin : <reformulation en une phrase>
Critères d'acceptation :
  CA1 — <comportement observable>
  CA2 — …
Cas limites et erreurs : …
Règles d'accès : <qui peut / qui ne peut pas>
Exigences non fonctionnelles : <sécurité, performance, données> (ou « aucune identifiée »)
Hors périmètre : …
Questions ouvertes : Q1 — <question> — hypothèse : <…> — bloquante : oui/non
Décisions validées : <date> — <question> — <réponse> (une fois les réponses reçues)
```

## Règles
- Ne pas présenter une hypothèse comme une exigence validée.
- Ne pas étendre le besoin (fonctionnalités « utiles » non demandées) ; les proposer à part.
- Chaque critère sera relié à un test ou à une vérification dans le compte rendu (`TST-ACCEPT-001`, `test-engineer`,
  `feature-completion`).
- Les volets sécurité et performance des critères relèvent aussi de `SEC-REQ-001` et `PERF-SLO-001`.

## Contrôles liés
`TST-ACCEPT-001`, `SEC-REQ-001`, `SEC-AUTHZ-005`, `SEC-DATA-002`, `PERF-SLO-001`, `DOC-SEC-001`,
`NG-A11Y-001` (pack Angular).
