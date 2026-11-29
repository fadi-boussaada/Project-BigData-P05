@echo off
rem Exporte les extraits de restitution depuis Iceberg. Usage : scripts\50_export_serving.bat RUN [replace]
setlocal
if "%~1"=="" (
  echo Usage : scripts\50_export_serving.bat RUN [replace]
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
  set "REPLACE=replace"
)
set "DCF=%~dp0..\docker\docker-compose.yml"
docker compose -f "%DCF%" exec -T namenode hdfs dfs -test -e /p05/warehouse || exit /b 1
python "%~dp050_export_serving.py" "%RUN%" %REPLACE%
if errorlevel 1 exit /b 1
endlocal
