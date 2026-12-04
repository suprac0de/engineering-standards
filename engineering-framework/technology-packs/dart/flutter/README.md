# Technology Pack `dart/flutter`

**Statut : planifié — non fonctionnel.** Ce pack ne fournit aucun contrôle `FLUTTER-*` ni aucune vérification automatisée.

## Ce qui existe
- La **détection** (`pack.yml`) : un `pubspec.yaml` déclarant `sdk: flutter` est reconnu par `engstd detect` et signalé comme couvert par un pack planifié.
- Rien d'autre. Une application Flutter est évaluée **uniquement sur les contrôles du Core** (composant `mobile`).

## Ce qui est prévu (non implémenté)
| Domaine | Contrôle du Core raffiné | Sujet |
|---|---|---|
| Secrets | `SEC-SECRET-001` | Aucune clé d'API privilégiée dans l'application, `--dart-define` non considéré comme secret |
| Stockage | `SEC-DATA-001` | Jetons dans le stockage sécurisé de la plateforme, pas dans `SharedPreferences` |
| Transport | `SEC-TLS-001` | Pas de contournement de la validation des certificats ; épinglage selon le modèle de menace |
| Autorisation | `SEC-AUTHZ-001` | Le serveur reste l'autorité ; aucune règle d'accès uniquement côté client |
| Qualité | `CQ-LINT-001`, `TST-UNIT-001` | `flutter analyze`, `dart format --set-exit-if-changed`, `flutter test` |
| Dépendances | `DSO-SCA-001` | Versions verrouillées (`pubspec.lock`), revue des paquets |

## Contribuer
Suivre la convention de [`../../README.md`](../../README.md) : écrire les contrôles et checks, passer `status: implemented`, puis valider avec `engstd validate`.
