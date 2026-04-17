@echo off
cd /d "%~dp0"
set "FINSIGHT_SUITE=%1"
.venv\Scripts\python.exe -m pytest -q -o cache_dir=.runtime/pytest
exit /b %errorlevel%
