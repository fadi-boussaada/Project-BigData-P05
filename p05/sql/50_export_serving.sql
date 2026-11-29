-- Serving extracts are materialized only from the validated Iceberg tables.
INSERT OVERWRITE LOCAL DIRECTORY '${EXPORT_ROOT}/products'
USING csv OPTIONS ('header'='true', 'sep'=',', 'lineSep'='\n', 'encoding'='UTF-8')
SELECT parent_asin,
       SUM(review_count) AS review_count,
       COUNT(*) AS month_count,
       MIN(month) AS first_month,
       MAX(month) AS last_month,
       CAST(SUM(rating_sum) / SUM(review_count) AS DECIMAL(9,6)) AS rating_avg,
       CAST(SUM(low_count) / SUM(review_count) AS DECIMAL(9,6)) AS low_share,
       CAST(SUM(neutral_count) / SUM(review_count) AS DECIMAL(9,6)) AS neutral_share,
       CAST(SUM(high_count) / SUM(review_count) AS DECIMAL(9,6)) AS high_share
FROM p05.gold.product_month_metrics
WHERE run_id = '${RUN}'
GROUP BY parent_asin;

INSERT OVERWRITE LOCAL DIRECTORY '${EXPORT_ROOT}/top_terms'
USING csv OPTIONS ('header'='true', 'sep'=',', 'lineSep'='\n', 'encoding'='UTF-8')
SELECT parent_asin, term_rank AS rank, term, tf_raw, df, n, tfidf
FROM (
  SELECT parent_asin, term, tf_raw, df, n, tfidf,
         ROW_NUMBER() OVER (PARTITION BY parent_asin ORDER BY tfidf DESC, term ASC) AS term_rank
  FROM p05.gold.product_terms
  WHERE run_id = '${RUN}'
) ranked
WHERE term_rank <= 10;

INSERT OVERWRITE LOCAL DIRECTORY '${EXPORT_ROOT}/monthly'
USING csv OPTIONS ('header'='true', 'sep'=',', 'lineSep'='\n', 'encoding'='UTF-8')
SELECT parent_asin, month, review_count, rating_avg, low_count, neutral_count, high_count
FROM p05.gold.product_month_metrics
WHERE run_id = '${RUN}';

INSERT OVERWRITE LOCAL DIRECTORY '${EXPORT_ROOT}/global_monthly'
USING csv OPTIONS ('header'='true', 'sep'=',', 'lineSep'='\n', 'encoding'='UTF-8')
SELECT month, SUM(review_count) AS review_count,
       CAST(SUM(rating_sum) / SUM(review_count) AS DECIMAL(9,6)) AS rating_avg
FROM p05.gold.product_month_metrics
WHERE run_id = '${RUN}'
GROUP BY month;

SELECT concat('CHECK|export_counts|products=', CAST((
  SELECT COUNT(*) FROM (
    SELECT parent_asin FROM p05.gold.product_month_metrics WHERE run_id = '${RUN}' GROUP BY parent_asin
  ) product_rows
) AS STRING), '|top_terms=', CAST((
  SELECT COUNT(*) FROM (
    SELECT ROW_NUMBER() OVER (PARTITION BY parent_asin ORDER BY tfidf DESC, term ASC) AS rn
    FROM p05.gold.product_terms WHERE run_id = '${RUN}'
  ) ranked WHERE rn <= 10
) AS STRING), '|monthly=', CAST((
  SELECT COUNT(*) FROM p05.gold.product_month_metrics WHERE run_id = '${RUN}'
) AS STRING), '|global_monthly=', CAST((
  SELECT COUNT(DISTINCT month) FROM p05.gold.product_month_metrics WHERE run_id = '${RUN}'
) AS STRING)) AS check_line;

SELECT concat('CHECK|run_info|run_id=', run_id, '|n_products=', CAST(n_products AS STRING),
  '|reviews_kept=', CAST(reviews_kept AS STRING), '|reviews_with_tokens=', CAST(reviews_with_tokens AS STRING),
  '|tokens_total=', CAST(tokens_total AS STRING)) AS check_line
FROM p05.meta.run_log WHERE run_id = '${RUN}';

SELECT concat('CHECK|run_dates|first_month=', COALESCE(MIN(month), ''),
  '|last_month=', COALESCE(MAX(month), '')) AS check_line
FROM p05.gold.product_month_metrics WHERE run_id = '${RUN}';
