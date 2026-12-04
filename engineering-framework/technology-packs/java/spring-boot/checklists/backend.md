# Checklist backend Spring Boot

Checklist de sortie d'un changement ou d'une release backend. Chaque ligne renvoie au contrôle qui fait autorité ; cocher une case suppose une **preuve** (fichier, test, commande, rapport), pas une déclaration. Une case non vérifiée reste `NOT_RUN`.

- [ ] Versions Spring Boot / Spring Security consignées et encore supportées — `MNT-VERSION-001`
- [ ] SecurityFilterChain revue : refus par défaut, ordre des matchers compris — `SPRING-SEC-001`
- [ ] Méthodes et cas d'usage sensibles protégés — `SPRING-SEC-002`
- [ ] Propriété des objets et isolation des tenants appliquées côté serveur — `SEC-AUTHZ-002`, `SEC-AUTHZ-003`
- [ ] Validation des jetons et rotation des clés revues — `SPRING-SEC-006`
- [ ] Décision CSRF documentée pour le transport réel des credentials — `SPRING-SEC-004`
- [ ] Liste blanche CORS minimale, politique de credentials sûre — `SPRING-SEC-005`
- [ ] Validation des DTO d'entrée et invariants du domaine — `SEC-INPUT-001`
- [ ] SQL/JPQL paramétrés, aucune construction dynamique dangereuse — `SPRING-SEC-008`
- [ ] Upload, SSRF, redirections, désérialisation et traversée de chemin traités — `SEC-FILE-001`, `SEC-SSRF-001`, `SEC-DESER-001`
- [ ] Endpoints Actuator et de gestion minimisés et protégés — `SPRING-SEC-003`
- [ ] Réponses d'erreur sans fuite d'informations internes — `SPRING-ERR-001`
- [ ] Journaux expurgés des secrets et données sensibles — `SEC-LOG-001`
- [ ] Délais, tentatives bornées, pools limités, arrêt gracieux — `SPRING-OPS-001`
- [ ] Index, plans d'exécution, N+1 et pagination revus — `PERF-DB-001`
- [ ] Migrations testées, retour arrière documenté — `TST-MIG-001`, `REL-ROLLBACK-001`
- [ ] Tests unitaires, d'intégration, de sécurité et d'API réussis — `TST-UNIT-001`, `TST-INT-001`, `SPRING-TEST-001`

Exécution automatisable : `python3 engineering-framework/tools/engstd.py gate`.
