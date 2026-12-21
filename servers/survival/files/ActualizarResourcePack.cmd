@echo off
cd /d "%~dp0"
python ActualizarResourcePack.py
if errorlevel 1 pause
