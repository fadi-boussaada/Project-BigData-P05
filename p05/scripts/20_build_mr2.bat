@echo off
rem P05 - Semaine 3 : compile et teste MR2 (Maven, JDK 8) dans un conteneur Docker.
rem Usage (depuis p05) :  scripts\20_build_mr2.bat
rem Resultat : mr\mr2-tfidf\target\p05-mr2-0.1.jar  (visible dans le conteneur namenode sous /project/mr/mr2-tfidf/target/)
docker run --rm -v "%~dp0..\mr\mr2-tfidf:/work" -v p05-m2:/root/.m2 -w /work maven:3.9.9-eclipse-temurin-8 mvn -B -ntp clean package || exit /b 1
echo.
dir "%~dp0..\mr\mr2-tfidf\target\p05-mr2-0.1.jar"
