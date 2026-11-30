UPDATE p05.meta.run_log
SET silver_manifest_sha256 = '${SILVER_MANIFEST_SHA256}',
    prep_params_sha256 = '${PREP_PARAMS_SHA256}'
WHERE run_id = '${RUN}';

SELECT assert_true((SELECT COUNT(*) FROM p05.meta.run_log WHERE run_id = '${RUN}'
  AND silver_manifest_sha256 = '${SILVER_MANIFEST_SHA256}'
  AND prep_params_sha256 = '${PREP_PARAMS_SHA256}') = 1,
  'run_log provenance backfill must update exactly one row') AS backfill_guard;

SELECT concat('CHECK|run_log_backfill|run=${RUN}|rows=', CAST((
  SELECT COUNT(*) FROM p05.meta.run_log
  WHERE run_id = '${RUN}' AND silver_manifest_sha256 = '${SILVER_MANIFEST_SHA256}'
    AND prep_params_sha256 = '${PREP_PARAMS_SHA256}'
) AS STRING)) AS check_line;
