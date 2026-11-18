@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo CardioFat AI: the .venv Python environment is missing.
    echo See docs\training\LOCAL_APPLICATION_TEST_GUIDE.md for environment setup.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" "%~dp0run_cardiofat.py" %*
if errorlevel 1 (
    echo CardioFat AI could not start. Read the error above.
    pause
    exit /b 1
)
