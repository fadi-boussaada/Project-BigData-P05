@echo off
rem Lance les tests Python, Maven et comparaisons L0 depuis p05.
setlocal
set "ROOT=%~dp0.."
cd /d "%ROOT%" || exit /b 1
set "PY=%ROOT%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
set "FAILED=0"

echo == Tests Python ==
"%PY%" -m unittest tests.test_prepare tests.test_app_logic -v || set "FAILED=1"
echo == Tests Maven MR1 ==
call scripts\10_build_mr1.bat || set "FAILED=1"
echo == Tests Maven MR2 ==
call scripts\20_build_mr2.bat || set "FAILED=1"
echo == Tests Maven MR3 ==
call scripts\30_build_mr3.bat || set "FAILED=1"
echo == Comparaisons L0 ==
"%PY%" scripts\12_check_mr1.py data\silver\L0 data\gold_check\mr1_L0.tsv || set "FAILED=1"
"%PY%" scripts\22_check_mr2.py data\silver\L0 data\gold_check\mr1_L0.tsv data\gold_check\mr2_L0.tsv || set "FAILED=1"
"%PY%" scripts\32_check_mr3.py data\silver\L0 data\gold_check\mr3_L0.tsv --expected tests\expected\mr3_L0.tsv || set "FAILED=1"
call scripts\42_run_queries.bat L0 || set "FAILED=1"

if "%FAILED%"=="1" exit /b 1
echo RESULTAT: SUITE VALIDE
exit /b 0
