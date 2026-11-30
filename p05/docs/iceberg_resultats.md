# Intégration Apache Iceberg — résultats

## 1. Organisation des tables

Le catalogue Hadoop `p05` utilise l'entrepôt HDFS `hdfs://namenode:8020/p05/warehouse`. Les tables métier sont partitionnées par identité sur `run_id`; `p05.meta.run_log` est non partitionnée.

| Table | Colonnes | Partitionnement |
|---|---|---|
| `p05.silver.review_ratings` | `review_key STRING, parent_asin STRING, month STRING, rating INT, run_id STRING` | `run_id` |
| `p05.silver.review_tokens` | `review_key STRING, parent_asin STRING, tokens STRING, run_id STRING` | `run_id` |
| `p05.gold.product_terms` | `parent_asin STRING, term STRING, tf_raw INT, df INT, n INT, tfidf DECIMAL(12,6), run_id STRING` | `run_id` |
| `p05.gold.product_month_metrics` | `parent_asin STRING, month STRING, review_count INT, rating_sum INT, rating_avg DECIMAL(9,6), low_count INT, neutral_count INT, high_count INT, run_id STRING` | `run_id` |
| `p05.meta.run_log` | `run_id STRING, loaded_at TIMESTAMP, n_products INT, reviews_kept BIGINT, reviews_with_tokens BIGINT, tokens_total BIGINT, silver_path STRING, mr2_path STRING, mr3_path STRING, silver_manifest_sha256 STRING, prep_params_sha256 STRING` | aucune |

Les TSV sont lus par des vues CSV temporaires à schéma explicite, sans inférence de schéma. Les résultats MR2 et MR3 sont chargés tels quels; `n` vient du manifest. Les traitements distribués des fréquences, du TF-IDF et des statistiques mensuelles sont exécutés par les trois jobs Java MapReduce. Spark SQL sert uniquement à charger les résultats MapReduce dans Iceberg, à les contrôler et à les interroger.

## 2. Chargement et validation

Le script `scripts/40_load_iceberg.bat <RUN>` lit les compteurs du manifest, vérifie la présence des sources HDFS et charge le run. Un `run_id` déjà présent est refusé; l'argument `replace` permet de supprimer ce run avant son rechargement. Les contrôles comparent les volumes Iceberg, les sources HDFS et le manifest; ils vérifient également les sommes, les valeurs nulles, `df <= n`, les moyennes et les classes. Pour L0, les sorties sont comparées ligne par ligne aux références MR2/MR3 dans les deux directions (`EXCEPT`).

Le journal conserve aussi deux empreintes de provenance : `silver_manifest_sha256` est le SHA-256 du fichier `manifest.json` du run; `prep_params_sha256` reprend le champ `params_sha256` de ce manifeste. Les nouvelles installations créent ces colonnes dans `10_create_tables.sql`. Pour un entrepôt existant, la migration unique `python scripts/iceberg_spark.py migrate-run-log-provenance` exécute `ALTER TABLE ... ADD COLUMNS`; le backfill `backfill-run-log` met à jour uniquement la ligne `run_log` de chaque run. Les tables silver/gold ne sont pas rechargées. Le chargeur lit et renseigne ensuite ces deux valeurs pour chaque nouveau run. Le vérificateur compte une empreinte absente comme invariant invalide.

| Run | `reviews_kept` attendu / obtenu | `reviews_with_tokens` attendu / obtenu | `product_terms` attendu / obtenu | `product_month_metrics` attendu / obtenu | Résultat |
|---|---:|---:|---:|---:|---|
| L0 | 12 / 12 | 12 / 12 | 51 / 51 | 9 / 9 | valide; EXCEPT MR2/MR3 = 0 |
| L1 | 20 168 / 20 168 | 20 125 / 20 125 | 111 078 / 111 078 | 6 964 / 6 964 | valide |
| L2 | 205 047 / 205 047 | 204 741 / 204 741 | 1 226 610 / 1 226 610 | 71 720 / 71 720 | valide |
| FULL | 2 105 948 / 2 105 948 | 2 102 875 / 2 102 875 | 12 411 730 / 12 411 730 | 723 301 / 723 301 | valide |

Pour les quatre runs, la somme `review_count` correspond à `reviews_kept`, le nombre de produits distincts de `product_terms` correspond à `N_products_with_tokens`, et les compteurs des invariants sont tous nuls. L0 a zéro écart dans les deux sens pour les références MR2 et MR3.

Après la migration et le backfill de `run_log` (une ligne modifiée pour chacun de L0, L1, L2 et FULL), `scripts/41_check_iceberg.py L0` et `FULL` ont été relancés sans recharger les tables; les deux ont terminé par `RESULTAT: ICEBERG VALIDE`, avec `null_run_log=0`.

## 3. Requêtes

