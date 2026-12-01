@echo off
REM ============================================================
REM  Per-user tweaks. ASCII ONLY.
REM  Invoked once per user at logon by Active Setup, so the
REM  values land in the real user hive (HKCU).
REM
REM  V10.1 (2026-10-06) -- PERSONALISATION STRIPPED.
REM  V9 carried a large set of look-and-feel preferences. V10 keeps
REM  ONLY the short list the user asked for; everything else now
REM  falls back to the plain WINDOWS 11 DEFAULT. Windows 10 traits
REM  (left-aligned taskbar, Windows 10 full right-click menu) are
REM  explicitly NOT wanted and are reverted to the Windows 11 look.
REM
REM  ------------------------------------------------------------
REM  KEPT  (the user's explicit shortlist)
REM  ------------------------------------------------------------
REM    taskbar  : widgets button        OFF
REM               chat (Teams) button   OFF
REM               task view button      OFF
REM               search box            HIDDEN
REM               notification bell     HIDDEN
REM    explorer : opens "This PC"
REM    desktop  : "This PC" icon shown
REM               "Control Panel" icon shown
REM               auto arrange ON + align to grid ON
REM               sort by name
REM    looks    : default wallpaper
REM
REM  ------------------------------------------------------------
REM  REMOVED in V10  (these now use the Windows default)
REM  ------------------------------------------------------------
REM    - taskbar icons pinned to the LEFT (they stay CENTRED, which is
REM      the Windows 11 default; a left-aligned taskbar is a Win10 trait
REM      and is NOT wanted)
REM    - Windows 10 style full right-click menu (the compact Windows 11
REM      context menu is used instead - a stale leftover CLSID is
REM      actively deleted below so the Win11 menu is guaranteed)
REM    - seconds shown in the clock
REM    - " - shortcut" suffix removed on newly created shortcuts
REM    - dark taskbar + light app windows colour split
REM    - notification centre disabled and toasts disabled
REM    - consumer suggestion / spotlight / soft-landing blocks
REM    - shortcut-arrow and UAC-shield overlay removal
REM      (the old C:\Windows\blank.ico + Shell Icons 29/77 hack)
REM ============================================================
setlocal enableextensions
set LOG=C:\Windows\Setup\Scripts\usertweaks.log
echo [UserTweaks] begin %DATE% %TIME% >> "%LOG%"

set ADV=HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced
set SRCH=HKCU\Software\Microsoft\Windows\CurrentVersion\Search

REM ---------- taskbar ----------
REM TaskbarAl is deliberately NOT written. On Windows 11 a MISSING
REM   TaskbarAl means "icons CENTRED", which is exactly the default
REM   that is wanted here. Writing 0 would pin them to the LEFT - a
REM   Windows 10 trait the user explicitly rejected.
REM   The delete below is a belt-and-braces sweep: if an earlier build
REM   left TaskbarAl=0 behind in an inherited hive, it is removed so
REM   the taskbar is guaranteed to come up centred.
REM TaskbarDa 0 = widgets button off.
REM TaskbarMn 0 = chat button off.
REM ShowTaskViewButton 0 = task view button off.
reg delete "%ADV%" /v TaskbarAl >nul 2>&1
reg add "%ADV%" /v TaskbarDa          /t REG_DWORD /d 0 /f >> "%LOG%" 2>&1
reg add "%ADV%" /v TaskbarMn          /t REG_DWORD /d 0 /f >> "%LOG%" 2>&1
reg add "%ADV%" /v ShowTaskViewButton /t REG_DWORD /d 0 /f >> "%LOG%" 2>&1

REM ---------- hide the taskbar search box ----------
REM mode 0 = hidden. It lives under ...\CurrentVersion\Search,
REM NOT under Explorer\Advanced (a value there is ignored).
REM SearchboxTaskbarModeCache MUST also be set: Taskbar.dll's
REM TryMigrateSearchConditionally() treats a missing/zero cache as
REM "user has no preference" and migrates SearchboxTaskbarMode back
REM to 2 on first profile init - which is exactly why the box kept
REM coming back.
reg add "%SRCH%" /v SearchboxTaskbarModeCache /t REG_DWORD /d 1 /f >> "%LOG%" 2>&1
reg add "%SRCH%" /v SearchboxTaskbarMode      /t REG_DWORD /d 0 /f >> "%LOG%" 2>&1

REM ---------- hide the notification bell ----------
reg add "%ADV%" /v ShowNotificationIcon /t REG_DWORD /d 0 /f >> "%LOG%" 2>&1

REM ---------- Explorer opens "This PC" ----------
reg add "%ADV%" /v LaunchTo /t REG_DWORD /d 1 /f >> "%LOG%" 2>&1

REM ---------- desktop icons : This PC + Control Panel ----------
REM BOTH subkeys are required: Windows 11's desktop renderer reads
REM HideDesktopIcons\ClassicStartMenu. Writing only NewStartPanel is
REM silently ignored on many builds and the icon reverts after sign-in.
set NP=HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\HideDesktopIcons\NewStartPanel
set NPC=HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\HideDesktopIcons\ClassicStartMenu
reg add "%NP%"  /v "{20D04FE0-3AEA-1069-A2D8-08002B30309D}" /t REG_DWORD /d 0 /f >> "%LOG%" 2>&1
reg add "%NPC%" /v "{20D04FE0-3AEA-1069-A2D8-08002B30309D}" /t REG_DWORD /d 0 /f >> "%LOG%" 2>&1
REM Control Panel CLSID - verbatim from Microsoft's shell32-replacement.man
reg add "%NP%"  /v "{5399E694-6CE5-4D6C-8FCE-1D8870FDCBA0}" /t REG_DWORD /d 0 /f >> "%LOG%" 2>&1
reg add "%NPC%" /v "{5399E694-6CE5-4D6C-8FCE-1D8870FDCBA0}" /t REG_DWORD /d 0 /f >> "%LOG%" 2>&1
REM "User's Files" - keep hidden (this is the Windows default)
reg add "%NP%"  /v "{2cc5ca98-6485-489a-920e-b3e88a6ccce3}" /t REG_DWORD /d 1 /f >> "%LOG%" 2>&1
reg add "%NPC%" /v "{2cc5ca98-6485-489a-920e-b3e88a6ccce3}" /t REG_DWORD /d 1 /f >> "%LOG%" 2>&1

REM ---------- right-click menu : KEEP the Windows 11 menu ----------
REM Registering CLSID {86ca1aa0-...} with an empty InProcServer32
REM value is what forces Explorer back to the pre-24H2 (Windows 10)
REM full context menu. The user does NOT want that, so nothing is
REM written here, and a stale registration inherited from an earlier
REM build is deleted outright - removing the whole CLSID key takes
REM the hook away and leaves the native Windows 11 compact menu.
reg delete "HKCU\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}" /f >nul 2>&1

REM ---------- desktop : auto arrange + align to grid + sort by name ----------
REM KEY FACT (verified): FFlags does NOT live under Explorer\Advanced.
REM It lives in the per-view BLOB store:
REM     HKCU\Software\Microsoft\Windows\Shell\Bags\1\Desktop
REM Per Microsoft's own TechNet GPP answer the documented values are:
REM     1075839521 = Auto arrange ON  + Align to grid OFF
REM     1075839525 = Auto arrange ON  + Align to grid ON
REM We use 1075839525 (both ON) so icons stay on a tidy grid.
REM Sort = "Name" (under Explorer\Advanced) makes Explorer name-sort.
REM In a zh-CN UI the resulting order is
REM     This PC < Recycle Bin < Control Panel < rest
REM so "This PC" naturally lands on TOP, which is what was asked.
REM NOTE: Bags\1\Desktop is normally created by Explorer on first
REM desktop init; writing it here pre-seeds the value and Explorer
REM adopts it when the view is (re)created.
reg add "HKCU\Software\Microsoft\Windows\Shell\Bags\1\Desktop" /v FFlags /t REG_DWORD /d 1075839525 /f >> "%LOG%" 2>&1
reg add "%ADV%" /v Sort /t REG_SZ /d "Name" /f >> "%LOG%" 2>&1

REM ---------- default wallpaper ----------
REM img0.jpg IS the stock Windows wallpaper. It is written explicitly
REM so the first desktop never falls back to a flat colour when the
REM extra wallpaper packs were trimmed. WallpaperStyle 10 = fill.
reg add "HKCU\Control Panel\Desktop" /v Wallpaper      /t REG_SZ /d "C:\Windows\Web\Wallpaper\Windows\img0.jpg" /f >> "%LOG%" 2>&1
reg add "HKCU\Control Panel\Desktop" /v WallpaperStyle /t REG_SZ /d 10 /f >> "%LOG%" 2>&1
reg add "HKCU\Control Panel\Desktop" /v TileWallpaper  /t REG_SZ /d 0 /f >> "%LOG%" 2>&1

echo [UserTweaks] done %DATE% %TIME% >> "%LOG%"
endlocal
exit /b 0
