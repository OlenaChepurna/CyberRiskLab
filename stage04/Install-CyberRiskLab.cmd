@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-CyberRiskLab.ps1"
if errorlevel 1 (echo Installation failed. See the message above.) else (echo Installation complete.)
pause
