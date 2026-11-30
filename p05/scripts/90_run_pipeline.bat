@echo off
rem Lance l'orchestrateur P05. Usage: 90_run_pipeline.bat RUN [--replace] [--sequential]
setlocal
python "%~dp090_run_pipeline.py" %*
exit /b %errorlevel%
