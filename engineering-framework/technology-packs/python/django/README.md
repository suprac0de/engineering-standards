# Technology Pack `python/django`

**Statut : planifié — non fonctionnel.** Ce pack ne fournit aucun contrôle `DJANGO-*` ni aucune vérification automatisée.

## Ce qui existe
- La **détection** (`pack.yml`) : un composant Django est reconnu par `engstd detect`, qui le signale comme couvert par un pack planifié.
- Rien d'autre. Un projet Django est évalué **uniquement sur les contrôles du Core** ; aucun rapport ne doit présenter une couverture Django spécifique.

## Ce qui est prévu (non implémenté)
| Domaine | Contrôle du Core raffiné | Sujet |
|---|---|---|
| Configuration | `SEC-CONF-001` | `DEBUG`, `ALLOWED_HOSTS`, `SECRET_KEY` hors du code, `manage.py check --deploy` |
| CSRF / sessions | `SEC-CSRF-001`, `SEC-COOKIE-001` | `CsrfViewMiddleware`, `csrf_exempt` justifiés, cookies `Secure`/`HttpOnly` |
| Autorisation | `SEC-AUTHZ-001`, `SEC-AUTHZ-002` | Permissions DRF par défaut, filtrage par propriétaire des querysets |
| Injection | `SEC-INJ-001` | `raw()`, `extra()`, `RawSQL`, `cursor.execute` avec formatage de chaînes |
| XSS | `SEC-XSS-001` | `mark_safe`, filtre `safe`, `autoescape off` |
| Migrations | `TST-MIG-001` | Migrations réversibles et testées |
| Vérifications | `CQ-LINT-001`, `DSO-SCA-001` | ruff, mypy, pytest, pip-audit |

## Contribuer
Suivre la convention de [`../../README.md`](../../README.md) : écrire les contrôles et checks, passer `status: implemented`, puis valider avec `engstd validate`.
