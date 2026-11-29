@echo off
setlocal
cd /d "%~dp0"
title AI Auto Test Platform
chcp 65001 >nul

set "PY=%~dp0.venv\Scripts\python.exe"

if exist "%PY%" goto :run

echo [1/3] Python virtual environment not found. Creating .venv ...
py -3 --version >nul 2>nul
if errorlevel 1 (
    python -m venv .venv
) else (
    py -3 -m venv .venv
)
if not exist "%PY%" (
    echo [ERROR] Failed to create .venv. Please install Python 3.10+ and retry.
    pause
    exit /b 1
)

echo [2/3] Installing dependencies. This may take a few minutes ...
"%PY%" -m pip install --upgrade pip
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Dependency installation failed. Check your network and retry.
    pause
    exit /b 1
)

:run
echo [3/3] Starting the platform. The browser will open automatically.
"%PY%" launcher.py
if errorlevel 1 pause
