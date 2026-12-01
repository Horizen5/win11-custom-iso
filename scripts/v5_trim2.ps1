# Stage 1b: exact-name appx removal for 26H2 Shunshou v5.
param()
$ErrorActionPreference = 'Continue'
$log = 'D:\iso_build\work\v5_trim.log'
$img = 'D:\iso_build\mountpro'
function L($m) {
    $t = Get-Date -Format 'HH:mm:ss'
    "$t $m" | Out-File -Append -FilePath $log -Encoding utf8
    Write-Output "$t $m"
}

$appxKill = @(
    'Microsoft.WindowsTerminal_3001.24.11911.0_neutral_~_8wekyb3d8bbwe',
    'MicrosoftWindows.Client.WebExperience_526.17301.80.9_neutral_~_cw5n1h2txyewy',
    'Microsoft.BingSearch_2022.1.43.0_neutral_~_8wekyb3d8bbwe',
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
    'MicrosoftCorporationII.QuickAssist_2.0.56.0_neutral_~_8wekyb3d8bbwe',
    'MSTeams_1.0.0.1_x64__8wekyb3d8bbwe'
)

L '=== [S1b] exact-name appx removal ==='
$ok = 0; $bad = 0
foreach ($n in $appxKill) {
    $out = & dism /English /Image:$img /Remove-ProvisionedAppxPackage /PackageName:$n 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) { $ok++; L "  OK   $n" } else { $bad++; L "  FAIL $n" }
}
L "  appx removed=$ok failed=$bad"

L '=== [S1c] capabilities ==='
foreach ($c in @(
    'Microsoft.Windows.Notepad.System~~~~0.0.1.0',
    'App.StepsRecorder~~~~0.0.1.0',
    'MathRecognizer~~~~0.0.1.0',
    'Hello.Face.20134~~~~0.0.1.0',
    'Media.WindowsMediaPlayer~~~~0.0.12.0',
    'Microsoft.Wallpapers.Extended~~~~0.0.1.0')) {
    $out = & dism /English /Image:$img /Remove-Capability /CapabilityName:$c 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) { L "  OK   $c" } else { L "  skip $c" }
}
L '--- STAGE 1b DONE ---'
Write-Output 'STAGE1B_COMPLETE'
