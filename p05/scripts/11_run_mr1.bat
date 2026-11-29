@echo off
rem P05 - Semaine 3 : lance MR1 sur un run silver et exporte le resultat pour verification.
rem Usage (depuis p05) :  scripts\11_run_mr1.bat L0
rem                       scripts\11_run_mr1.bat L1 sans-combiner     (variante sans Combiner, pour comparer)
rem Entree : /p05/silver/<RUN>/tokens   Sortie : /p05/gold/mr1_product_tf/<RUN>  (ou <RUN>_sans_combiner)
rem Hadoop refuse d'ecraser une sortie existante : supprimer d'abord avec
rem   docker compose -f "%DCF%" exec -T namenode hdfs dfs -rm -r /p05/gold/mr1_product_tf/<RUN>
if "%1"=="" (
  echo Usage : scripts\11_run_mr1.bat NOM_DU_RUN [sans-combiner]
  exit /b 1
)
set RUN=%1
set "DCF=%~dp0..\docker\docker-compose.yml"
set OPTS=
set SUFFIX=
if "%2"=="sans-combiner" (
  set "OPTS=-Dp05.mr1.combiner=false"
  set "SUFFIX=_sans_combiner"
)
set OUT=/p05/gold/mr1_product_tf/%RUN%%SUFFIX%
set EXPORT=%~dp0..\data\gold_check\mr1_%RUN%%SUFFIX%.tsv
docker compose -f "%DCF%" exec -T namenode hdfs dfs -mkdir -p /p05/gold/mr1_product_tf || exit /b 1
docker compose -f "%DCF%" exec -T namenode hadoop jar /project/mr/mr1-tf/target/p05-mr1-0.1.jar tn.isima.p05.mr1.Mr1Driver %OPTS% /p05/silver/%RUN%/tokens %OUT% || exit /b 1
echo.
echo == Sortie HDFS ==
docker compose -f "%DCF%" exec -T namenode hdfs dfs -ls -h %OUT%
if not exist "%~dp0..\data\gold_check" mkdir "%~dp0..\data\gold_check"
docker compose -f "%DCF%" exec -T namenode bash -c "hdfs dfs -cat %OUT%/part-r-*" > "%EXPORT%"
echo Export local : %EXPORT%
