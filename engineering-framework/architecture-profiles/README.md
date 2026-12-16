# Profils d'architecture

Le framework ne privilégie aucun style d'architecture. Le projet déclare le sien dans `project/project-profile.yml` (`architecture.style`) et le justifie dans un ADR (`ARC-ADR-001`, modèle [`core/templates/adr.md`](../core/templates/adr.md)). Le profil correspondant **ajoute** des contrôles aux contrôles universels du Core ; il n'en retire aucun.

| Profil | Préfixe | Contrôles | Points d'audit principaux |
|---|---|---|---|
| [`monolith`](monolith/profile.yml) | `MONO` | 2 | Structure interne vérifiée, critères d'évolution |
| [`modular-monolith`](modular-monolith/profile.yml) | `MODMONO` | 4 | API publique des modules, propriété des données, transactions inter-modules, tests par module |
| [`microservices`](microservices/profile.yml) | `MSVC` | 9 | Justification, authentification et autorisation inter-services, contrats, base par service, résilience, messages, traçage, réseau |
| [`hybrid`](hybrid/profile.yml) | `HYB` | 3 | Carte des contextes, frontières entre styles, trajectoire de transition (+ contrôles `MSVC` de communication) |
| [`serverless`](serverless/profile.yml) | `SLS` | 5 | Permissions par fonction, événements non fiables, idempotence, limites, absence d'état |

Les fitness functions (règles d'architecture exécutables) sont décrites dans [`fitness/README.md`](fitness/README.md).

## Sélection
- `architecture.style` renseigné : les contrôles dont `applicability.architectures` contient ce style s'ajoutent à la sélection. Les contrôles `MSVC` de communication inter-services s'appliquent aussi au style `hybrid`.
- `architecture.style` à `REPLACE_ME` ou absent : **aucun** contrôle de profil n'est ajouté, et la sélection le signale comme limite (l'audit ne peut pas conclure sur l'architecture).
- La justification de chaque contrôle retenu est visible avec `python3 engineering-framework/tools/engstd.py controls --explain`.

## Structure interne : en couches ou hexagonale
Ce n'est pas un style de déploiement mais une organisation interne, déclarée dans `architecture.internal_structure`. Elle s'applique à tous les profils et relève du Core (`ARC-LAYER-001`). Points d'audit : dépendances orientées vers le domaine, isolation du domaine, ports et adaptateurs, fuite du framework dans le domaine, testabilité, place des transactions, frontières de conversion (DTO ↔ entités).

## Choisir un style
- **Monolithe** : équipe unique, domaine restreint ou exploratoire.
- **Monolithe modulaire** : une unité de déploiement suffit, mais le domaine compte plusieurs contextes délimités dont les frontières doivent être imposées.
- **Microservices** : seulement si le déploiement, la mise à l'échelle ou la propriété indépendants justifient le coût des systèmes distribués.
- **Hybride** : nommer chaque contexte délimité et expliquer pourquoi son style diffère. L'architecture accidentelle est refusée (`HYB-MAP-001`).
- **Serverless** : charge événementielle ou irrégulière, traitements courts et sans état.

## ADR requis
Pour toute décision structurante, consigner : contexte, options, décision, justification, conséquences, implications de sécurité, implications d'exploitation, alternatives rejetées, responsable, date et événement déclenchant une révision.
