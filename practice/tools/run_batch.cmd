@echo off
setlocal
cd /d "%~dp0.."
set "PYTHONUTF8=1"
if not defined PRACTICE_PYTHON set "PRACTICE_PYTHON=python"
set "PRACTICE_SCRIPT=tools\run_lab.py"
if /i "%~1"=="verify" set "PRACTICE_SCRIPT=tools\verify_lab.py"
"%PRACTICE_PYTHON%" "%PRACTICE_SCRIPT%"
exit /b %errorlevel%
