@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Build.ps1" -Run -NoPause
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" pause
exit /b %RC%
