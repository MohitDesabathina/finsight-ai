@echo off
cd /d "%~dp0"
set "FINSIGHT_SUITE=%1"
.venv\Scripts\python.exe server.py
exit /b %errorlevel%
