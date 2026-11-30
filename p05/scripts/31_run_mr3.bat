@echo off
rem Lance MR3 puis exporte le resultat vers data\gold_check\mr3_<RUN>.tsv.
if "%1"=="" (
  echo Usage : scripts\31_run_mr3.bat NOM_DU_RUN [sans-combiner]
  exit /b 1
)
set "RUN=%1"
set "DCF=%~dp0..\docker\docker-compose.yml"
set "OPTS="
set "SUFFIX="
if "%2"=="sans-combiner" (
  set "OPTS=-Dp05.mr3.combiner=false"
  set "SUFFIX=_sans_combiner"
)
set "OUT=/p05/gold/mr3_product_month/%RUN%%SUFFIX%"
set "EXPORT=%~dp0..\data\gold_check\mr3_%RUN%%SUFFIX%.tsv"
set "LOG=%~dp0..\data\gold_check\mr3_%RUN%%SUFFIX%.log"
if not exist "%~dp0..\data\gold_check" mkdir "%~dp0..\data\gold_check"
rem Hadoop refuse d'ecraser une sortie existante. Pour la supprimer explicitement :
rem docker compose -f "%DCF%" exec -T namenode hdfs dfs -rm -r /p05/gold/mr3_product_month/<RUN>
docker compose -f "%DCF%" exec -T namenode hdfs dfs -mkdir -p /p05/gold/mr3_product_month || exit /b 1
docker compose -f "%DCF%" exec -T namenode hadoop jar /project/mr/mr3-trends/target/p05-mr3-0.1.jar tn.isima.p05.mr3.Mr3Driver %OPTS% /p05/silver/%RUN%/ratings %OUT% > "%LOG%" 2>&1
if errorlevel 1 (
  findstr /i "records shuffle BAD_RECORDS Exception" "%LOG%"
  echo Echec Hadoop. Journal complet : %LOG%
  exit /b 1
)
echo == Compteurs Hadoop pertinents ==
findstr /i "records shuffle spilled cpu peak memory duration BAD_RECORDS successfully Exception" "%LOG%"
if not exist "%~dp0..\data\gold_check" mkdir "%~dp0..\data\gold_check"
docker compose -f "%DCF%" exec -T namenode bash -c "hdfs dfs -cat %OUT%/part-r-*" > "%EXPORT%" || exit /b 1
echo Export local : %EXPORT%
echo Journal : %LOG%
