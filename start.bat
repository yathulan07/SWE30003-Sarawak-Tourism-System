@echo off
setlocal
cd /d "%~dp0"
if errorlevel 1 exit /b 1

set "TOURISM_PYTHON="
if exist ".venv\Scripts\python.exe" set "TOURISM_PYTHON=.venv\Scripts\python.exe"
if not defined TOURISM_PYTHON if exist ".venv\bin\python.exe" set "TOURISM_PYTHON=.venv\bin\python.exe"
if not defined TOURISM_PYTHON goto missing_python

"%TOURISM_PYTHON%" start_local.py %*
set "TOURISM_EXIT_CODE=%ERRORLEVEL%"
echo.
if not "%TOURISM_EXIT_CODE%"=="0" echo Startup failed. Read the error above before closing this window.
pause
exit /b %TOURISM_EXIT_CODE%

:missing_python
echo No project Python environment was found in .venv\Scripts or .venv\bin.
echo Open PowerShell in this folder and run: python -m venv .venv
echo Then install requirements.txt using the Python inside the new environment.
echo See docs\integration\DATABASE_AUTH_SETUP.md for the setup steps.
pause
exit /b 1
