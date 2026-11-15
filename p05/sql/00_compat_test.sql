-- P05 - Semaine 2 : test de compatibilite Spark SQL + Iceberg sur HDFS (catalogue Hadoop).
-- Cree une petite table de test, l'interroge, et affiche ses snapshots.
CREATE NAMESPACE IF NOT EXISTS p05.test;
CREATE TABLE IF NOT EXISTS p05.test.compat (id INT, zone STRING) USING iceberg;
INSERT INTO p05.test.compat VALUES (1, 'bronze'), (2, 'silver'), (3, 'gold');
SELECT * FROM p05.test.compat ORDER BY id;
SELECT count(*) AS n_rows FROM p05.test.compat;
SELECT snapshot_id, operation FROM p05.test.compat.snapshots;