- **Q1** classe les termes MapReduce par produit (`tfidf` décroissant, terme croissant), avec le seuil de 20 avis comme filtre d'affichage.
- **Q2** retourne la série mensuelle du produit le plus évalué par défaut (un identifiant explicite peut le remplacer), avec les volumes produit et globaux. Après le marqueur, les colonnes sont `parent_asin, month, product_review_count, product_rating_avg, product_low_volume, global_review_count, global_rating_avg, global_low_volume`. Les deux indicateurs de faible volume utilisent le seuil fourni. Les champs du produit sont `NULL` quand aucun avis du produit n’existe ce mois-là; les mois sans avis global sont absents et jamais complétés par des zéros.
- **Q3** retourne les parts des classes de notes des 20 produits les plus évalués.
- **Q4** expose les snapshots et l'historique Iceberg.

Sur L0, le Top-3 par produit et la série mensuelle ont été recalculés indépendamment en Python depuis les TSV attendus. Les fichiers `tests/expected/q1_L0.tsv` et `q2_L0.tsv` correspondent exactement aux résultats Spark après tri. Pour FULL, Q1 contient 145 260 lignes, Q2 242, Q3 20; Q4 a retourné 8 snapshots et 8 entrées d'historique.

Premières lignes FULL (identifiants de produits uniquement) :

```text
Q1|0967805929|1|spiritual|41|3|94265|47.454271|137
Q1|0967805929|2|healing|70|22|94265|43.658986|137
Q1|0967805929|3|healed|44|19|94265|40.465363|137
Q2|B0B3DB5HTC|2000-10|NULL|NULL|NULL|1|4.000000|true
Q2|B0B3DB5HTC|2002-11|NULL|NULL|NULL|1|5.000000|true
Q3|B0B3DB5HTC|11906|0.017470|0.006971|0.975559
Q3|B07RNJY499|11483|0.170078|0.049900|0.780023
Q4S|p05.gold.product_terms|4002466502643022646|append|2026-11-29 15:22:19.662
Q4S|p05.gold.product_terms|2813260982198866942|delete|2026-11-29 15:21:31.963
Q4H|p05.gold.product_terms|4002466502643022646|2813260982198866942|true|2026-11-29 15:22:19.662
Q4H|p05.gold.product_terms|2813260982198866942|2999292475727488760|true|2026-11-29 15:21:31.963
```

Chaque table a enregistré un couple `delete` puis `append` pour L0, L1, L2 et FULL. Le script de chargement exécute le `DELETE` du run avant l'insertion, y compris pour le premier chargement du run; ces couples correspondent aux quatre chargements initiaux, pas à des rechargements `replace`. Les dernières opérations sont les `append` de FULL. Après elles, les comptages sont `review_ratings=2105948`, `review_tokens=2102875`, `product_terms=12411730`, `product_month_metrics=723301` et `run_log=1` pour FULL.

## 4. Mesures de chargement et tailles HDFS

Chaque durée ci-dessous est une exécution unique du chargement Iceberg, mesurée par le script de lancement. Les tailles sont les premières colonnes de `hdfs dfs -du -s -h` sur les sources HDFS et les chemins de partition Iceberg `/p05/warehouse/<namespace>/<table>/data/run_id=<RUN>`. La réplication du warehouse est réglée à 1.

| Run | Lignes ratings / tokens / MR2 / MR3 | Chargement | Sources ratings / tokens | Sorties MR2 / MR3 | Partitions Iceberg ratings / tokens / terms / monthly |
|---|---:|---:|---:|---:|---:|
| L0 | 12 / 12 / 51 / 9 | 33,49 s | 612 B / 915 B | 1,3 K / 297 B | 1,9 K / 2,0 K / 2,4 K / 2,8 K |
| L1 | 20 168 / 20 125 / 111 078 / 6 964 | 43,49 s | 1,1 M / 2,9 M | 3,4 M / 261,2 K | 408,3 K / 1,1 M / 408,7 K / 31,3 K |
| L2 | 205 047 / 204 741 / 1 226 610 / 71 720 | 48,73 s | 11,0 M / 33,2 M | 38,7 M / 2,6 M | 4,1 M / 12,5 M / 4,0 M / 303,7 K |
| FULL | 2 105 948 / 2 102 875 / 12 411 730 / 723 301 | 86,26 s | 112,5 M / 337,7 M | 403,8 M / 26,5 M | 43,2 M / 127,1 M / 40,2 M / 2,9 M |

Après `hdfs dfs -setrep -R 1 /p05/warehouse`, `hdfs dfs -du -s -h /p05/warehouse` retourne `236.9 M  236.9 M`; `hdfs fsck` indique `Under-replicated blocks: 0 (0.0 %)`. Aucun run n'a été rechargé pour corriger la réplication.

## 5. Limites

Le catalogue Hadoop Iceberg est adapté au cluster de démonstration mais ne fournit pas la coordination d'écritures concurrentes d'un catalogue transactionnel externe. Les tables conservent les sorties des jobs Java MapReduce; Spark SQL ne recalcule ni TF, ni DF, ni TF-IDF, ni les agrégats mensuels. Le Top-K est un classement SQL à l'affichage fondé sur les scores MR2. Le seuil de 20 avis est également un filtre de présentation. Les mesures de durée sont des exécutions uniques et incluent le démarrage de Spark.
