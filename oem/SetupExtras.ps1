# ============================================================
#  Win11 26H2 custom ISO - post-install extras (SetupComplete)
#  Runs as SYSTEM, before the first logon.
#  NOTE: ASCII ONLY. Windows PowerShell 5.1 reads .ps1 as ANSI
#  when there is no BOM, so any non-ASCII byte here would be
#  mis-decoded and can silently break the script.
# ============================================================
$ErrorActionPreference = 'SilentlyContinue'

# Own log file. Do NOT reuse setupcomplete.log: SetupComplete.cmd starts this
# script with ">> setupcomplete.log", so cmd already holds a handle on it and
# every Add-Content here would fail with a sharing violation (silently, since
# ErrorActionPreference is SilentlyContinue) - which is why the previous build
# showed no [Extras] lines at all.
$log = 'C:\Windows\Setup\Scripts\setup_extras.log'

function Log([string]$m) {
    $line = '[Extras] ' + (Get-Date).ToString('HH:mm:ss') + ' ' + $m
    try {
        Add-Content -LiteralPath $log -Value $line -Encoding ASCII -ErrorAction Stop
    } catch {
        try { Add-Content -LiteralPath 'C:\Windows\Temp\setup_extras.log' -Value $line -Encoding ASCII -ErrorAction Stop } catch { }
    }
}
function SetReg([string]$Key, [string]$Name, $Value, [string]$Type = 'DWord') {
    if (-not (Test-Path $Key)) { New-Item -Path $Key -Force | Out-Null }
    New-ItemProperty -Path $Key -Name $Name -Value $Value -PropertyType $Type -Force | Out-Null
}

Log 'begin'
Log ('pid=' + $PID + ' user=' + [Environment]::UserName)

# ============================================================
# 1) REMOVE BUNDLED CONSUMER APPS (provisioned + installed)
#    Keep-list is deliberately untouched: Photos / Paint / Camera /
#    Media Player / Snipping Tool / Notepad / Calculator / Clock /
#    Sound Recorder / Terminal / Store / all runtimes.
# ============================================================
$removeApps = @(
  'Microsoft.XboxApp'
  'Microsoft.XboxGamingOverlay'
  'Microsoft.XboxIdentityProvider'
  'Microsoft.XboxSpeechToTextOverlay'
  'Microsoft.Xbox.TCUI'
  'Microsoft.GamingApp'
  'Microsoft.GamingServices'
  'Clipchamp.Clipchamp'
  'MicrosoftTeams'
  'MSTeams'
  'Microsoft.windowscommunicationsapps'
  'Microsoft.People'
  'Microsoft.Todos'
  'Microsoft.WindowsMaps'
  'Microsoft.BingWeather'
  'Microsoft.BingNews'
  'Microsoft.BingFinance'
  'Microsoft.BingSports'
  'Microsoft.BingSearch'
  'Microsoft.YourPhone'
  'Microsoft.QuickAssist'
  'Microsoft.GetHelp'
  'Microsoft.Getstarted'
  'Microsoft.WindowsFeedbackHub'
  'MicrosoftCorporationII.MicrosoftFamily'
  'Microsoft.Whiteboard'
  'Microsoft.Microsoft3DViewer'
  'Microsoft.MixedReality.Portal'
  'Microsoft.PowerAutomateDesktop'
  'Microsoft.MicrosoftStickyNotes'
  'Microsoft.Office.OneNote'
  'Microsoft.Copilot'
  'Microsoft.MicrosoftOfficeHub'
  'Microsoft.MicrosoftSolitaireCollection'
  'Microsoft.SkypeApp'
  'Microsoft.Advertising.Xaml'
  'Microsoft.OutlookForWindows'
  'Microsoft.MicrosoftPCManager'
  'Microsoft.ZuneVideo'
)

try {
    $prov = @(Get-AppxProvisionedPackage -Online)
    Log ('provisioned before = ' + $prov.Count)
    foreach ($p in $prov) {
        foreach ($n in $removeApps) {
            if ($p.PackageName -like ($n + '_*')) {
                Log ('rm provisioned: ' + $p.PackageName)
                Remove-AppxProvisionedPackage -Online -PackageName $p.PackageName | Out-Null
                break
            }
        }
    }
    Log ('provisioned after = ' + @(Get-AppxProvisionedPackage -Online).Count)
} catch { Log ('prov removal error: ' + $_.Exception.Message) }

