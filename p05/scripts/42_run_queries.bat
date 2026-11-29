@echo off
rem Lance les requetes Iceberg et conserve les resultats dans data\gold_check\.
if "%~1"=="" (
  echo Usage : scripts\42_run_queries.bat RUN
  exit /b 1
)
set "RUN=%~1"
set "DCF=%~dp0..\docker\docker-compose.yml"
if /i not "%RUN%"=="L0" if /i not "%RUN%"=="L1" if /i not "%RUN%"=="L2" if /i not "%RUN%"=="FULL" (
  echo RUN invalide. Valeurs acceptees : L0, L1, L2, FULL
  exit /b 1
)
docker compose -f "%DCF%" exec -T namenode hdfs dfs -test -e /p05/warehouse || exit /b 1
if /i "%RUN%"=="L0" python "%~dp043_build_expected_l0_queries.py" || exit /b 1
python "%~dp042_run_queries.py" "%RUN%"
if errorlevel 1 exit /b 1
