# Catalogue de contrôles

Le catalogue est la source unique des exigences du framework. Une exigence universelle (indépendante de la
technologie, de l'architecture et de l'agent) est définie **une seule fois**, dans
`engineering-framework/core/controls/`. Les politiques, procédures d'audit, checklists et skills la citent par son
identifiant au lieu de la réécrire.

- Index : [`core/controls/catalog.yml`](../../engineering-framework/core/controls/catalog.yml) (domaines, préfixes,
  fichiers, fonctionnalités déclarables).
- Schéma : [`core/schemas/control.schema.json`](../../engineering-framework/core/schemas/control.schema.json).
- Ajouter ou modifier un contrôle : [adding-a-control.md](adding-a-control.md).
- Correspondance avec les règles 1.x : [legacy-mapping.md](legacy-mapping.md).

## Organisation

| Domaine | Préfixe | Domaine de maturité |
|---|---|---|
| security | `SEC` | Security |
| code-quality | `CQ` | Code Quality |
| architecture | `ARC` | Architecture |
| performance | `PERF` | Performance |
| testing | `TST` | Testing |
| reliability | `REL` | Reliability |
| observability | `OBS` | Reliability (agrégé) |
| documentation | `DOC` | Documentation |
| devsecops | `DSO` | DevSecOps |
| maintainability | `MNT` | Maintainability |

Les **packs technologiques** (`technology-packs/<langage>/<framework>/`) et les **profils d'architecture**
(`architecture-profiles/<style>/`) ajoutent des contrôles sous leur propre préfixe (`SPRING-`, `NG-`, `MONO-`,
`MODMONO-`, `MSVC-`, `HYB-`, `SLS-`). Ces contrôles **raffinent** un contrôle du Core (champ `refines`) : ils précisent
comment l'exigence s'applique à une technologie ou à une topologie, sans jamais la redéfinir.

Pour voir le catalogue tel que le moteur le comprend :

```bash
python3 engineering-framework/tools/engstd.py validate            # nombre de contrôles par source, erreurs
python3 engineering-framework/tools/engstd.py controls --all      # tous les contrôles, applicables ou non
python3 engineering-framework/tools/engstd.py controls --explain --domain security
```

## Anatomie d'un contrôle

```yaml
- id: SEC-AUTHZ-002                 # PRÉFIXE-ZONE-NNN : stable, jamais réutilisé ni renuméroté
  title: Autorisation au niveau objet (propriété de la ressource)
  description: >-                   # le risque couvert, en une ou deux phrases
    ...
  domain: security
  severity: critical                # critical, high, medium, low, info
  applicability: {level: baseline, components: [backend]}
  requirement: >-                   # l'exigence vérifiable, formulée comme une règle
    ...
  rationale: ...                    # facultatif
  verification:
    mode: manual                    # automated, manual, automated_and_manual
    method: >-                      # comment l'auditeur vérifie
      ...
    expected_evidence: [code_review_trace, authorization_tests]
    checks: [...]                   # identifiants des checks automatisés qui produisent la preuve
  references:
    - {source: OWASP-ASVS-5.0.0, id: V8.2.2}
    - {source: CWE, id: CWE-639}
  remediation: >-
    ...
  refines: [...]                    # packs et profils seulement : contrôles du Core raffinés
  status: implemented               # implemented, draft, planned, deprecated
  replaced_by: [...]                # contrôles dépréciés seulement
  since: 2.0.0
  tags: [...]                       # facultatif
```

### Applicabilité

Le moteur décide pour chaque contrôle `implemented` s'il est **applicable** au projet, et l'explique
(`controls --explain`). Critères, tous combinés :

| Champ | Le contrôle s'applique si… | Information inconnue (`REPLACE_ME`) |
|---|---|---|
| `components` | le projet a au moins un composant listé (`backend`, `frontend`, `mobile`, `infrastructure`, `any`) | retenu, hypothèse consignée |
| `architectures` | `architecture.style` est dans la liste | Core et packs : retenu ; profils d'architecture : non sélectionnés (profils incompatibles entre eux) |
| `min_risk_tier` | le niveau de risque calculé est au moins celui-ci | le facteur inconnu compte comme élevé |
| `features_any` | au moins une fonctionnalité listée est déclarée (`project.features`) ou détectée | retenu, hypothèse consignée |
| `conditions` | chaque condition sur un fait du profil est vraie (`equals` ou `in`) | supposée vraie, hypothèse consignée |

Le champ `level` qualifie le contrôle et le validateur vérifie sa cohérence : `baseline` (aucune condition ni niveau
de risque minimal), `conditional` (exige `features_any` ou `conditions`), `risk-based` (exige `min_risk_tier`
supérieur à `low`).

Une information manquante ne réduit jamais les exigences : le contrôle est retenu et l'hypothèse apparaît dans le
rapport. Le projet peut forcer une décision dans son profil (`controls.include`, `controls.not_applicable`), avec une
justification d'au moins 10 caractères ; la justification figure dans les rapports.

### Vérification et preuves

- `automated` : un ou plusieurs checks (`core/quality-gates/checks.yml`, `technology-packs/*/*/quality-gates/checks.yml`)
  produisent la preuve. Le lien est réciproque : le check liste le contrôle dans `controls`.
- `manual` : un auditeur (humain ou agent) évalue le contrôle selon `method` et fournit les preuves
  `expected_evidence` dans un fichier d'évaluations.
- `automated_and_manual` : les deux.

Un contrôle sans preuve est `NOT_RUN`. Un `PASS` sans preuve est rétrogradé en `NOT_RUN`. Un contrôle `NOT_RUN` ou
`ERROR` dont la sévérité exige une preuve conduit au verdict `INSUFFICIENT_EVIDENCE`.

### Références

Chaque référence `{source, id}` est contrôlée par le registre
[`core/standards/references.yml`](../../engineering-framework/core/standards/references.yml) : source connue, motif
d'identifiant, et pour l'OWASP ASVS 5.0.0 la liste officielle des 345 exigences
(`core/standards/data/owasp-asvs-5.0.0-ids.txt`). Une référence inventée fait échouer `engstd validate`.

### Cycle de vie

| Statut | Évalué | Usage |
|---|---|---|
| `implemented` | oui | contrôle en vigueur |
| `draft` | non | en préparation, visible dans le catalogue |
| `planned` | non | annoncé ; les packs planifiés n'ont pas de contrôle `implemented` |
| `deprecated` | non | retiré ; `replaced_by` obligatoire. L'identifiant n'est jamais réutilisé |

Une modification du sens d'un contrôle, un changement de sévérité ou d'applicabilité est consigné dans
`CHANGELOG.md` : il peut changer le verdict des projets qui mettent à jour.

## Ce que vérifie `engstd validate`

Identifiants dupliqués ou mal formés, préfixe usurpé (un fichier ne peut créer que des identifiants de son préfixe),
champs manquants ou invalides selon le schéma, références inconnues, `refines` vers un contrôle absent ou hors Core,
contrôle du Core qui raffine un autre contrôle, `replaced_by` incohérent, check inconnu ou lien check–contrôle non
réciproque, contrôle `automated` sans check, contrôle `implemented` dans un pack ou un profil planifié, fichier de
contrôles orphelin, incohérence de `level`, fonctionnalité ou fait inconnu. `--strict` fait aussi échouer les
avertissements.