try {
    foreach ($p in @(Get-AppxPackage -AllUsers)) {
        foreach ($n in $removeApps) {
            if ($p.Name -eq $n) {
                Log ('rm installed: ' + $p.PackageFullName)
                Remove-AppxPackage -Package $p.PackageFullName -AllUsers
                break
            }
        }
    }
} catch { Log ('appx removal error: ' + $_.Exception.Message) }

# ============================================================
# 2) REMOVE OPTIONAL FEATURES (only the safe, legacy ones)
# ============================================================
function KillFeature([string]$pattern) {
    try {
        $fs = @(Get-WindowsOptionalFeature -Online | Where-Object { $_.FeatureName -like $pattern -and $_.State -eq 'Enabled' })
        foreach ($f in $fs) {
            Log ('disabling feature: ' + $f.FeatureName)
            Disable-WindowsOptionalFeature -Online -FeatureName $f.FeatureName -NoRestart | Out-Null
        }
    } catch { Log ('feature error ' + $pattern + ' :: ' + $_.Exception.Message) }
}
KillFeature 'WindowsMediaPlayer'
KillFeature 'MathRecognizer'
KillFeature 'Hello.Face*'
KillFeature 'StepsRecorder*'

# ============================================================
# 3) TRIM SAMPLE MEDIA / EXTRA WALLPAPER THEMES
# ============================================================
$del = @(
 'C:\Windows\Web\Wallpaper\ThemeA'
 'C:\Windows\Web\Wallpaper\ThemeB'
 'C:\Windows\Web\Wallpaper\ThemeC'
 'C:\Windows\Web\Wallpaper\ThemeD'
 'C:\Windows\Web\Wallpaper\Spotlight'
 'C:\Windows\Web\Wallpaper\Extended'
 'C:\Users\Public\Pictures\Sample Pictures'
 'C:\Users\Public\Music\Sample Music'
 'C:\Users\Public\Videos\Sample Videos'
)
foreach ($d in $del) {
    if (Test-Path $d) { Remove-Item -LiteralPath $d -Recurse -Force; Log ('deleted: ' + $d) }
}

# ============================================================
# 4) widgets / taskbar weather button : off
# ============================================================
SetReg 'HKLM:\SOFTWARE\Policies\Microsoft\Dsh' 'AllowNewsAndInterests' 0

# ============================================================
# 5) lock screen : skip entirely + no ads
# ============================================================
SetReg 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\Personalization' 'NoLockScreen' 1
SetReg 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\CloudContent' 'DisableWindowsSpotlightFeatures' 1
SetReg 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\CloudContent' 'DisableWindowsConsumerFeatures' 1
SetReg 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\CloudContent' 'DisableSoftLanding' 1
SetReg 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\CloudContent' 'DisableConsumerAccountStateContent' 1
SetReg 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\CloudContent' 'DisableCloudOptimizedContent' 1

# ============================================================
# 6) Defender : disabled + no tray icon
# ============================================================
SetReg 'HKLM:\SOFTWARE\Policies\Microsoft\Windows Defender' 'DisableAntiSpyware' 1
SetReg 'HKLM:\SOFTWARE\Policies\Microsoft\Windows Defender' 'DisableAntiVirus' 1
SetReg 'HKLM:\SOFTWARE\Policies\Microsoft\Windows Defender Security Center\Notifications' 'DisableEnhancedNotifications' 1
Remove-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run' -Name 'SecurityHealth'
try { Set-MpPreference -DisableRealtimeMonitoring $true -ErrorAction Stop; Log 'MpPreference ok' } catch { Log ('MpPreference skip: ' + $_.Exception.Message) }
try {
    Set-Service -Name 'SecurityHealthService' -StartupType Disabled -ErrorAction Stop
    Stop-Service -Name 'SecurityHealthService' -Force -ErrorAction SilentlyContinue
    Log 'SecurityHealthService disabled'
} catch { Log ('SecurityHealthService skip: ' + $_.Exception.Message) }

