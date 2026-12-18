# Challenge de code produit par une IA

Règles communes et commandes : [README.md](README.md). Périmètre du moteur : les contrôles pour lesquels une preuve
est fournie (comme une revue de code).

Le code produit ou fortement assisté par un agent d'IA est relu **comme du code d'un contributeur inconnu** : il
peut être plausible, bien présenté et faux. Ce challenge complète la revue du type de changement
([change-risk-matrix.md](change-risk-matrix.md)) ; il ne la remplace pas. L'agent qui a produit le code ne réalise
pas son propre challenge (`DSO-REVIEW-001`) : il passe la main à une nouvelle conversation ([README.md](README.md)).

## Défauts typiques à rechercher
1. **API, options ou dépendances inexistantes ou d'une autre version** : chaque appel de bibliothèque est vérifié
   contre la version réellement déclarée dans le build (`MNT-VERSION-001`, `MNT-DEPS-001`). Une dépendance nouvelle
   doit exister sur le registre officiel, sous ce nom exact (risque de paquet homonyme malveillant).
2. **Sécurité dégradée pour « faire marcher »** : CSRF désactivé, CORS `*`, `permitAll`, validation de certificat
   désactivée, `bypassSecurityTrust*`, secrets en dur, journaux verbeux (`SPRING-SEC-001`, `SPRING-SEC-004`,
   `SPRING-SEC-005`, `SEC-TLS-001`, `NG-SEC-001`, `SEC-SECRET-001`, `SEC-LOG-001`).
3. **Autorisation absente au niveau objet** : le code fonctionne pour l'utilisateur courant mais ne vérifie pas la
   propriété de la ressource (`SEC-AUTHZ-002`).
4. **Tests complaisants** : tests qui reproduisent l'implémentation, mocks qui renvoient la réponse attendue, absence
   de cas négatifs, assertions supprimées ou affaiblies (`TST-QUAL-001`, `TST-NEG-001`).
5. **Gestion d'erreurs de façade** : `catch` qui avale l'exception, valeurs par défaut silencieuses
   (`CQ-ERR-001`, `REL-FAIL-001`).
6. **Duplication et incohérence** : réimplémentation d'une règle métier ou d'un utilitaire existant, conventions du
   projet ignorées (`CQ-DUP-001`, `MNT-CONSIST-001`, `ARC-NAME-001`).
7. **Hors périmètre** : fichiers modifiés sans lien avec la demande, refactorisations non demandées, mises à jour de
   versions implicites.
8. **Règle contournable** : un état annoncé comme définitif ou une action « une seule fois » que d'autres opérations
   annulent (supprimer puis recréer, modifier, rouvrir, importer, deux requêtes simultanées).
9. **Affirmations non prouvées** : « testé », « sécurisé », « compatible » dans le message ou les commentaires sans
   commande ni résultat correspondant.

## Méthode
1. Lire la demande initiale et le diff complet, fichier par fichier.
2. Pour chaque appel de bibliothèque non familier, vérifier la documentation de la version déclarée.
3. Exécuter les vérifications (`engstd gate`) ; relancer les tests ajoutés après avoir annulé mentalement le
   changement : un test qui passerait sans le changement ne prouve rien.
4. Consigner évaluations et findings ; préciser dans `--scope` que le code est d'origine IA et quel outil l'a produit
   si c'est connu.
5. Rapport : `engstd report --kind ai-code-challenge …`.
