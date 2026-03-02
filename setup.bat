@echo off
cd /d "%~dp0"
set "FINSIGHT_SUITE=%1"
if not defined PYTHON set "PYTHON=python"
"%PYTHON%" -IB setup.py %*
exit /b %errorlevel%