# ============================================================
# 7) Edge : no promos / ads on the new tab page
# ============================================================
$edge = 'HKLM:\SOFTWARE\Policies\Microsoft\Edge'
$edgeVals = @{
    'NewTabPageContentEnabled'                      = 0
    'NewTabPageQuickLinksEnabled'                   = 0
    'NewTabPageBingChatEnabled'                     = 0
    'NewTabPageAppLauncherEnabled'                  = 0
    'NewTabPageHideDefaultTopSites'                 = 1
    'PromotionalTabsEnabled'                        = 0
    'ShowRecommendationsEnabled'                    = 0
    'SpotlightExperiencesAndRecommendationsEnabled' = 0
    'EdgeShoppingAssistantEnabled'                  = 0
    'HubsSidebarEnabled'                            = 0
    'EdgeFollowEnabled'                             = 0
    'ShowMicrosoftRewards'                          = 0
    'PersonalizationReportingEnabled'               = 0
    'UserFeedbackAllowed'                           = 0
    'StartupBoostEnabled'                           = 0
    'BackgroundModeEnabled'                         = 0
    'AdsSettingForIntrusiveAdsSites'                = 2
    'ConfigureDoNotTrack'                           = 1
}
foreach ($k in $edgeVals.Keys) { SetReg $edge $k $edgeVals[$k] }
Log ('edge policies written: ' + $edgeVals.Count)

# ============================================================
# 8) Chrome (B edition) : no promo tabs
# ============================================================
SetReg 'HKLM:\SOFTWARE\Policies\Google\Chrome' 'PromotionalTabsEnabled' 0

# ============================================================
# 9) per-user tweaks helper + Active Setup fallback
# ============================================================
$src = Join-Path $PSScriptRoot 'UserTweaks.cmd'
$dst = 'C:\Windows\UserTweaks.cmd'
if (Test-Path $src) {
    Copy-Item -LiteralPath $src -Destination $dst -Force
    Log ('UserTweaks copied -> ' + $dst + ' : ' + (Test-Path $dst))
} else {
    Log 'UserTweaks.cmd NOT FOUND in payload'
}
$as = 'HKLM:\SOFTWARE\Microsoft\Active Setup\Installed Components\{6C9A1B77-1E4B-4E2A-9D3F-2B0E6A5C7F01}'
SetReg $as '(Default)' 'Custom user tweaks' 'String'
SetReg $as 'StubPath' 'cmd /c C:\Windows\UserTweaks.cmd' 'String'
SetReg $as 'Version' '1' 'String'
Log 'active setup registered'

