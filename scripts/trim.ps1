param([string]$Stage = 'all')

$ErrorActionPreference = 'Continue'
$log = 'D:\iso_build\work\trim.log'
function L($m) { "$(Get-Date -Format 'HH:mm:ss') $m" | Out-File -Append -FilePath $log -Encoding utf8 }

$img = 'D:\iso_build\mountpro'
if (-not (Test-Path "$img\Windows\System32\config\SOFTWARE")) { L 'FATAL: mount not present'; exit 1 }

# Exact package names taken from a live /Get-ProvisionedAppxPackages dump of this image.
$appxKill = @(
    'Clipchamp.Clipchamp_4.5.10920.0_neutral_~_yxz26nhyzhsrt',
    'Microsoft.BingNews_4.11.6001.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.BingWeather_4.54.63038.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.GamingApp_2026.514.51.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.GetHelp_10.2407.40222.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.MicrosoftOfficeHub_19.2506.56051.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.MicrosoftSolitaireCollection_4.25.4290.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.MicrosoftStickyNotes_6.1.5.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.OutlookForWindows_1.0.0.0_neutral__8wekyb3d8bbwe',
    'Microsoft.PowerAutomateDesktop_11.2511.178.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.Todos_2.176.7601.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.Windows.DevHome_0.100.128.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.WindowsFeedbackHub_2.2607.201.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.Xbox.TCUI_1.23.28005.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.XboxGamingOverlay_7.325.7221.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.XboxIdentityProvider_12.130.2510.6003_neutral_~_8wekyb3d8bbwe',
    'Microsoft.XboxSpeechToTextOverlay_1.123.11001.0_neutral_~_8wekyb3d8bbwe',
    'Microsoft.YourPhone_1.26062.148.0_neutral_~_8wekyb3d8bbwe',
    'MicrosoftCorporationII.QuickAssist_2.0.56.0_neutral_~_8wekyb3d8bbwe',
    'MSTeams_1.0.0.1_x64__8wekyb3d8bbwe',
    'MicrosoftWindows.CrossDevice_1.26062.105.0_neutral_~_cw5n1h2txyewy'
)

# Superseded (revision 1742) zh-CN language packages - the 9457 revision stays.
$pkgKill = @(
    'Microsoft-Windows-Client-LanguagePack-Package~31bf3856ad364e35~amd64~zh-CN~10.0.26100.1742',
    'Microsoft-Windows-LanguageFeatures-Basic-zh-cn-Package~31bf3856ad364e35~amd64~~10.0.26100.1742',
    'Microsoft-Windows-LanguageFeatures-Fonts-Hans-Package~31bf3856ad364e35~amd64~~10.0.26100.1742',
    'Microsoft-Windows-LanguageFeatures-Handwriting-zh-cn-Package~31bf3856ad364e35~amd64~~10.0.26100.1742',
    'Microsoft-Windows-LanguageFeatures-OCR-zh-cn-Package~31bf3856ad364e35~amd64~~10.0.26100.1742',
    'Microsoft-Windows-LanguageFeatures-Speech-zh-cn-Package~31bf3856ad364e35~amd64~~10.0.26100.1742',
    'Microsoft-Windows-LanguageFeatures-TextToSpeech-zh-cn-Package~31bf3856ad364e35~amd64~~10.0.26100.1742'
)

$capKill = @(
    'App.StepsRecorder~~~~0.0.1.0',
    'MathRecognizer~~~~0.0.1.0',
    'Hello.Face.20134~~~~0.0.1.0',
    'Media.WindowsMediaPlayer~~~~0.0.12.0',
    'Microsoft.Wallpapers.Extended~~~~0.0.1.0'
)

if ($Stage -eq 'a') { if (Test-Path $log) { Remove-Item $log -Force }; L '================ TRIM START ================' }

# ================= STAGE A =================
if ($Stage -in @('a', 'all')) {
    L '--- [1] removing provisioned Appx packages ---'
    $ok = 0; $bad = 0
    foreach ($n in $appxKill) {
        $out = & dism /English /Image:$img /Remove-ProvisionedAppxPackage /PackageName:$n 2>&1 | Out-String
        if ($LASTEXITCODE -eq 0) { $ok++; L "  OK   $n" }
        else { $bad++; L "  FAIL $n (exit $LASTEXITCODE)"; L ("       " + (($out -split "`r|`n" | Where-Object { $_ -match 'rror|错误' } | Select-Object -First 1))) }
    }
    L "  appx removed=$ok failed=$bad"
    L '--- STAGE A DONE ---'
}

# ================= STAGE B =================
if ($Stage -in @('b', 'all')) {
    L '--- [2] removing optional capabilities ---'
    foreach ($c in $capKill) {
        $out = & dism /English /Image:$img /Remove-Capability /CapabilityName:$c 2>&1 | Out-String
        if ($LASTEXITCODE -eq 0) { L "  OK   $c" } else { L "  SKIP $c (exit $LASTEXITCODE)" }
    }

    L '--- [3] removing superseded zh-CN language packages (rev 1742) ---'
    foreach ($p in $pkgKill) {
        $out = & dism /English /Image:$img /Remove-Package /PackageName:$p 2>&1 | Out-String
        if ($LASTEXITCODE -eq 0) { L "  OK   $p" }
        else { L "  FAIL $p (exit $LASTEXITCODE)"; L ("       " + (($out -split "`r|`n" | Where-Object { $_ -match 'rror|错误' } | Select-Object -First 1))) }
    }

    L '--- [4] removing OneDrive payload ---'
    foreach ($f in @('Windows\SysWOW64\OneDriveSetup.exe', 'Windows\System32\OneDriveSetup.exe')) {
        $p = Join-Path $img $f
        if (Test-Path $p) {
            $sz = (Get-Item $p).Length
            Remove-Item $p -Force -ErrorAction SilentlyContinue
            L "  deleted $f ($([math]::Round($sz/1MB,1)) MB)"
        }
        else { L "  absent  $f" }
    }

    L '--- [5] post-removal layout ---'
    foreach ($t in @('Program Files\WindowsApps', 'Windows\WinSxS', 'Windows\System32\Recovery')) {
        $p = Join-Path $img $t
        if (Test-Path $p) {
            $sz = (Get-ChildItem $p -Recurse -Force -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
            L ("  {0,-45} {1,10:N1} MB" -f $t, ($sz / 1MB))
        }
    }
    L '--- STAGE B DONE ---'
}

# ================= STAGE C =================
if ($Stage -in @('c', 'all')) {
    L '--- [6] StartComponentCleanup /ResetBase ---'
    $out = & dism /English /Image:$img /Cleanup-Image /StartComponentCleanup /ResetBase 2>&1 | Out-String
    L "  cleanup exit=$LASTEXITCODE"
    L ("  " + (($out -split "`r|`n" | Where-Object { $_.Trim() -ne '' -and $_ -notmatch '^\[' } | Select-Object -Last 6) -join ' | '))
    foreach ($t in @('Windows\WinSxS')) {
        $p = Join-Path $img $t
        $sz = (Get-ChildItem $p -Recurse -Force -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
        L ("  {0,-45} {1,10:N1} MB" -f $t, ($sz / 1MB))
    }
    L '--- STAGE C DONE ---'
    L '================ TRIM DONE ================'
}
