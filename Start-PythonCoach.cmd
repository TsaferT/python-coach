@echo off
powershell.exe -NoLogo -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0Start-PythonCoach.ps1"
if errorlevel 1 pause
