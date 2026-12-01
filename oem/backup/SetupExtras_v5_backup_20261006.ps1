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
#     includes T1-T6 win10-style shell tweaks
# ============================================================
$defHive = 'C:\Users\Default\NTUSER.DAT'
& reg.exe load 'HKU\DefUser' $defHive 2>&1 | Out-Null
$rc = $LASTEXITCODE
Log ('reg load Default hive exit=' + $rc)
if ($rc -eq 0) {
    $u = 'HKU:\DefUser'

    # --- T1: Windows 10 style full right-click context menu ---
    $cls = "$u\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InProcServer32"
    if (-not (Test-Path $cls)) { New-Item -Path $cls -Force | Out-Null }
    Set-Item -Path $cls -Value ''
    Log 'T1 win10 context menu set'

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

    # --- T3/T4/T5/T6: taskbar + explorer Advanced values ---
    $adv = "$u\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
    SetReg $adv 'TaskbarAl'                0
    SetReg $adv 'TaskbarDa'                0
    SetReg $adv 'TaskbarMn'                0
    SetReg $adv 'ShowTaskViewButton'       0
    SetReg $adv 'ShowNotificationIcon'     0
    SetReg $adv 'ShowSecondsInSystemClock' 1
    SetReg $adv 'LaunchTo'                 1
    # Search box mode: 0 = hidden. It lives under ...\CurrentVersion\Search,
    # NOT under Explorer\Advanced - a value there is simply ignored.
    # SearchboxTaskbarModeCache must be 1 as well: Taskbar.dll's
    # TryMigrateSearchConditionally() reads it and, when missing/zero, treats
    # the profile as "no user preference" and migrates SearchboxTaskbarMode
    # back to 2 (search box on) at first profile init.
    $srch = "$u\Software\Microsoft\Windows\CurrentVersion\Search"
    SetReg $srch 'SearchboxTaskbarModeCache' 1
    SetReg $srch 'SearchboxTaskbarMode'      0

    # --- T4b: notification center / toasts off ---
    SetReg "$u\Software\Policies\Microsoft\Windows\Explorer" 'DisableNotificationCenter' 1
    SetReg "$u\Software\Microsoft\Windows\CurrentVersion\PushNotifications" 'ToastEnabled' 0

    # --- consumer suggestions ---
    $cdm = "$u\SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
    foreach ($n in @('SubscribedContent-338387Enabled','SubscribedContent-338388Enabled','SubscribedContent-338389Enabled',
                     'SubscribedContent-353694Enabled','SubscribedContent-353696Enabled','SubscribedContent-310093Enabled',
                     'RotatingLockScreenEnabled','RotatingLockScreenOverlayEnabled','SoftLandingEnabled',
                     'SystemPaneSuggestionsEnabled','SilentInstalledAppsEnabled')) { SetReg $cdm $n 0 }

    # --- fixed wallpaper ---
    SetReg "$u\Control Panel\Desktop" 'Wallpaper'      'C:\Windows\Web\Wallpaper\Windows\img0.jpg' 'String'
    SetReg "$u\Control Panel\Desktop" 'WallpaperStyle' '10' 'String'
    SetReg "$u\Control Panel\Desktop" 'TileWallpaper'  '0'  'String'
    SetReg "$u\SOFTWARE\Microsoft\Windows\CurrentVersion\UserProfileEngagement" 'ScoobeSystemSettingEnabled' 0

    & reg.exe unload 'HKU\DefUser' 2>&1 | Out-Null
    Log ('default hive patched, unload exit=' + $LASTEXITCODE)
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
