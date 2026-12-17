@echo off
set "APP_DIR=d:\ChatGPT\codex-bailong-desktop-pet"
if exist "%~dp0.venv\Scripts\pythonw.exe" set "APP_DIR=%~dp0"
cd /d "%APP_DIR%"
set "PYTHONPATH=%APP_DIR%\app"
start "" "%APP_DIR%\.venv\Scripts\pythonw.exe" app\enhanced.py
