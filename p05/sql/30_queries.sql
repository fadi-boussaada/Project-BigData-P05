-- Q1: classements de termes calculés par MR2 ; le seuil ne sert qu'à l'affichage.
WITH product_review_totals AS (
  SELECT parent_asin, SUM(review_count) AS product_reviews
  FROM p05.gold.product_month_metrics
  WHERE run_id = '${RUN}'
  GROUP BY parent_asin
), ranked_terms AS (
  SELECT pt.parent_asin, pt.term, pt.tf_raw, pt.df, pt.n, pt.tfidf,
         pr.product_reviews,
         ROW_NUMBER() OVER (PARTITION BY pt.parent_asin ORDER BY pt.tfidf DESC, pt.term ASC) AS rn
  FROM p05.gold.product_terms pt
  JOIN product_review_totals pr ON pr.parent_asin = pt.parent_asin
  WHERE pt.run_id = '${RUN}' AND pr.product_reviews >= CAST('${MIN_REVIEWS}' AS BIGINT)
)
SELECT concat_ws('|', 'Q1', parent_asin, CAST(rn AS STRING), term, CAST(tf_raw AS STRING),
                 CAST(df AS STRING), CAST(n AS STRING), CAST(tfidf AS STRING),
                 CAST(product_reviews AS STRING)) AS result
FROM ranked_terms
WHERE rn <= CAST('${K}' AS INT)
ORDER BY parent_asin, rn;

-- Q2 columns after the marker: parent_asin, month, product_review_count,
-- product_rating_avg, product_low_volume, global_review_count, global_rating_avg,
-- global_low_volume. The default product has the most reviews (ASIN breaks ties).
-- Months come from observed global MR3 rows only: no global-review month is zero-filled.
-- Product count/average/flag are NULL where the selected product has no row for that month.
-- Both low-volume flags only label months; they do not filter months out.
WITH ranked_products AS (
  SELECT parent_asin,
         ROW_NUMBER() OVER (ORDER BY SUM(review_count) DESC, parent_asin ASC) AS rn
  FROM p05.gold.product_month_metrics
  WHERE run_id = '${RUN}'
  GROUP BY parent_asin
), selected_product AS (
  SELECT COALESCE(NULLIF('${PRODUCT_ID}', ''),
                  MAX(CASE WHEN rn = 1 THEN parent_asin END)) AS parent_asin
  FROM ranked_products
), global_month AS (
  SELECT month, SUM(review_count) AS global_review_count,
         CAST(SUM(rating_sum) / SUM(review_count) AS DECIMAL(9,6)) AS global_rating_avg
  FROM p05.gold.product_month_metrics
  WHERE run_id = '${RUN}'
  GROUP BY month
), product_month AS (
  SELECT m.parent_asin, m.month, m.review_count, m.rating_avg
  FROM p05.gold.product_month_metrics m
  CROSS JOIN selected_product p
  WHERE m.run_id = '${RUN}' AND m.parent_asin = p.parent_asin
)
SELECT concat_ws('|', 'Q2', p.parent_asin, g.month,
                 COALESCE(CAST(pm.review_count AS STRING), 'NULL'),
                 COALESCE(CAST(pm.rating_avg AS STRING), 'NULL'),
                 CASE WHEN pm.review_count IS NULL THEN 'NULL'
                      WHEN pm.review_count < CAST('${LOW_VOLUME_THRESHOLD}' AS BIGINT) THEN 'true'
                      ELSE 'false' END,
                 CAST(g.global_review_count AS STRING), CAST(g.global_rating_avg AS STRING),
                 CASE WHEN g.global_review_count < CAST('${LOW_VOLUME_THRESHOLD}' AS BIGINT) THEN 'true' ELSE 'false' END) AS result
FROM global_month g
CROSS JOIN selected_product p
LEFT JOIN product_month pm ON pm.parent_asin = p.parent_asin AND pm.month = g.month
ORDER BY g.month;

-- Q3: parts des trois classes pour les vingt produits les plus évalués.
WITH product_totals AS (
  SELECT parent_asin, SUM(review_count) AS review_count,
         SUM(low_count) AS low_count, SUM(neutral_count) AS neutral_count, SUM(high_count) AS high_count
  FROM p05.gold.product_month_metrics
  WHERE run_id = '${RUN}'
  GROUP BY parent_asin
)
SELECT concat_ws('|', 'Q3', parent_asin, CAST(review_count AS STRING),
                 CAST(CAST(low_count / review_count AS DECIMAL(9,6)) AS STRING),
                 CAST(CAST(neutral_count / review_count AS DECIMAL(9,6)) AS STRING),
                 CAST(CAST(high_count / review_count AS DECIMAL(9,6)) AS STRING)) AS result
FROM product_totals
ORDER BY review_count DESC, parent_asin ASC
LIMIT 20;

-- Q4: preuve des snapshots et de leur historique Iceberg.
SELECT concat_ws('|', 'Q4S', 'p05.gold.product_terms', CAST(snapshot_id AS STRING), operation,
                 CAST(committed_at AS STRING)) AS result
FROM p05.gold.product_terms.snapshots
ORDER BY committed_at DESC
LIMIT 10;

SELECT concat_ws('|', 'Q4H', 'p05.gold.product_terms', CAST(snapshot_id AS STRING),
                 CAST(parent_id AS STRING), CAST(is_current_ancestor AS STRING),
                 CAST(made_current_at AS STRING)) AS result
FROM p05.gold.product_terms.history
ORDER BY made_current_at DESC
LIMIT 10;
