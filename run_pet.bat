@echo off
cd /d "%~dp0"
set PYTHONPATH=app
start "" "%~dp0.venv\Scripts\pythonw.exe" app\enhanced.py