# ============================================================
# 10) patch the Default user hive (so new accounts inherit)
#     V10 (2026-10-06): only the user's shortlist is mirrored here.
#     V10.1 (2026-10-06): the two Windows 10 traits are reverted to the
#       Windows 11 default - the taskbar stays CENTRED (no TaskbarAl
#       value at all) and the native Windows 11 right-click menu is
#       kept (the {86ca1aa0-...} CLSID is removed, not created).
#     See UserTweaks.cmd for the full kept/removed breakdown.
# ============================================================
$defHive = 'C:\Users\Default\NTUSER.DAT'
& reg.exe load 'HKU\DefUser' $defHive 2>&1 | Out-Null
$rc = $LASTEXITCODE
Log ('reg load Default hive exit=' + $rc)
if ($rc -eq 0) {
    $u = 'HKU:\DefUser'

    # --- T1 (CHANGED in V10.1): keep the native Windows 11 context menu ---
    # Earlier builds registered CLSID {86ca1aa0-...} with an empty
    # InProcServer32 value, which forces Explorer back to the pre-24H2
    # (Windows 10) full context menu. That is NOT wanted any more, so the
    # key is REMOVED rather than created - new accounts then inherit the
    # native Windows 11 compact right-click menu.
    $cls = "$u\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}"
    if (Test-Path $cls) { Remove-Item -Path $cls -Recurse -Force }
    Log 'T1 win11 context menu kept (stale win10 CLSID removed)'

    # --- T2: show This PC + Control Panel on the desktop ---
    # BOTH subkeys must be written. Windows 11 renders the desktop through the
    # "classic" shell path, which reads HideDesktopIcons\ClassicStartMenu;
    # NewStartPanel alone is silently ignored on many builds (icon comes back
    # after the first sign-in). desk.cpl (the GUI) writes both - we do the same.
    $np1 = "$u\Software\Microsoft\Windows\CurrentVersion\Explorer\HideDesktopIcons\NewStartPanel"
    $np2 = "$u\Software\Microsoft\Windows\CurrentVersion\Explorer\HideDesktopIcons\ClassicStartMenu"
    foreach ($np in @($np1, $np2)) {
        # This PC
        SetReg $np '{20D04FE0-3AEA-1069-A2D8-08002B30309D}' 0
        # Control Panel. CLSID taken verbatim from Microsoft's own
        # sources\replacementmanifests\shell32-replacement.man (CLSID_ControlPanelRecent).
        SetReg $np '{5399E694-6CE5-4D6C-8FCE-1D8870FDCBA0}' 0
        # "User's Files" - keep hidden
        SetReg $np '{2cc5ca98-6485-489a-920e-b3e88a6ccce3}' 1
    }
    Log 'T2 desktop icons written to NewStartPanel + ClassicStartMenu'

    # --- taskbar + explorer Advanced values ---
    # V10 (2026-10-06): ONLY the user's shortlist is written here.
    # Everything V9 added on top of it (clock seconds, dark shell split,
    # notification/toast shutdown, consumer-suggestion blocks, the
    # "- shortcut" suffix removal) has been REMOVED so a fresh account
    # simply inherits the Windows default.
    $adv = "$u\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
    # TaskbarAl is deliberately NOT set. On Windows 11 a MISSING value
    # means "icons CENTRED" - which is the wanted default. Writing 0
    # would pin them to the LEFT, a Windows 10 trait the user rejected.
    # Remove any stale value so the centred default is guaranteed.
    Remove-ItemProperty -Path $adv -Name 'TaskbarAl' -Force -ErrorAction SilentlyContinue
    SetReg $adv 'TaskbarDa'            0
    SetReg $adv 'TaskbarMn'            0
    SetReg $adv 'ShowTaskViewButton'   0
    SetReg $adv 'ShowNotificationIcon' 0
    SetReg $adv 'LaunchTo'             1
    # Search box mode: 0 = hidden. It lives under ...\CurrentVersion\Search,
    # NOT under Explorer\Advanced - a value there is simply ignored.
    # SearchboxTaskbarModeCache must be 1 as well: Taskbar.dll's
    # TryMigrateSearchConditionally() reads it and, when missing/zero, treats
    # the profile as "no user preference" and migrates SearchboxTaskbarMode
    # back to 2 (search box on) at first profile init.
    $srch = "$u\Software\Microsoft\Windows\CurrentVersion\Search"
    SetReg $srch 'SearchboxTaskbarModeCache' 1
    SetReg $srch 'SearchboxTaskbarMode'      0

    # --- desktop: auto-arrange + align to grid, sort by name ---
    # FFlags lives under Shell\Bags\1\Desktop (NOT Explorer\Advanced).
    # 1075839525 = auto arrange ON + align to grid ON.
    SetReg "$u\Software\Microsoft\Windows\Shell\Bags\1\Desktop" 'FFlags' 1075839525
    SetReg $adv 'Sort' 'Name' 'String'

    # --- default wallpaper (img0.jpg is the stock Windows wallpaper) ---
    SetReg "$u\Control Panel\Desktop" 'Wallpaper'      'C:\Windows\Web\Wallpaper\Windows\img0.jpg' 'String'
    SetReg "$u\Control Panel\Desktop" 'WallpaperStyle' '10' 'String'
    SetReg "$u\Control Panel\Desktop" 'TileWallpaper'  '0'  'String'

    & reg.exe unload 'HKU\DefUser' 2>&1 | Out-Null
    Log ('default hive patched, unload exit=' + $LASTEXITCODE)
}

