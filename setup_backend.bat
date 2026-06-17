@echo off
title WAIFU Backend Bootstrap Installer
echo ==================================================
echo   Bootstrapping Waifu Companion Windows Backend
echo ==================================================
echo:

:: 1. Verify python is installed
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python was not found in your PATH!
    echo Please download and install Python 3.10+ and tick 'Add Python to PATH' during installation.
    pause
    exit /b 1
)

:: 2. Pip install dependencies
echo [Step 1/3] Installing python dependencies from requirements.txt...
pip install -r laptop/requirements.txt
if %errorlevel% neq 0 (
    echo [WARNING] Some dependencies failed to install! Attempting to proceed...
) else (
    echo [PASS] All package requirements successfully installed.
)
echo:

:: 3. Setup config.json from template
echo [Step 2/3] Checking config.json...
if not exist laptop\config.json (
    echo [INFO] config.json not found. Creating default config from template...
    copy laptop\config.json.template laptop\config.json
    echo [PASS] Created laptop/config.json
) else (
    echo [INFO] config.json already exists. Skipping copy.
)
echo:

:: 4. Run environment validation diagnostics
echo [Step 3/3] Running environment validation diagnostics...
python laptop/validate_env.py
if %errorlevel% neq 0 (
    echo:
    echo [WARNING] Environment validation reported issues. Please resolve them before booting server.py.
    pause
    exit /b 1
) else (
    echo:
    echo [SUCCESS] Backend environment is fully set up and ready to run!
    echo:
    echo Launching WAIFU System Monitor and Control Hub...
    python laptop/log_panel.py
)
echo:

exit /b 0
