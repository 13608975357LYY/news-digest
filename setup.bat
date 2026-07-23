@echo off
chcp 65001 >nul
echo ============================================
echo   News Digest - Setup
echo ============================================
echo.

REM --- Check Python ---
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.10+ required. Install from https://python.org
    pause
    exit /b 1
)
echo [OK] Python found

REM --- Install dependencies ---
echo [1/3] Installing dependencies...
pip install -r requirements.txt --quiet
echo [OK] Done

REM --- Create config if not exists ---
echo [2/3] Setting up config...
if not exist config.yaml (
    copy templates\config.example.yaml config.yaml >nul
    echo [OK] config.yaml created from template - edit your keywords
) else (
    echo [OK] config.yaml exists
)

REM --- Create .env if not exists ---
if not exist .env (
    copy .env.example .env >nul
    echo [OK] .env created from template - add Feishu credentials
) else (
    echo [OK] .env exists
)

REM --- Create output dir ---
echo [3/3] Creating output directory...
if not exist output mkdir output
echo [OK] Ready!

echo.
echo ============================================
echo   Setup complete!
echo   Next:
echo   1. Edit config.yaml - set your topics
echo   2. (Optional) Edit .env - add Feishu creds
echo   3. Run: python main.py
echo ============================================
pause
