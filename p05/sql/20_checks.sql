CREATE OR REPLACE TEMPORARY VIEW expected_mr2_l0 (
  parent_asin STRING, term STRING, tf_raw_raw STRING, df_raw STRING, tfidf_raw STRING
) USING csv OPTIONS (
  path 'file:///project/tests/expected/mr2_L0.tsv', sep '\t', header 'false'
);

CREATE OR REPLACE TEMPORARY VIEW expected_mr3_l0 (
  parent_asin STRING, month STRING, review_count_raw STRING, rating_sum_raw STRING,
  rating_avg_raw STRING, low_raw STRING, neutral_raw STRING, high_raw STRING
) USING csv OPTIONS (
  path 'file:///project/tests/expected/mr3_L0.tsv', sep '\t', header 'false'
);

SELECT concat('CHECK|ratings|manifest=', '${REVIEWS_KEPT}',
  '|source=', '${SRC_RATINGS}', '|iceberg=', CAST((
    SELECT COUNT(*) FROM p05.silver.review_ratings WHERE run_id = '${RUN}'
  ) AS STRING)) AS check_line;

SELECT concat('CHECK|tokens|manifest=', '${TEXT_REVIEWS}',
  '|source=', '${SRC_WORD_ROWS}', '|iceberg=', CAST((
    SELECT COUNT(*) FROM p05.silver.review_tokens WHERE run_id = '${RUN}'
  ) AS STRING)) AS check_line;

SELECT concat('CHECK|product_terms|source=', '${SRC_MR2}', '|iceberg=', CAST((
    SELECT COUNT(*) FROM p05.gold.product_terms WHERE run_id = '${RUN}'
  ) AS STRING)) AS check_line;

SELECT concat('CHECK|product_month_metrics|source=', '${SRC_MR3}', '|iceberg=', CAST((
    SELECT COUNT(*) FROM p05.gold.product_month_metrics WHERE run_id = '${RUN}'
  ) AS STRING)) AS check_line;

SELECT concat('CHECK|rating_sum|manifest=', '${REVIEWS_KEPT}', '|iceberg=', CAST((
    SELECT COALESCE(SUM(review_count), 0) FROM p05.gold.product_month_metrics WHERE run_id = '${RUN}'
  ) AS STRING)) AS check_line;

SELECT concat('CHECK|distinct_products|manifest_n=', '${N}', '|iceberg=', CAST((
    SELECT COUNT(DISTINCT parent_asin) FROM p05.gold.product_terms WHERE run_id = '${RUN}'
  ) AS STRING)) AS check_line;

SELECT concat('CHECK|invariants|df_gt_n=', CAST((
    SELECT COUNT(*) FROM p05.gold.product_terms WHERE run_id = '${RUN}' AND (df > n OR n != CAST('${N}' AS INT))
  ) AS STRING),
  '|null_ratings=', CAST((SELECT COUNT(*) FROM p05.silver.review_ratings WHERE run_id = '${RUN}' AND
    (review_key IS NULL OR parent_asin IS NULL OR month IS NULL OR rating IS NULL OR run_id IS NULL)) AS STRING),
  '|null_tokens=', CAST((SELECT COUNT(*) FROM p05.silver.review_tokens WHERE run_id = '${RUN}' AND
    (review_key IS NULL OR parent_asin IS NULL OR tokens IS NULL OR run_id IS NULL)) AS STRING),
  '|null_terms=', CAST((SELECT COUNT(*) FROM p05.gold.product_terms WHERE run_id = '${RUN}' AND
    (parent_asin IS NULL OR term IS NULL OR tf_raw IS NULL OR df IS NULL OR n IS NULL OR tfidf IS NULL OR run_id IS NULL)) AS STRING),
  '|null_months=', CAST((SELECT COUNT(*) FROM p05.gold.product_month_metrics WHERE run_id = '${RUN}' AND
    (parent_asin IS NULL OR month IS NULL OR review_count IS NULL OR rating_sum IS NULL OR rating_avg IS NULL OR low_count IS NULL OR neutral_count IS NULL OR high_count IS NULL OR run_id IS NULL)) AS STRING),
  '|null_run_log=', CAST((SELECT COUNT(*) FROM p05.meta.run_log WHERE run_id = '${RUN}' AND
    (run_id IS NULL OR loaded_at IS NULL OR n_products IS NULL OR reviews_kept IS NULL OR reviews_with_tokens IS NULL OR tokens_total IS NULL OR silver_path IS NULL OR mr2_path IS NULL OR mr3_path IS NULL OR silver_manifest_sha256 IS NULL OR prep_params_sha256 IS NULL)) AS STRING),
  '|bad_avg=', CAST((SELECT COUNT(*) FROM p05.gold.product_month_metrics WHERE run_id = '${RUN}' AND (rating_avg < 1 OR rating_avg > 5)) AS STRING),
  '|bad_classes=', CAST((SELECT COUNT(*) FROM p05.gold.product_month_metrics WHERE run_id = '${RUN}' AND (low_count + neutral_count + high_count != review_count)) AS STRING)) AS check_line;