# ============================================================
# 10b) REMOVED in V10 (2026-10-06)
#
#      V9 installed a transparent overlay icon: the payload file
#      blank.ico was copied to C:\Windows and HKLM\...\Explorer\
#      Shell Icons values 29 (shortcut arrow) and 77 (UAC shield)
#      were pointed at it, which visually erased both overlays.
#
#      That is a cosmetic personalisation, not "slimming", so V10
#      deliberately does NOT do it. The shortcut arrow and the UAC
#      shield are back to the Windows default, and blank.ico has
#      been dropped from the $OEM$ payload.
# ============================================================

# ============================================================
# 11) V7: THE real fix for svchost count
#     Root cause found 2026-10-06 by live test: V6 disabled 26
#     services on the live system and svchost.exe stayed at 63.
#     Why: since Windows 10 1703, on any machine with >= 3.5 GB
#     RAM, Windows runs EVERY service in its OWN svchost.exe
#     process. Count is governed by  HKLM\SYSTEM\CurrentControlSet
#     \Control\SvcHostSplitThresholdInKB  (default 3670016 KB).
#     If installed RAM > threshold -> per-service split -> 60-80
#     svchost. Raise the threshold to the maximum and Windows
#     falls back to grouping services by their registry group,
#     which collapses svchost to ~30.
#     Verified on the live test VM: 63 -> 36 (a ramdisk-specific
#     machine shows 26; 36 is what our 26H2 image reports).
#     Trade-off (accepted): services share a process again, so a
#     service crash can take siblings with it, and per-service
#     attribution in Task Manager is coarser. Irrelevant for a
#     personal desktop/gaming machine; this is exactly how the
#     slim third-party build reaches 32.
# ============================================================
$ctl = 'HKLM:\SYSTEM\CurrentControlSet\Control'
try {
    New-ItemProperty -Path $ctl -Name 'SvcHostSplitThresholdInKB' -Value 0xFFFFFFFF -PropertyType DWord -Force -ErrorAction Stop | Out-Null
    Log 'SvcHostSplitThresholdInKB = 0xFFFFFFFF (group services, fewer svchost)'
} catch { Log ('SvcHostSplitThresholdInKB FAILED: ' + $_.Exception.Message) }

# ============================================================
# 12) V6: shrink svchost footprint + kill CrossDeviceResume
#     Rationale (2026-10-06 process-snapshot diff vs a 3rd-party
#     slim build): we were running 59 svchost.exe / ~1004 MB while
#     the comparison build had 32 / ~603 MB. The whole remaining
#     gap (~400 MB) sat in svchost, i.e. services that were still
#     startable even though stage-3 had flipped some Start values
#     in the offline hive. Services get re-enabled by their own
#     triggers, by Windows Update, or simply because the offline
#     hive edit missed the real ControlSet. So re-assert here, at
#     the very end of setup, on the LIVE system. Demote to Manual
#     where the service is merely unwanted-but-harmless, Disabled
#     where it is pure noise.
# ============================================================
# Services safe to Disable outright on a desktop/gaming machine.
$svcDisable = @(
    # cross-device / modern resume  (hosts CrossDeviceResume.exe)
    # NOTE 2026-10-06: 'CrossDeviceService' does not exist on 26H2 (the
    # service is named CrossDeviceSvc in some builds). Get-Service returns
    # $null and the loop silently skips it -- harmless, kept for other builds.
    'CDPSvc', 'CDPUserSvc', 'CrossDeviceService', 'CrossDeviceSvc',
    # diagnostics / telemetry leftovers
    'DiagTrack', 'dmwappushservice', 'WerSvc', 'PcaSvc',
    'DPS', 'WdiServiceHost', 'WdiSystemHost', 'diagsvc',
    'diagnosticshub.standardcollector.service',
    # prefetch / search
    'SysMain', 'WSearch',
    # distributed transaction coordinator
    'MSDTC',
    # push notifications
    'WpnService',
    # payments / cell / phone
    'SEMgrSvc', 'SmsRouter', 'PhoneSvc',
    # maps / retail demo
    'MapsBroker', 'RetailDemo',
    # backup / shadow copy
    'VSS', 'swprv', 'SDRSVC',
    # xbox
    'XblAuthManager', 'XblGameSave', 'XboxNetApiSvc', 'XboxGipSvc',
    # mixed reality / pen (names that do not exist on 26H2 are skipped
    # by the $null guard; kept for compatibility with other SKUs)
    'SharedRealitySvc', 'MixedRealityOpenXRSvc', 'TabletServicePen'
)

