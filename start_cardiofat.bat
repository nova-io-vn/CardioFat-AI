@echo off
setlocal
cd /d "%~dp0" || goto failed

set "CARDIOFAT_PYTHON=.venv\Scripts\python.exe"
if exist "%CARDIOFAT_PYTHON%" goto check_environment

echo Creating the CardioFat AI environment...
py -3.12 -c "import struct,sys; sys.exit(struct.calcsize('P') != 8)" >nul 2>&1
if not errorlevel 1 (
    py -3.12 -m venv .venv
    if errorlevel 1 goto failed
    goto check_environment
)
python -c "import struct,sys; sys.exit(sys.version_info[:2] != (3,12) or struct.calcsize('P') != 8)" >nul 2>&1
if errorlevel 1 goto needs_python
python -m venv .venv
if errorlevel 1 goto failed

:check_environment
"%CARDIOFAT_PYTHON%" -c "import struct,sys; sys.exit(sys.version_info[:2] != (3,12) or struct.calcsize('P') != 8)" >nul 2>&1
if errorlevel 1 (
    echo The existing .venv is not a working 64-bit Python 3.12 environment.
    echo Move it aside and run this launcher again with 64-bit Python 3.12 installed.
    goto failed
)
"%CARDIOFAT_PYTHON%" run_cardiofat.py --check-setup >nul 2>&1
if errorlevel 1 (
    where git >nul 2>&1
    if errorlevel 1 (
        echo Git must be on PATH to install the pinned nnU-Net package.
        goto failed
    )
    "%CARDIOFAT_PYTHON%" -m pip --version >nul 2>&1
    if errorlevel 1 (
        "%CARDIOFAT_PYTHON%" -m ensurepip
        if errorlevel 1 goto failed
    )
    echo Installing dependencies from requirements.txt. Internet access is required.
    "%CARDIOFAT_PYTHON%" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
    "%CARDIOFAT_PYTHON%" run_cardiofat.py --check-setup
    if errorlevel 1 goto failed
)

"%CARDIOFAT_PYTHON%" run_cardiofat.py %*
if errorlevel 1 goto failed
exit /b 0

:needs_python
echo Install 64-bit Python 3.12, then open this file again.

:failed
echo CardioFat AI could not start. Read the message above and see README.md.
pause
exit /b 1
