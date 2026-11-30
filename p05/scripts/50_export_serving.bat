@echo off
rem Exporte les extraits de restitution depuis Iceberg. Usage : scripts\50_export_serving.bat RUN [replace]
setlocal
if "%~1"=="" (
  echo Usage : scripts\50_export_serving.bat RUN [replace]
  exit /b 1
)
set "RUN=%~1"
python -c "import re,sys; sys.exit(0 if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}',sys.argv[1]) else 1)" "%RUN%"
if errorlevel 1 (
  echo RUN invalide. Utiliser 1 a 64 caracteres alphanumeriques, tirets ou underscores.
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