$disabled = 0
foreach ($s in $svcDisable) {
    $svc = Get-Service -Name $s -ErrorAction SilentlyContinue
    if ($null -eq $svc) { continue }
    try {
        # Use sc.exe (writes the service DB directly) rather than Set-Service:
        # Set-Service only touches StartType and leaves the failure/recovery
        # actions in place, so Windows can restart a "Disabled" service after
        # an error. sc.exe also lets us clear those recovery actions.
        & sc.exe config $s start= disabled 2>&1 | Out-Null
        & sc.exe failure $s reset= 0 actions= "" 2>&1 | Out-Null
        if ($svc.Status -eq 'Running') { Stop-Service -Name $s -Force -ErrorAction SilentlyContinue }
        $disabled++
        Log ('svc disabled: ' + $s)
    } catch { Log ('svc disable skip: ' + $s + ' :: ' + $_.Exception.Message) }
}
Log ('services disabled total = ' + $disabled)

# WpnUserService is a per-user service instance ("_<luid>"); the base name
# above does not match it, so handle the running instances separately.
try {
    foreach ($svc in @(Get-Service -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'WpnUserService*' })) {
        Set-Service -Name $svc.Name -StartupType Disabled -ErrorAction SilentlyContinue
        if ($svc.Status -eq 'Running') { Stop-Service -Name $svc.Name -Force -ErrorAction SilentlyContinue }
        Log ('svc disabled(instance): ' + $svc.Name)
    }
} catch { }

