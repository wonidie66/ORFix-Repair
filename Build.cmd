@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Build.ps1" -NoPause
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" echo Build failed. Review the console and build\logs.
pause
exit /b %RC%
