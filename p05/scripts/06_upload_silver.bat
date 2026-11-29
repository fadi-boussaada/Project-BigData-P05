@echo off
rem P05 - Semaine 2 : envoie un run silver (data\silver\<RUN>) vers HDFS /p05/silver/<RUN>/
rem Usage (depuis p05) :  scripts\06_upload_silver.bat L1
rem Refuse d'ecraser : si /p05/silver/<RUN> existe deja, l'upload echoue.
if "%1"=="" (
  echo Usage : scripts\06_upload_silver.bat NOM_DU_RUN
  exit /b 1
)
set RUN=%1
set "DCF=%~dp0..\docker\docker-compose.yml"
docker compose -f "%DCF%" exec -T namenode hdfs dfs -mkdir -p /p05/silver || exit /b 1
docker compose -f "%DCF%" exec -T namenode hdfs dfs -mkdir /p05/silver/%RUN% || exit /b 1
docker compose -f "%DCF%" exec -T namenode hdfs dfs -mkdir /p05/silver/%RUN%/tokens /p05/silver/%RUN%/ratings || exit /b 1
docker compose -f "%DCF%" exec -T namenode hdfs dfs -put /project/data/silver/%RUN%/tokens.tsv /p05/silver/%RUN%/tokens/ || exit /b 1
docker compose -f "%DCF%" exec -T namenode hdfs dfs -put /project/data/silver/%RUN%/ratings.tsv /p05/silver/%RUN%/ratings/ || exit /b 1
docker compose -f "%DCF%" exec -T namenode hdfs dfs -put /project/data/silver/%RUN%/manifest.json /p05/silver/%RUN%/ || exit /b 1
echo.
echo == Contenu HDFS ==
docker compose -f "%DCF%" exec -T namenode hdfs dfs -ls -R -h /p05/silver/%RUN%
echo.
echo == Nombre de lignes (a comparer avec le manifest) ==
docker compose -f "%DCF%" exec -T namenode bash -c "hdfs dfs -cat /p05/silver/%RUN%/tokens/tokens.tsv | wc -l"
docker compose -f "%DCF%" exec -T namenode bash -c "hdfs dfs -cat /p05/silver/%RUN%/ratings/ratings.tsv | wc -l"
