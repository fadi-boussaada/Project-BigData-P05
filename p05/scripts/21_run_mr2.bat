@echo off
rem P05 - Semaine 3 : lance MR2 (TF-IDF) sur la sortie MR1 d'un run et exporte le resultat pour verification.
rem Usage (depuis p05) :  scripts\21_run_mr2.bat L0
rem                       scripts\21_run_mr2.bat FULL 2        (2 reducers au lieu de 1)
rem Entree : /p05/gold/mr1_product_tf/<RUN>   Sortie : /p05/gold/mr2_tfidf/<RUN>
rem N (produits avec tokens) est lu dans data\silver\<RUN>\manifest.json : jamais saisi a la main.
rem Hadoop refuse d'ecraser une sortie existante : supprimer d'abord avec
rem   docker compose -f docker\docker-compose.yml exec -T namenode hdfs dfs -rm -r /p05/gold/mr2_tfidf/<RUN>
if "%1"=="" (
  echo Usage : scripts\21_run_mr2.bat NOM_DU_RUN [nombre_de_reducers]
  exit /b 1
)
set RUN=%1
set "DCF=%~dp0..\docker\docker-compose.yml"
set OPTS=
if not "%2"=="" set "OPTS=-Dmapreduce.job.reduces=%2"
set N=
for /f "usebackq delims=" %%i in (`python "%~dp0manifest_get.py" "%~dp0..\data\silver\%RUN%\manifest.json" counts.N_products_with_tokens`) do set N=%%i
if "%N%"=="" (
  echo Erreur : impossible de lire N dans data\silver\%RUN%\manifest.json
  exit /b 1
)
echo N = %N%
set OUT=/p05/gold/mr2_tfidf/%RUN%
set EXPORT=%~dp0..\data\gold_check\mr2_%RUN%.tsv
docker compose -f "%DCF%" exec -T namenode hdfs dfs -mkdir -p /p05/gold/mr2_tfidf || exit /b 1
docker compose -f "%DCF%" exec -T namenode hadoop jar /project/mr/mr2-tfidf/target/p05-mr2-0.1.jar tn.isima.p05.mr2.Mr2Driver -Dp05.mr2.N=%N% %OPTS% /p05/gold/mr1_product_tf/%RUN% %OUT% || exit /b 1
echo.
echo == Sortie HDFS ==
docker compose -f "%DCF%" exec -T namenode hdfs dfs -ls -h %OUT%
if not exist "%~dp0..\data\gold_check" mkdir "%~dp0..\data\gold_check"
docker compose -f "%DCF%" exec -T namenode bash -c "hdfs dfs -cat %OUT%/part-r-*" > "%EXPORT%"
echo Export local : %EXPORT%
