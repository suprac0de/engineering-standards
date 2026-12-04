# Technology Pack `typescript/react`

**Statut : planifié — non fonctionnel.** Ce pack ne fournit aucun contrôle `REACT-*` ni aucune vérification automatisée.

## Ce qui existe
- La **détection** (`pack.yml`) : un `package.json` qui déclare `react-dom` (et pas `@angular/core`) est reconnu par `engstd detect` et signalé comme couvert par un pack planifié.
- Rien d'autre. Un frontend React est évalué **uniquement sur les contrôles du Core**.

## Ce qui est prévu (non implémenté)
| Domaine | Contrôle du Core raffiné | Sujet |
|---|---|---|
| XSS | `SEC-XSS-001` | `dangerouslySetInnerHTML`, URL `javascript:` dans `href` |
| Secrets | `SEC-SECRET-001` | Variables `VITE_*` / `REACT_APP_*` / `NEXT_PUBLIC_*` jamais secrètes |
| Autorisation | `SEC-AUTHZ-001` | Routes protégées côté client sans autorité côté serveur |
| Typage | `CQ-TYPE-001` | `strict`, validation des réponses d'API |
| Performance | `PERF-FE-001` | Découpage du code, taille des bundles |
| Vérifications | `CQ-LINT-001`, `TST-UNIT-001` | ESLint, `tsc --noEmit`, tests, build |

## Contribuer
Suivre la convention de [`../../README.md`](../../README.md) : écrire les contrôles et checks, passer `status: implemented`, puis valider avec `engstd validate`.
