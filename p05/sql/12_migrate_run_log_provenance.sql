-- One-time schema migration for an existing Hadoop-catalog Iceberg warehouse.
ALTER TABLE p05.meta.run_log ADD COLUMNS (
  silver_manifest_sha256 STRING,
  prep_params_sha256 STRING
);
