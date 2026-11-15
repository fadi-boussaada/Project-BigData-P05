@echo off
rem P05 - Semaine 2 : test Spark SQL + Iceberg sur HDFS (necessite que les containers Hadoop tournent).
rem Usage (depuis p05) :  scripts\07_iceberg_compat.bat
rem 1er lancement : telecharge l'image Spark (~1 Go) et le jar Iceberg (quelques minutes).
pushd "%~dp0.."
docker run --rm --network docker_default -v "%cd%:/project" apache/spark:3.5.3 /opt/spark/bin/spark-sql ^
  --driver-memory 1g ^
  --conf spark.jars.ivy=/tmp/.ivy ^
  --packages org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.6.1 ^
  --conf spark.sql.extensions=org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions ^
  --conf spark.sql.catalog.p05=org.apache.iceberg.spark.SparkCatalog ^
  --conf spark.sql.catalog.p05.type=hadoop ^
  --conf spark.sql.catalog.p05.warehouse=hdfs://namenode:8020/p05/warehouse ^
  -f /project/sql/00_compat_test.sql
popd
