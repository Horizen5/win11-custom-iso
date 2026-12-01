@echo off
REM ============================================================
REM  Win11 / Win10 One-Click Tweaks  --  Launcher
REM  Just double-click this file (it will request admin rights).
REM
REM  All filenames here are ASCII on purpose: a .cmd read by
REM  cmd.exe is decoded with the system ANSI codepage, so any
REM  non-ASCII byte in this file or in a path it launches can
REM  be mis-decoded on some machines. Keep this file ASCII-only.
REM ============================================================
setlocal enableextensions

REM ---- console -> UTF-8 so the Chinese output of tweaks.ps1 shows
REM      correctly. tweaks.ps1 detects this codepage and matches it.
REM      (Fallback: if chcp 65001 fails on an exotic system we simply
REM       keep whatever codepage was there; tweaks.ps1 follows it.)
chcp 65001 >nul 2>&1

REM ---- already admin? ----
net session >nul 2>&1
if %errorlevel%==0 goto :RUN

REM ---- not admin -> relaunch with UAC ----
echo Requesting administrator rights...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
exit /b

:RUN
cd /d "%~dp0"
echo.
echo ============================================================
echo    Win11 / Win10  Tweaks
echo ============================================================
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tweaks.ps1"
set RC=%errorlevel%

echo.
if not "%RC%"=="0" (
  echo ============================================================
  echo   [ERROR] The script exited with code %RC%
  echo   Please take a screenshot of this window and report it.
  echo ============================================================
  echo.
)
echo Done. Press any key to close this window...
pause >nul
exit /b %RC%
