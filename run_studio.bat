@echo off
setlocal
cd /d "%~dp0"

set "VENV_PY=%~dp0.venv\Scripts\python.exe"

if not exist "%VENV_PY%" (
    echo [ERROR] Python virtual environment not found at:
    echo         %VENV_PY%
    echo.
    echo Please run the setup commands first:
    echo   python -m venv .venv
    echo   .\.venv\Scripts\python.exe -m pip install -e ".[ui,dev]"
    echo.
    pause
    exit /b 1
)

"%VENV_PY%" -m app.main %*
if errorlevel 1 (
    echo.
    echo [ERROR] REDMI WATCH FACE STUDIO exited with an error.
    pause
    exit /b 1
)
