@echo off
setlocal enableextensions

set LOG=%WINDIR%\Setup\Scripts\setupcomplete.log
echo [SetupComplete] begin %DATE% %TIME% > "%LOG%"

REM ============================================================
REM 1. Restore Windows Update to normal operation - but DELAYED.
REM    During OOBE we temporarily turned WU off to skip the
REM    "checking for updates" screen. The previous build undid
REM    that right here, which made WU fire immediately on the
REM    first login (the "1-2 minutes of update checking after the
REM    startup sound" the user reported).
REM
REM    V7 fix: do NOT unlock now. Register a scheduled task that
REM    unlocks WU 10 minutes after logon instead, so the first
REM    desktop session is quiet, and Windows Update still works
REM    normally afterwards (updates resume in the background).
REM    A logon-time trigger is used so no clock arithmetic is
REM    needed; /DELAY waits 10 min after the trigger fires.
REM ============================================================
set "WUFIX=reg delete ""HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU"" /v NoAutoUpdate /f & reg delete ""HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate"" /v DoNotConnectToWindowsUpdateInternetLocations /f & reg delete ""HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\OOBE"" /v SkipUpdateCheck /f & schtasks /Delete /TN RestoreWU /F"
schtasks /Create /TN RestoreWU /TR "cmd /c %WUFIX%" /SC ONLOGON /DELAY 0000:10 /RU SYSTEM /RL HIGHEST /F >> "%LOG%" 2>&1
echo [SetupComplete] WU unlock deferred 10min via RestoreWU task >> "%LOG%"

REM ============================================================
REM 2. Remove OneDrive completely
REM ============================================================
if exist "%SystemRoot%\SysWOW64\OneDriveSetup.exe" del /f /q "%SystemRoot%\SysWOW64\OneDriveSetup.exe" >> "%LOG%" 2>&1
if exist "%SystemRoot%\System32\OneDriveSetup.exe" del /f /q "%SystemRoot%\System32\OneDriveSetup.exe" >> "%LOG%" 2>&1
reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows\OneDrive" /v DisableFileSyncNGSC /t REG_DWORD /d 1 /f >> "%LOG%" 2>&1
reg delete "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce" /v OneDriveSetup /f >> "%LOG%" 2>&1
schtasks /Change /TN "Microsoft\Windows\OneDrive Standalone Updater" /Disable >> "%LOG%" 2>&1

REM ============================================================
REM 3. Disable Windows Defender (policy level, files kept intact)
REM ============================================================
reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows Defender" /v DisableAntiSpyware /t REG_DWORD /d 1 /f >> "%LOG%" 2>&1
reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows Defender" /v DisableAntiVirus /t REG_DWORD /d 1 /f >> "%LOG%" 2>&1
reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows Defender\Real-Time Protection" /v DisableRealtimeMonitoring /t REG_DWORD /d 1 /f >> "%LOG%" 2>&1
reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows Defender\Real-Time Protection" /v DisableBehaviorMonitoring /t REG_DWORD /d 1 /f >> "%LOG%" 2>&1
reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows Defender\Real-Time Protection" /v DisableOnAccessProtection /t REG_DWORD /d 1 /f >> "%LOG%" 2>&1
reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows Defender\Real-Time Protection" /v DisableScanOnRealtimeEnable /t REG_DWORD /d 1 /f >> "%LOG%" 2>&1
sc config WinDefend start= disabled >> "%LOG%" 2>&1

REM ============================================================
REM 4. Turn off reserved storage (frees ~7GB on the system disk)
REM ============================================================
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\ReserveManager" /v ShippedWithReserves /t REG_DWORD /d 0 /f >> "%LOG%" 2>&1

REM ============================================================
REM 5. Quiet down consumer suggestions / spotlight noise
REM ============================================================
reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows\CloudContent" /v DisableWindowsSpotlightFeatures /t REG_DWORD /d 1 /f >> "%LOG%" 2>&1
reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows\CloudContent" /v DisableWindowsConsumerFeatures /t REG_DWORD /d 1 /f >> "%LOG%" 2>&1
reg add "HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager" /v SubscribedContent-338388Enabled /t REG_DWORD /d 0 /f >> "%LOG%" 2>&1

REM ============================================================
REM 5b. OEM EXTRAS: apps / widgets / lock screen / taskbar /
REM     wallpaper / Edge ad-free policies
REM ============================================================
REM NOTE: do NOT redirect this into %LOG%. cmd would hold the log file open
REM and every Add-Content from the PS script would fail on a sharing
REM violation. The script keeps its own log: Setup\Scripts\setup_extras.log
if exist "%~dp0SetupExtras.ps1" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0SetupExtras.ps1" > "%WINDIR%\Setup\Scripts\setup_extras_stdout.log" 2>&1
echo [SetupComplete] extras exit=%ERRORLEVEL% >> "%LOG%"

REM ============================================================
REM 6. Clean up temp payload
REM ============================================================
del /f /q "%SystemRoot%\Setup\Scripts\SetupComplete.cmd" >> "%LOG%" 2>&1

echo [SetupComplete] done %DATE% %TIME% >> "%LOG%"
endlocal
exit /b 0