# ---- CrossDeviceResume : VERIFIED ROOT CAUSE (2026-10-06, live trace)
#      Findings from Win32_Process ParentProcessId on the test VM:
#        - Child  = CrossDeviceResume.exe
#                    C:\Windows\SystemApps\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\CrossDeviceResume.exe
#                    cmdline: "...\CrossDeviceResume.exe" /tileid ...!CrossDeviceResumeApp
#        - Parent = sihost.exe (C:\WINDOWS\system32\sihost.exe)
#      There is NO scheduled task and NO Run entry involved (the V6/V7
#      "remove the task" code matched 0 tasks -- see log line
#      "CrossDevice tasks matched = 0"). sihost.exe hard-launches this
#      process at every logon and ignores every documented policy:
#        HKLM\SOFTWARE\Microsoft\PolicyManager\default\Connectivity\
#            DisableCrossDeviceResume=1  does NOT stop it (confirmed by
#        multiple forum reports incl. an ex-MS engineer).
#      The FeatureManagement override ID 62080118 is NOT present on this
#      26H2 build, so there is no feature-flag route either.
#      Therefore the ONLY reliable mitigation is to kill it shortly
#      AFTER logon via a scheduled task. sihost does not re-launch it
#      once terminated (community-confirmed), so one kill is enough.
#      We still set the MDM policy (belt) and keep the Run-key cleanup.
foreach ($k in @('HKLM:\SOFTWARE\Microsoft\PolicyManager\default\Connectivity',
                 'HKLM:\SOFTWARE\Microsoft\PolicyManager\current\Connectivity')) {
    try {
        if (-not (Test-Path $k)) { New-Item -Path $k -Force | Out-Null }
        New-ItemProperty -Path $k -Name 'DisableCrossDeviceResume' -Value 1 -PropertyType DWord -Force -ErrorAction Stop | Out-Null
        Log ('CDR policy set: ' + $k)
    } catch { Log ('CDR policy FAILED: ' + $k + ' :: ' + $_.Exception.Message) }
}
foreach ($rn in @('HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run',
                  'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce')) {
    foreach ($v in @('CrossDeviceResume', 'CrossDevice')) {
        if (Get-ItemProperty -Path $rn -Name $v -ErrorAction SilentlyContinue) {
            Remove-ItemProperty -Path $rn -Name $v -Force -ErrorAction SilentlyContinue
            Log ('run entry removed: ' + $rn + ' :: ' + $v)
        }
    }
}
# The actual fix: kill it 3 s after every logon, as SYSTEM, before the
# user sees the desktop settle. /RL HIGHEST + /RU SYSTEM so the task can
# terminate the process regardless of session.
$cdrCmd = 'taskkill /im CrossDeviceResume.exe /f'
& schtasks.exe /Create /TN 'KillCrossDeviceResume' /TR $cdrCmd `
    /SC ONLOGON /DELAY 0000:03 /RU SYSTEM /RL HIGHEST /F 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) { Log 'CDR kill task created (ONLOGON +3s)' }
else { Log ('CDR kill task FAILED, exit=' + $LASTEXITCODE) }
try {
    Get-Process -Name 'CrossDeviceResume' -ErrorAction SilentlyContinue |
        ForEach-Object { Log ('killing CrossDeviceResume pid=' + $_.Id); Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue }
} catch { }

# ---- Spooler (Print Spooler) : 21 MB resident, but Disabling it means the
#      machine cannot print at all. Deliberately NOT disabled here. Flip
#      $killSpooler to $true in a private build if printing is never needed.
$killSpooler = $false
if ($killSpooler) {
    Set-Service -Name 'Spooler' -StartupType Disabled -ErrorAction SilentlyContinue
    Stop-Service -Name 'Spooler' -Force -ErrorAction SilentlyContinue
    Log 'spooler disabled (opt-in)'
}

# --- S3: drop Edge web installer on desktop, then remove Edge payload ---
$edgeRoot  = 'C:\Program Files (x86)\Microsoft'
$installer = Join-Path (Split-Path -Parent $PSCommandPath) 'MicrosoftEdgeSetup.exe'
# Public Desktop only - Default Desktop would duplicate the icon (Default gets
# copied into the new profile AND Public is visible to everyone).
if (Test-Path -LiteralPath $installer) {
    try {
        $dst = 'C:\Users\Public\Desktop'
        if (-not (Test-Path -LiteralPath $dst)) { New-Item -ItemType Directory -Path $dst -Force | Out-Null }
        Copy-Item -LiteralPath $installer -Destination (Join-Path $dst 'Install Microsoft Edge.exe') -Force
        Log ('edge installer copied -> ' + $dst)
    } catch { Log ('edge installer copy FAILED -> ' + $_.Exception.Message) }
} else { Log 'edge installer not found next to script' }

# remove leftover Edge shortcuts (browser payload is gone, shortcut would dangle)
foreach ($lnk in @('C:\Users\Public\Desktop\Microsoft Edge.lnk',
                   'C:\Users\Default\Desktop\Microsoft Edge.lnk',
                   'C:\Users\Default\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Microsoft Edge.lnk',
                   'C:\ProgramData\Microsoft\Windows\Start Menu\Programs\Microsoft Edge.lnk')) {
    if (Test-Path -LiteralPath $lnk) {
        try { Remove-Item -LiteralPath $lnk -Force; Log ('edge shortcut removed: ' + $lnk) }
        catch { Log ('edge shortcut remove FAILED: ' + $lnk) }
    }
}

# EdgeWebView (WebView2 Runtime) is KEPT on purpose - other apps may depend on it.
foreach ($d in @('Edge', 'EdgeCore', 'EdgeUpdate')) {
    $p = Join-Path $edgeRoot $d
    if (Test-Path -LiteralPath $p) {
        & takeown.exe /F $p /R /A /D Y 2>&1 | Out-Null
        & icacls.exe  $p /grant '*S-1-5-32-544:(F)' /T /C /Q 2>&1 | Out-Null
        & attrib.exe  -R -S -H "$p\*" /S /D 2>&1 | Out-Null
        try { [System.IO.Directory]::Delete($p, $true); Log ('edge removed: ' + $d) }
        catch { Log ('edge remove FAILED: ' + $d + ' -> ' + $_.Exception.Message) }
    }
}

Log 'done'
Remove-Item -LiteralPath $PSCommandPath -Force