SELECT concat('CHECK|L0_EXCEPT|mr2_actual_only=',
  CASE WHEN '${RUN}' = 'L0' THEN CAST((SELECT COUNT(*) FROM (
    SELECT parent_asin, term, tf_raw, df, n, tfidf
    FROM p05.gold.product_terms WHERE run_id = 'L0'
    EXCEPT
    SELECT parent_asin, term, CAST(tf_raw_raw AS INT), CAST(df_raw AS INT),
           CAST('${N}' AS INT), CAST(tfidf_raw AS DECIMAL(12,6))
    FROM expected_mr2_l0
  )) AS STRING) ELSE 'SKIP' END,
  '|mr2_expected_only=',
  CASE WHEN '${RUN}' = 'L0' THEN CAST((SELECT COUNT(*) FROM (
    SELECT parent_asin, term, CAST(tf_raw_raw AS INT), CAST(df_raw AS INT),
           CAST('${N}' AS INT), CAST(tfidf_raw AS DECIMAL(12,6))
    FROM expected_mr2_l0
    EXCEPT
    SELECT parent_asin, term, tf_raw, df, n, tfidf
    FROM p05.gold.product_terms WHERE run_id = 'L0'
  )) AS STRING) ELSE 'SKIP' END,
  '|mr3_actual_only=',
  CASE WHEN '${RUN}' = 'L0' THEN CAST((SELECT COUNT(*) FROM (
    SELECT parent_asin, month, review_count, rating_sum, rating_avg, low_count, neutral_count, high_count
    FROM p05.gold.product_month_metrics WHERE run_id = 'L0'
    EXCEPT
    SELECT parent_asin, month, CAST(review_count_raw AS INT), CAST(rating_sum_raw AS INT),
           CAST(rating_avg_raw AS DECIMAL(9,6)), CAST(low_raw AS INT), CAST(neutral_raw AS INT), CAST(high_raw AS INT)
    FROM expected_mr3_l0
  )) AS STRING) ELSE 'SKIP' END,
  '|mr3_expected_only=',
  CASE WHEN '${RUN}' = 'L0' THEN CAST((SELECT COUNT(*) FROM (
    SELECT parent_asin, month, CAST(review_count_raw AS INT), CAST(rating_sum_raw AS INT),
           CAST(rating_avg_raw AS DECIMAL(9,6)), CAST(low_raw AS INT), CAST(neutral_raw AS INT), CAST(high_raw AS INT)
    FROM expected_mr3_l0
    EXCEPT
    SELECT parent_asin, month, review_count, rating_sum, rating_avg, low_count, neutral_count, high_count
    FROM p05.gold.product_month_metrics WHERE run_id = 'L0'
  )) AS STRING) ELSE 'SKIP' END) AS check_line;
