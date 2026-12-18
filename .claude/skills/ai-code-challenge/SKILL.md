---
name: ai-code-challenge
description: Challenger du code produit ou fortement assisté par une IA (AI code challenge, AI-generated code review) — API inexistantes, dépendances douteuses, sécurité dégradée, autorisation manquante, tests complaisants, hors-périmètre, affirmations non prouvées — avec rapport et verdict calculé. Complète la revue de code, ne la remplace pas.
---

# Challenge de code produit par une IA

Le code d'origine IA est relu comme celui d'un contributeur inconnu : plausible, bien présenté, et peut-être faux.
Lire d'abord `engineering-framework/core/audits/README.md` (règles communes) et
`engineering-framework/core/audits/ai-code-challenge.md` (défauts typiques et méthode).

## Règles
- L'agent qui a produit le code ne réalise pas son propre challenge (`DSO-REVIEW-001`). Si c'est le cas dans cette
  conversation, ne pas commencer : appliquer « Passer la main à une nouvelle conversation » (`core/audits/README.md`),
  avec la demande prête à coller.
- Ne modifier ni le code, ni les tests. Seuls fichiers écrits : sous `audits/`.
- Vérifier, ne pas présumer : chaque API ou option de bibliothèque est contrôlée contre la version déclarée dans le
  build ; chaque nouvelle dépendance contre le registre officiel et son nom exact.

## Étapes
1. Lire la demande initiale (ticket, prompt, description de PR) et le diff complet, fichier par fichier ; repérer les
   fichiers modifiés sans lien avec la demande.
2. Rechercher les défauts typiques listés dans la procédure : API ou options inexistantes, dépendances nouvelles ou
   mises à jour implicites, sécurité affaiblie pour « faire marcher », autorisation absente au niveau objet, gestion
   d'erreurs de façade, duplication d'utilitaires existants, tests qui reproduisent l'implémentation, affirmations
   (« testé », « sécurisé ») sans preuve.
3. `python3 engineering-framework/tools/engstd.py gate` ; pour chaque test ajouté, se demander s'il échouerait sans
   le changement.
4. Classer aussi le changement avec `engineering-framework/core/audits/change-risk-matrix.md` et évaluer les
   contrôles qu'elle impose.
5. Consigner dans `audits/inputs/<AAAA-MM-JJ>-ai-code-challenge/` : `evaluations.yml`, `findings.yml`.
6. Rapport :
   ```bash
   python3 engineering-framework/tools/engstd.py report --kind ai-code-challenge \
     --evaluations audits/inputs/<…>/evaluations.yml --findings audits/inputs/<…>/findings.yml \
     --gate-result audits/<…>-quality-gate/report.json --scope "<diff, origine IA, outil si connu>"
   ```

## Restitution
Verdict calculé, défauts confirmés puis points à vérifier, affirmations non prouvées relevées, revues complémentaires
recommandées, chemin du rapport. Si le moteur est indisponible (Python ≥ 3.9 ou PyYAML absent) : ne rien installer
sans accord, rapport manuel selon `engineering-framework/core/templates/audit-report.md` avec la limite « moteur
engstd non exécuté ». Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`),
sinon en français.
