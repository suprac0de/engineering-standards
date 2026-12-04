# Guide de revue Angular

Complète les procédures du Core ([`core/audits/`](../../../../core/audits/)). Chaque constat cite un fichier et une ligne, et est rattaché à un contrôle.

| Où regarder | Quoi chercher | Contrôle |
|---|---|---|
| Gabarits et composants | `[innerHTML]`, `bypassSecurityTrust*`, `nativeElement.innerHTML`, `document.write` | `NG-SEC-001` |
| Guards et routes | Données sensibles chargées puis masquées ; guard seul rempart | `NG-SEC-002` |
| `environment*.ts`, intercepteurs | Clés ou secrets, jetons dans les URL, `console.log` de charges utiles | `NG-SEC-003` |
| Configuration HttpClient | Noms XSRF différents du serveur, requêtes mutantes sans jeton | `NG-SEC-004` |
| `tsconfig*.json`, services d'API | `strict` désactivé, `any`/`as any` aux frontières | `NG-TS-001` |
| `angular.json` | Budgets absents ou sans seuil d'erreur | `NG-PERF-001` |
| Composants qui chargent des données | États vide/erreur absents | `NG-STATE-001` |
| Services et pipes monétaires | `parseFloat`, `Number()` sur des montants | `NG-MONEY-001` |

## Commandes de vérification utiles (lecture seule)
- `python3 engineering-framework/tools/engstd.py gate --only angular.typecheck --only angular.lint`
- `grep -rn "bypassSecurityTrust\|innerHTML\|document.write" src/`
