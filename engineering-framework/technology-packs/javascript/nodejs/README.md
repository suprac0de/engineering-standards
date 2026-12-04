# Technology Pack `javascript/nodejs`

**Statut : planifié — non fonctionnel.** Ce pack ne fournit aucun contrôle `NODE-*` ni aucune vérification automatisée.

## Ce qui existe
- La **détection** (`pack.yml`) : un `package.json` déclarant Express, Fastify, NestJS, Koa ou hapi est reconnu par `engstd detect` et signalé comme couvert par un pack planifié.
- Rien d'autre. Un backend Node.js est évalué **uniquement sur les contrôles du Core**.

## Ce qui est prévu (non implémenté)
| Domaine | Contrôle du Core raffiné | Sujet |
|---|---|---|
| Injection | `SEC-INJ-001`, `SEC-INJ-002` | Requêtes SQL/NoSQL construites par concaténation, `child_process` avec entrée utilisateur |
| Validation | `SEC-INPUT-001` | Schémas de validation (zod, class-validator, JSON Schema) à chaque route |
| Prototype | `SEC-DESER-001` | Pollution de prototype, fusion profonde d'objets non fiables |
| En-têtes | `SEC-HDR-001`, `SEC-RATE-001` | En-têtes de sécurité, limitation de débit |
| Erreurs | `SEC-ERR-001` | Pas de pile d'appels renvoyée au client |
| Vérifications | `CQ-LINT-001`, `DSO-SCA-001` | ESLint, `tsc --noEmit`, tests, `npm audit` |

## Contribuer
Suivre la convention de [`../../README.md`](../../README.md) : écrire les contrôles et checks, passer `status: implemented`, puis valider avec `engstd validate`.
