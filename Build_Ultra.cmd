@echo off
setlocal
set "ORFIX_BUILD_PROFILE=ultra"
call "%~dp0Build.cmd"
exit /b %ERRORLEVEL%
