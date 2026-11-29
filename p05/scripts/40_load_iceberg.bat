@echo off
rem Charge les sorties MapReduce d'un run dans Iceberg. Usage : scripts\40_load_iceberg.bat L0 [replace]
if "%~1"=="" (
  echo Usage : scripts\40_load_iceberg.bat RUN [replace]
  exit /b 1
)
set "RUN=%~1"
if /i not "%RUN%"=="L0" if /i not "%RUN%"=="L1" if /i not "%RUN%"=="L2" if /i not "%RUN%"=="FULL" (
  echo RUN invalide. Valeurs acceptees : L0, L1, L2, FULL
  exit /b 1
)
set "REPLACE="
if not "%~2"=="" (
  if /i not "%~2"=="replace" (
    echo Le second argument doit etre le mot replace.
    exit /b 1
  )
  set "REPLACE=--replace"
)
set "DCF=%~dp0..\docker\docker-compose.yml"
set "MANIFEST=%~dp0..\data\silver\%RUN%\manifest.json"
set "N="
set "REVIEWS_KEPT="
set "REVIEWS_WITH_TOKENS="
set "TOKENS_TOTAL="
for /f "usebackq delims=" %%i in (`python "%~dp0manifest_get.py" "%MANIFEST%" counts.N_products_with_tokens`) do set "N=%%i"
for /f "usebackq delims=" %%i in (`python "%~dp0manifest_get.py" "%MANIFEST%" counts.reviews_kept`) do set "REVIEWS_KEPT=%%i"
for /f "usebackq delims=" %%i in (`python "%~dp0manifest_get.py" "%MANIFEST%" counts.reviews_with_tokens`) do set "REVIEWS_WITH_TOKENS=%%i"
for /f "usebackq delims=" %%i in (`python "%~dp0manifest_get.py" "%MANIFEST%" counts.tokens_total`) do set "TOKENS_TOTAL=%%i"
if "%N%"=="" exit /b 1
if "%REVIEWS_KEPT%"=="" exit /b 1
if "%REVIEWS_WITH_TOKENS%"=="" exit /b 1
if "%TOKENS_TOTAL%"=="" exit /b 1
docker compose -f "%DCF%" exec -T namenode hdfs dfs -test -e /p05/silver/%RUN%/ratings/ratings.tsv || exit /b 1
docker compose -f "%DCF%" exec -T namenode hdfs dfs -test -e /p05/silver/%RUN%/tokens/tokens.tsv || exit /b 1
docker compose -f "%DCF%" exec -T namenode hdfs dfs -test -e /p05/gold/mr2_tfidf/%RUN% || exit /b 1
docker compose -f "%DCF%" exec -T namenode hdfs dfs -test -e /p05/gold/mr3_product_month/%RUN% || exit /b 1
python "%~dp0iceberg_spark.py" load --run "%RUN%" --n "%N%" --reviews-kept "%REVIEWS_KEPT%" --reviews-with-tokens "%REVIEWS_WITH_TOKENS%" --tokens-total "%TOKENS_TOTAL%" %REPLACE%
if errorlevel 1 exit /b 1
