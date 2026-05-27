@echo off
cd /d "%~dp0"
title Wikipedia x NewspaperArchive

echo ============================================
echo   Wikipedia x NewspaperArchive
echo ============================================
echo.

:: Check for Python
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is not installed on this computer.
    echo.
    echo   1. Open this link in your browser:
    echo      https://www.python.org/downloads/
    echo.
    echo   2. Click the big yellow "Download Python" button
    echo.
    echo   3. Run the installer - IMPORTANT: on the first screen,
    echo      check the box that says "Add Python to PATH"
    echo.
    echo   4. Close this window, then double-click start.bat again
    echo.
    pause
    exit /b
)

:: Install required packages (silent, only downloads what's missing)
echo Setting up... (this may take a minute the first time)
pip install flask anthropic -q --disable-pip-version-check
echo.

:: Load saved API key, or ask for it
if exist .api_key (
    set /p ANTHROPIC_API_KEY=<.api_key
) else (
    echo To analyze clippings, the tool needs your Anthropic API key.
    echo.
    echo   1. Go to: https://console.anthropic.com/
    echo   2. Sign in, then click "API Keys" in the left menu
    echo   3. Click "Create Key", give it any name, copy the key
    echo.
    set /p ANTHROPIC_API_KEY=Paste your API key here and press Enter:
    echo %ANTHROPIC_API_KEY%>.api_key
    echo.
    echo Key saved -- you won't be asked again.
    echo.
)

:: Open browser and start
echo Opening http://localhost:5000 ...
echo (Keep this window open while you use the tool. Close it when done.)
echo.
timeout /t 2 /nobreak >nul
start "" http://localhost:5000
python app.py
pause
