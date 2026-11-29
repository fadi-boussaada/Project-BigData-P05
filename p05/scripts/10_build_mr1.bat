@echo off
rem P05 - Semaine 3 : compile et teste MR1 (Maven, JDK 8) dans un conteneur Docker.
rem Usage (depuis p05) :  scripts\10_build_mr1.bat
rem Resultat : mr\mr1-tf\target\p05-mr1-0.1.jar  (visible dans le conteneur namenode sous /project/mr/mr1-tf/target/)
rem Le volume Docker "p05-m2" garde les dependances Maven telechargees (les builds suivants sont rapides).
docker run --rm -v "%~dp0..\mr\mr1-tf:/work" -v p05-m2:/root/.m2 -w /work maven:3.9.9-eclipse-temurin-8 mvn -B -ntp clean package || exit /b 1
echo.
dir "%~dp0..\mr\mr1-tf\target\p05-mr1-0.1.jar"
