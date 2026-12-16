# Ajouter ou modifier un contrôle

Guide pour les mainteneurs du dépôt. Dans Claude Code, la skill interne `/standards-maintenance` suit cette
procédure. Vocabulaire et champs : [README du catalogue](README.md).

## 1. Vérifier que l'exigence n'existe pas déjà

```bash
python3 engineering-framework/tools/engstd.py controls --all --json > /tmp/controles.json
grep -rn "mot-clé" engineering-framework/core/controls engineering-framework/technology-packs engineering-framework/architecture-profiles
```

Si une exigence proche existe, la préciser (§5) plutôt que d'en créer une seconde.

## 2. Choisir l'emplacement

| L'exigence… | Emplacement | Préfixe |
|---|---|---|
| vaut pour toute technologie et toute architecture | `core/controls/<domaine>/…yml` (fichier listé dans `catalog.yml`) | celui du domaine (`SEC`, `TST`…) |
| précise une exigence du Core pour une technologie | `technology-packs/<langage>/<framework>/controls/controls.yml` | celui du pack (`SPRING`, `NG`) ; `refines` obligatoire en pratique |
| ne vaut que pour une topologie | `architecture-profiles/<style>/controls/controls.yml` | celui du profil ; `applicability.architectures` doit lister le style, sans `any` |

Un contrôle du Core ne raffine rien (le Core ne dépend de rien). Un pack ou un profil ne redéfinit jamais une exigence
du Core : il la raffine.

## 3. Attribuer l'identifiant

`PRÉFIXE-ZONE-NNN` : reprendre une zone existante du fichier (`SEC-AUTHZ`, `TST-NEG`…) ou en créer une courte, et
prendre le numéro suivant le plus élevé de la zone, **y compris les contrôles dépréciés**. Un identifiant n'est jamais
réutilisé ni renuméroté.

## 4. Rédiger le contrôle

- `requirement` : une règle vérifiable, pas une intention (« les opérations protégées sont refusées par défaut », pas
  « soigner l'autorisation »).
- `severity` : impact si l'exigence n'est pas respectée. `critical` et `high` bloquent selon la politique de gate.
- `applicability` : le plus étroit possible sans perdre de cas réel (`components`, `features_any`, `conditions`,
  `min_risk_tier`). Une nouvelle fonctionnalité déclarable s'ajoute d'abord dans `catalog.yml` (`features`).
- `verification.method` et `expected_evidence` : ce qu'un auditeur doit regarder et produire. Rester sur des preuves
  observables (configuration, test, rapport d'outil, trace de revue).
- `references` : uniquement des sources du registre `core/standards/references.yml`. Pour l'ASVS 5.0.0, vérifier
  l'identifiant dans `core/standards/data/owasp-asvs-5.0.0-ids.txt`. Ne jamais citer une référence de mémoire.
- `status: implemented` seulement si le contrôle est prêt à être évalué ; sinon `draft`.
- `since` : la prochaine version publiée (voir `VERSION` et [versionnage](../development/versioning.md)).

## 5. Modifier ou retirer un contrôle existant

- Correction de libellé ou de référence : modification directe, mention dans `CHANGELOG.md`.
- Changement de sens, de sévérité ou d'applicabilité : mention dans « Effet sur les verdicts » du `CHANGELOG.md`.
- Retrait : `status: deprecated` et `replaced_by: [...]` ; le contrôle reste dans le fichier.

## 6. Automatiser la vérification (facultatif)

Un check (`core/quality-gates/checks.yml` ou `technology-packs/*/*/quality-gates/checks.yml`, schéma
`core/schemas/checks.schema.json`) déclare l'outil, sa version minimale, les arguments (exécutés sans shell, avec les
variables `{exe}`, `{out_dir}`, `{first:a|b|défaut}`), les codes retour attendus et le parseur du rapport. Puis :

- lister le contrôle dans `controls` du check et le check dans `verification.checks` du contrôle (lien réciproque) ;
- passer `verification.mode` à `automated` ou `automated_and_manual` ;
- ajouter un test avec un outil simulé (`tests/support/fake_tool.py`) : succès, échec, outil absent (`NOT_RUN`),
  sortie illisible (`ERROR`).

Un contrôle du Core ne peut lister que des checks du Core.

## 7. Faire citer le contrôle

Mettre à jour les documents qui doivent y renvoyer : politiques (`core/policies/`), procédures d'audit
(`core/audits/`), checklists et guides de revue des packs, skills. Citer l'identifiant entre accents graves
(`` `SEC-AUTHZ-002` ``) : `tests/test_docs.py` vérifie que chaque identifiant cité existe.

## 8. Valider

```bash
python3 engineering-framework/tools/engstd.py validate --strict
cd tests && python3 -m unittest discover -s . -p "test_*.py"
python3 engineering-framework/tools/engstd.py controls --explain --project tests/fixtures/java-spring-maven
```

La dernière commande montre la décision d'applicabilité sur un projet de démonstration ; vérifier qu'elle est celle
attendue et que la justification est compréhensible.
