# Traçabilité des tests et contrôles

Les dates ci-dessous sont celles des exécutions enregistrées. Les résultats cités sont les codes de retour, compteurs et marqueurs produits par les commandes indiquées.

| ID | Date | Commande ou preuve | Résultat |
|---|---|---|---|
| T01 | 2026-11-29 | `scripts\98_run_tests.bat` — tests Python `tests.test_prepare` | 12 tests réussis. |
| T02 | 2026-11-29 | `scripts\98_run_tests.bat` — tests `tests.test_prepare` | 12 tests réussis; cas apostrophes, négations, casse, stop words et mots courts inclus. |
| T03 | 2026-11-29 | `scripts\98_run_tests.bat`; contrôle `python scripts\12_check_mr1.py data\silver\L0 data\gold_check\mr1_L0.tsv` | Tests MR1 réussis; `RESULTAT : MR1 VALIDE`. |
| T04 | 2026-11-29 | `scripts\98_run_tests.bat`; contrôle `python scripts\22_check_mr2.py data\silver\L0 data\gold_check\mr1_L0.tsv data\gold_check\mr2_L0.tsv` | Tests MR2 réussis; `RESULTAT : MR2 VALIDE`. |
| T05 | 2026-11-29 | `scripts\98_run_tests.bat`; module Maven `p05-mr3`; `python scripts\32_check_mr3.py data\silver\L0 data\gold_check\mr3_L0.tsv --expected tests\expected\mr3_L0.tsv` | Suite complète : 39 tests réussis, dont 5 tests JUnit MR3. `RESULTAT : MR3 VALIDE`; référence L0 conforme. |
| T06 | 2026-11-29 | `python scripts\90_run_pipeline.py T06_L1 --sequential`; `python scripts\90_run_pipeline.py T06_L1 --parallel`; contrôle d'échec de MR1 (code de sortie 1); relance sans `--replace` sur des sorties existantes | Défaut séquentiel. Succès séquentiel : 239 s, MR1 31 s. Succès parallèle : 293 s, MR1 73 s. Contrôle négatif : code non nul, MR2 `NOT_STARTED` après échec MR1. Relance avec sorties existantes refusée. Mesures de runs uniques. |
| T07 | 2026-11-29 | `python scripts\41_check_iceberg.py L0`; `python scripts\41_check_iceberg.py FULL`; `scripts\42_run_queries.bat L0`; `scripts\50_export_serving.bat L0` | Contrôles Iceberg L0 et FULL : `RESULTAT: ICEBERG VALIDE`. Comparaisons attendues Q1 et Q2 sur L0 : `OK`. Export L0 refusé car le répertoire existe. |
| T08 | 2026-11-29 | `scripts\98_run_tests.bat` — tests `tests.test_app_logic` | 9 tests réussis. |
| T09 | 2026-11-29 et 2026-11-30 | Mesures MR1/MR2/MR3 documentées dans `docs\mr1_resultats.md`, `docs\mr2_resultats.md`, `docs\mr3_resultats.md` | MR1 et MR2 : mesures L2/FULL avec médianes de trois exécutions. Skew MR1/MR2/MR3 FULL : une exécution à deux reducers par job; sorties temporaires supprimées. |
| T10 | 2026-11-29 | Clone local du commit `eb12f94`; fichiers du working tree copiés dans le clone; pipeline `T10_L1`; comparaison SHA-256 | Le cluster conservait son montage partagé `/project` sur le checkout d'origine. Pipeline valide. SHA-256 identiques à L1 pour `tokens.tsv`, `ratings.tsv` et les sorties MR1, MR2 et MR3. Clone et artefacts T10 supprimés après contrôle. |

## Contrôle NF04 — lignes corrompues (2026-11-29)

| Job | Corruption injectée dans la copie HDFS temporaire | Counter observé | Résultat |
|---|---|---|---|
| MR1 | Une ligne de token mal formée | `BAD_LINES=1` | Succès du job; la ligne est ignorée. |
| MR2 | Une ligne MR1 mal formée | `BAD_LINES=1` | Succès du job; la ligne est ignorée. |
| MR3 | Note `7` et mois `2023-13` dans une ligne | `BAD_RECORDS=1` | Succès du job; la ligne est ignorée. |

Le contrôle d'orchestration MR1 corrompu sur `scripts\90_run_pipeline.py` a produit `RESULTAT: PIPELINE NON VALIDE` et le code de sortie 1. Le journal indique `BAD_LINES=1` et `DEPENDENCY|MR2|NOT_STARTED|MR1_FAILED`; MR3 a été exécuté et contrôlé. Les entrées et sorties temporaires ont été supprimées.

## Contrôle NF07 — provenance Iceberg (2026-11-29)

Migration par `sql\12_migrate_run_log_provenance.sql`, puis backfill par `sql\13_backfill_run_log.sql` à partir des manifestes silver. Les colonnes `silver_manifest_sha256` et `prep_params_sha256` de `p05.meta.run_log` sont renseignées pour L0, L1, L2 et FULL. Les contrôles Iceberg L0 et FULL affichent `RESULTAT: ICEBERG VALIDE`.
