# Offline offline-image servicing for the 26H2 "Shunshou v5" edition.
# Pure ASCII only. Run via pwsh -File or Get-Content | pwsh -Command -
param([string]$Stage = 'all')

$ErrorActionPreference = 'Continue'
$log = 'D:\iso_build\work\v5_trim.log'
$img = 'D:\iso_build\mountpro'

function L($m) {
    $t = Get-Date -Format 'HH:mm:ss'
    "$t $m" | Out-File -Append -FilePath $log -Encoding utf8
    Write-Output "$t $m"
}

if (-not (Test-Path "$img\Windows\System32\config\SOFTWARE")) { Write-Output 'FATAL: image not mounted'; exit 1 }

# ---------------------------------------------------------------- STAGE 1
if ($Stage -in @('1','all')) {
    L '=== [S1-1] Remove Defender default definitions feature ==='
    & dism /English /Image:$img /Disable-Feature /FeatureName:Windows-Defender-Default-Definitions /Remove 2>&1 |
        Select-Object -Last 3 | ForEach-Object { L "  $_" }

    L '=== [S1-2] Remove Sense (Defender ATP) capability ==='
    & dism /English /Image:$img /Remove-Capability /CapabilityName:Microsoft.Windows.Sense.Client~~~~ 2>&1 |
        Select-Object -Last 3 | ForEach-Object { L "  $_" }

    L '=== [S1-3] Remove ProvisionedAppxPackage: CrossDevice, WindowsTerminal, Edge leftovers ==='
    $appxKill = @(
        'MicrosoftWindows.CrossDevice_1.26062.105.0_neutral_~_cw5n1h2txyewy',
        'Microsoft.WindowsTerminal_1.22.12111.0_neutral_~_8wekyb3d8bbwe',
        'Microsoft.WindowsTerminal_3001.22.12111.0_neutral_~_8wekyb3d8bbwe',
        'Microsoft.YourPhone_1.26062.148.0_neutral_~_8wekyb3d8bbwe',
        'MicrosoftWindows.Client.WebExperience_2026.826.1948.0_neutral_~_cw5n1h2txyewy',
        'Microsoft.StartExperiencesApp_1.0.0.0_neutral_~_cw5n1h2txyewy',
        'MicrosoftWindows.CrossDevice_1.26062.126.0_neutral_~_cw5n1h2txyewy'
    )
    foreach ($n in $appxKill) {
        $out = & dism /English /Image:$img /Remove-ProvisionedAppxPackage /PackageName:$n 2>&1 | Out-String
        if ($LASTEXITCODE -eq 0) { L "  OK   $n" } else { L "  skip $n" }
    }
    L '--- STAGE 1 DONE ---'
}

Write-Output 'STAGE1_COMPLETE'
