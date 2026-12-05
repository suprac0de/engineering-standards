# Registre des sources officielles

Les sources citées par identifiant dans le catalogue sont épinglées dans `references.yml` (URL, format des
identifiants, liste de référence) ; ce registre en donne les points d'entrée et ajoute la documentation consultée
sans être citée par identifiant.

## Référentiels cités par les contrôles
- OWASP ASVS : https://asvs.owasp.org/ — utiliser la version stable 5.0.0 comme base maîtrisée ; ne jamais prendre
  la branche de développement, en évolution continue, comme référence de mise en production.
- OWASP ASVS 5.0.0, version épinglée (étiquette `v5.0.0`) : https://github.com/OWASP/ASVS/tree/v5.0.0/5.0
- Téléchargements OWASP ASVS (PDF, DOCX, CSV) : https://asvs.owasp.org/downloads/
- OWASP API Security Top 10 : https://api-security.owasp.org/ — édition 2023 :
  https://owasp.org/API-Security/editions/2023/en/0x11-t10/
- OWASP Cheat Sheet Series : https://cheatsheetseries.owasp.org/
- MITRE CWE : https://cwe.mitre.org/
- NIST SP 800-218 SSDF 1.1 (version finale) : https://csrc.nist.gov/pubs/sp/800/218/final
- Publications et état du NIST SSDF (vérifier les révisions et projets en cours) :
  https://csrc.nist.gov/projects/ssdf/publications
- ISO/IEC 25010:2023 : https://www.iso.org/standard/78176.html
- W3C WCAG 2.2 : https://www.w3.org/TR/WCAG22/
- IETF RFC : https://www.rfc-editor.org/
- OASIS SARIF 2.1.0 : https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html

## Documentation des technologies
- Spring Boot Reference : https://docs.spring.io/spring-boot/reference/
- Spring Security Reference : https://docs.spring.io/spring-security/reference/
- Oracle, Secure Coding Guidelines for Java SE : https://www.oracle.com/java/technologies/javase/seccodeguide.html
- Angular, sécurité : https://angular.dev/best-practices/security
- Angular, tests : https://angular.dev/guide/testing
- Angular, guide de style : https://angular.dev/style-guide
- TypeScript, référence TSConfig : https://www.typescriptlang.org/tsconfig/
- Documentation Claude Code : https://code.claude.com/docs/en/overview

Vérifier chaque URL et la version applicable au démarrage d'un projet. Les référentiels évoluent et la documentation
des frameworks dépend de leur version. Changer une version épinglée dans `references.yml` suit la procédure de
maintenance du framework (vérification dans la source officielle, jamais de mémoire).
