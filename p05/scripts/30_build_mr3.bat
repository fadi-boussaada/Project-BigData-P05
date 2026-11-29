@echo off
rem P05 - compile et teste MR3 avec Maven et JDK 8 dans Docker.
docker run --rm -v "%~dp0..\mr\mr3-trends:/work" -v p05-m2:/root/.m2 -w /work maven:3.9.9-eclipse-temurin-8 mvn -B -ntp clean package || exit /b 1
echo.
dir "%~dp0..\mr\mr3-trends\target\p05-mr3-0.1.jar"
