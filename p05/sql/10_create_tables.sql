CREATE NAMESPACE IF NOT EXISTS p05.silver;
CREATE NAMESPACE IF NOT EXISTS p05.gold;
CREATE NAMESPACE IF NOT EXISTS p05.meta;

CREATE TABLE IF NOT EXISTS p05.silver.review_ratings (
  review_key STRING,
  parent_asin STRING,
  month STRING,
  rating INT,
  run_id STRING
) USING iceberg
PARTITIONED BY (run_id);

CREATE TABLE IF NOT EXISTS p05.silver.review_tokens (
  review_key STRING,
  parent_asin STRING,
  tokens STRING,
  run_id STRING
) USING iceberg
PARTITIONED BY (run_id);

CREATE TABLE IF NOT EXISTS p05.gold.product_terms (
  parent_asin STRING,
  term STRING,
  tf_raw INT,
  df INT,
  n INT,
  tfidf DECIMAL(12,6),
  run_id STRING
) USING iceberg
PARTITIONED BY (run_id);

CREATE TABLE IF NOT EXISTS p05.gold.product_month_metrics (
  parent_asin STRING,
  month STRING,
  review_count INT,
  rating_sum INT,
  rating_avg DECIMAL(9,6),
  low_count INT,
  neutral_count INT,
  high_count INT,
  run_id STRING
) USING iceberg
PARTITIONED BY (run_id);

CREATE TABLE IF NOT EXISTS p05.meta.run_log (
  run_id STRING,
  loaded_at TIMESTAMP,
  n_products INT,
  reviews_kept BIGINT,
  reviews_with_tokens BIGINT,
  tokens_total BIGINT,
  silver_path STRING,
  mr2_path STRING,
  mr3_path STRING,
  silver_manifest_sha256 STRING,
  prep_params_sha256 STRING
) USING iceberg;
