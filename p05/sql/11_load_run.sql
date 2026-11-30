CREATE OR REPLACE TEMPORARY VIEW src_ratings (
  review_key STRING, parent_asin STRING, month STRING, rating_raw STRING
) USING csv OPTIONS (
  path 'hdfs://namenode:8020/p05/silver/${RUN}/ratings/ratings.tsv',
  sep '\t', header 'false'
);

CREATE OR REPLACE TEMPORARY VIEW src_tokens (
  review_key STRING, parent_asin STRING, tokens STRING
) USING csv OPTIONS (
  path 'hdfs://namenode:8020/p05/silver/${RUN}/tokens/tokens.tsv',
  sep '\t', header 'false'
);

CREATE OR REPLACE TEMPORARY VIEW src_mr2 (
  parent_asin STRING, term STRING, tf_raw_raw STRING, df_raw STRING, tfidf_raw STRING
) USING csv OPTIONS (
  path 'hdfs://namenode:8020/p05/gold/mr2_tfidf/${RUN}/part-r-*',
  sep '\t', header 'false'
);

CREATE OR REPLACE TEMPORARY VIEW src_mr3 (
  parent_asin STRING, month STRING, review_count_raw STRING, rating_sum_raw STRING,
  rating_avg_raw STRING, low_raw STRING, neutral_raw STRING, high_raw STRING
) USING csv OPTIONS (
  path 'hdfs://namenode:8020/p05/gold/mr3_product_month/${RUN}/part-r-*',
  sep '\t', header 'false'
);

SELECT concat('CHECK|load_manifest|run=${RUN}|reviews_kept=${REVIEWS_KEPT}|text_reviews=${TEXT_REVIEWS}|words_total=${WORDS_TOTAL}|N=${N}') AS check_line;
SELECT concat('CHECK|load_source_counts|ratings=', CAST((SELECT COUNT(*) FROM src_ratings) AS STRING),
  '|tokens=', CAST((SELECT COUNT(*) FROM src_tokens) AS STRING)) AS check_line;

SELECT assert_true(
  '${REPLACE}' = 'replace' OR (
    (SELECT COUNT(*) FROM p05.silver.review_ratings WHERE run_id = '${RUN}') = 0 AND
    (SELECT COUNT(*) FROM p05.silver.review_tokens WHERE run_id = '${RUN}') = 0 AND
    (SELECT COUNT(*) FROM p05.gold.product_terms WHERE run_id = '${RUN}') = 0 AND
    (SELECT COUNT(*) FROM p05.gold.product_month_metrics WHERE run_id = '${RUN}') = 0 AND
    (SELECT COUNT(*) FROM p05.meta.run_log WHERE run_id = '${RUN}') = 0
  ),
  'run_id already exists; pass replace to delete and reload it'
) AS run_guard;

SELECT assert_true((SELECT COUNT(*) FROM src_ratings) = CAST('${REVIEWS_KEPT}' AS BIGINT),
  'ratings source count differs from manifest') AS ratings_count_guard;

SELECT assert_true((SELECT COUNT(*) FROM src_tokens) = CAST('${TEXT_REVIEWS}' AS BIGINT),
  'tokens source count differs from manifest') AS tokens_count_guard;

SELECT assert_true((SELECT COUNT(*) FROM src_ratings WHERE
    try_cast(rating_raw AS DOUBLE) IS NULL OR
    try_cast(rating_raw AS DOUBLE) < 1 OR try_cast(rating_raw AS DOUBLE) > 5 OR
    try_cast(rating_raw AS DOUBLE) != floor(try_cast(rating_raw AS DOUBLE)) OR
    month NOT RLIKE '^[0-9]{4}-(0[1-9]|1[0-2])$') = 0,
  'silver ratings contain a non-integral rating or invalid month') AS rating_month_guard;

DELETE FROM p05.silver.review_ratings WHERE run_id = '${RUN}';
DELETE FROM p05.silver.review_tokens WHERE run_id = '${RUN}';
DELETE FROM p05.gold.product_terms WHERE run_id = '${RUN}';
DELETE FROM p05.gold.product_month_metrics WHERE run_id = '${RUN}';
DELETE FROM p05.meta.run_log WHERE run_id = '${RUN}';

INSERT INTO p05.silver.review_ratings
SELECT review_key, parent_asin, month,
       CAST(CAST(rating_raw AS DOUBLE) AS INT), '${RUN}'
FROM src_ratings;

INSERT INTO p05.silver.review_tokens
SELECT review_key, parent_asin, tokens, '${RUN}'
FROM src_tokens;

INSERT INTO p05.gold.product_terms
SELECT parent_asin, term, CAST(tf_raw_raw AS INT), CAST(df_raw AS INT),
       CAST('${N}' AS INT), CAST(tfidf_raw AS DECIMAL(12,6)), '${RUN}'
FROM src_mr2;

INSERT INTO p05.gold.product_month_metrics
SELECT parent_asin, month, CAST(review_count_raw AS INT), CAST(rating_sum_raw AS INT),
       CAST(rating_avg_raw AS DECIMAL(9,6)), CAST(low_raw AS INT),
       CAST(neutral_raw AS INT), CAST(high_raw AS INT), '${RUN}'
FROM src_mr3;

INSERT INTO p05.meta.run_log
  (run_id, loaded_at, n_products, reviews_kept, reviews_with_tokens,
   tokens_total, silver_path, mr2_path, mr3_path,
   silver_manifest_sha256, prep_params_sha256)
SELECT '${RUN}', current_timestamp(), CAST('${N}' AS INT),
       CAST('${REVIEWS_KEPT}' AS BIGINT), CAST('${TEXT_REVIEWS}' AS BIGINT),
       CAST('${WORDS_TOTAL}' AS BIGINT),
       '/p05/silver/${RUN}', '/p05/gold/mr2_tfidf/${RUN}',
       '/p05/gold/mr3_product_month/${RUN}',
       '${SILVER_MANIFEST_SHA256}', '${PREP_PARAMS_SHA256}';
