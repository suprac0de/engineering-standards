# Checklist frontend Angular

Checklist de sortie d'un changement ou d'une release frontend. Cocher une case suppose une **preuve** ; une case non vérifiée reste `NOT_RUN`.

- [ ] Versions Angular / TypeScript consignées et encore supportées — `MNT-VERSION-001`
- [ ] Mode strict TypeScript activé ou exceptions documentées — `NG-TS-001`
- [ ] Le backend reste l'autorité pour l'authentification et l'autorisation — `NG-SEC-002`
- [ ] Aucun secret ni credential privilégié dans le bundle — `NG-SEC-003`
- [ ] Stockage des jetons conforme au modèle de menace ; aucun jeton dans les URL — `NG-SEC-003`
- [ ] Aucune API DOM dangereuse ni `bypassSecurityTrust*` non revu — `NG-SEC-001`
- [ ] Build de production réussi (AOT) — `CQ-BUILD-001`
- [ ] CSP et Trusted Types envisagés et testés sur l'hébergement réel — `NG-SEC-005`
- [ ] Intégration XSRF client/serveur vérifiée si authentification par cookie — `NG-SEC-004`
- [ ] Réponses d'API validées à l'exécution aux frontières de confiance — `CQ-TYPE-001`
- [ ] Erreurs et télémétrie sans données sensibles — `SEC-LOG-001`
- [ ] États chargement / vide / erreur / succès traités — `NG-STATE-001`
- [ ] Chargement différé et budgets revus — `NG-PERF-001`
- [ ] Clavier, focus et accessibilité vérifiés sur les parcours critiques — `NG-A11Y-001`
- [ ] Tests unitaires et E2E critiques réussis — `TST-UNIT-001`, `TST-E2E-001`

Exécution automatisable : `python3 engineering-framework/tools/engstd.py gate` (après `npm ci`).
