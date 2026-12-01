@echo off
title New VM (No Encryption)
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0NewVM.ps1"
echo.
pause
