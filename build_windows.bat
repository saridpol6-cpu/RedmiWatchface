@echo off
setlocal
cd /d "%~dp0"
set "VENV_PY=%~dp0.venv\Scripts\python.exe"
if not exist "%VENV_PY%" (
    echo [ERROR] Python virtualenv not found at .venv\Scripts\python.exe
    echo Please run: python -m venv .venv ^&^& .venv\Scripts\python.exe -m pip install -e ".[ble,ui,dev,packaging]"
    exit /b 1
)
"%VENV_PY%" scripts\build_exe.py %*
exit /b %ERRORLEVEL%
