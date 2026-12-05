# Registre des référentiels externes

Épingler l'édition ou la version exacte utilisée par chaque projet. Revoir ce registre au moins chaque trimestre et à
chaque changement de version majeure d'un framework.

Le registre lisible par machine est `references.yml` : chaque référence citée par un contrôle
(`{source, id}`) y est vérifiée par `engstd validate` (source connue, format de l'identifiant et, pour l'ASVS et les
fiches OWASP, présence dans la liste extraite de la source officielle, sous `data/`). Les URL officielles sont dans
[`source-register.md`](source-register.md).

| Référence | Usage | Application |
|---|---|---|
| OWASP ASVS 5.0.0 | Exigences de sécurité applicative vérifiables | Sélectionner les exigences selon le risque ; tracer identifiants, preuves, statut et exceptions |
| OWASP API Security Top 10 (2023) | Menaces propres aux API | À utiliser comme liste de menaces, pas comme substitut à l'ASVS |
| OWASP Cheat Sheet Series | Conseils de mise en œuvre | Consulter la fiche concernée pendant la conception et la revue de code |
| MITRE CWE | Classification des faiblesses | Qualifier un finding ; ne remplace pas l'exigence du contrôle |
| NIST SP 800-218 SSDF 1.1 | Cycle de développement sécurisé | Rattacher les pratiques à la planification, au développement, à la mise en production et au traitement des vulnérabilités |
| ISO/IEC 25010:2023 | Modèle de qualité produit | Transformer les caractéristiques de qualité pertinentes en critères d'acceptation mesurables |
| W3C WCAG 2.2 | Accessibilité | Critères de succès des parcours critiques |
| Spring Boot Reference | Comportement et configuration du framework | Version alignée sur la version de Spring Boot déployée |
| Spring Security Reference | Authentification, autorisation et fonctions de sécurité | Version alignée sur la version réelle de Spring Security et sur le modèle de menace |
| Angular — sécurité | Sécurité Angular et navigateur | Revoir le DOM, le sanitizer, la CSP, les Trusted Types et l'intégration XSRF |
| Angular — tests | Tests frontend | Version alignée sur la version d'Angular et l'outil de test utilisés |
| TypeScript — référence TSConfig | Vérification statique des types | Adopter les options strictes progressivement et délibérément |
| SARIF 2.1.0 | Format d'échange des résultats d'analyse | Format du rapport `report.sarif` produit par le moteur |

Utiliser ce framework ne vaut ni certification ISO ni conformité OWASP : ne jamais le revendiquer. Maintenir la
traçabilité exigence → implémentation → test ou preuve → relecteur → décision.
