@echo off
rem Lance l'application de restitution depuis les extraits locaux.
setlocal
set "APP=%~dp0..\app\streamlit_app.py"
set "VENV=%~dp0..\.venv\Scripts\streamlit.exe"
if not exist "%VENV%" (
  echo Environnement absent. Creer p05\.venv et installer requirements.txt avant le lancement.
  exit /b 1
)
"%VENV%" run "%APP%"
endlocal
