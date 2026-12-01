# Stage 2: physically remove Defender payload + neuter its services/drivers.
param()
$ErrorActionPreference = 'Continue'
$log = 'D:\iso_build\work\v5_trim.log'
$img = 'D:\iso_build\mountpro'
function L($m) {
    $t = Get-Date -Format 'HH:mm:ss'
    "$t $m" | Out-File -Append -FilePath $log -Encoding utf8
    Write-Output "$t $m"
}

# --- A. delete directories -------------------------------------------------
$dirs = @(
    'Program Files\Windows Defender',
    'Program Files\Windows Defender Advanced Threat Protection',
    'ProgramData\Microsoft\Windows Defender',
    'ProgramData\Microsoft\Windows Defender Advanced Threat Protection',
    'Windows\System32\SecurityHealth'
)
L '=== [S2-A] delete Defender directories ==='
foreach ($p in $dirs) {
    $f = Join-Path $img $p
    if (Test-Path $f) {
        # clear ReadOnly attributes bottom-up (robocopy/copy can set them)
        Get-ChildItem $f -Recurse -Force -EA SilentlyContinue |
            ForEach-Object { try { $_.Attributes = 'Normal' } catch {} }
        try {
            Remove-Item $f -Recurse -Force -EA Stop
            L "  DELETED $p"
        } catch {
            L "  PARTIAL $p : $($_.Exception.Message)"
            try {
                [System.IO.Directory]::Delete($f, $true)
                L "  DELETED(io) $p"
            } catch { L "  FAILED $p" }
        }
    } else { L "  absent  $p" }
}

# --- B. delete the driver + engine binaries --------------------------------
L '=== [S2-B] delete Defender engine/driver binaries ==='
$files = @(
    'Windows\System32\drivers\WdFilter.sys',
    'Windows\System32\drivers\WdNisDrv.sys',
    'Windows\System32\drivers\WdBoot.sys',
    'Windows\System32\drivers\MsSecFlt.sys',
    'Windows\System32\SecurityHealthService.exe',
    'Windows\System32\SecurityHealthSystray.exe',
    'Windows\System32\SecurityHealthAgent.dll',
    'Windows\System32\SecurityHealthProxyStub.dll',
    'Windows\System32\SecurityHealthSSO.dll',
    'Windows\System32\smartscreen.exe',
    'Windows\System32\smartscreenps.dll',
    'Windows\System32\SmartScreenSettings.exe'
)
foreach ($p in $files) {
    $f = Join-Path $img $p
    if (Test-Path $f) {
        $sz = (Get-Item $f -Force).Length
        try {
            (Get-Item $f -Force).Attributes = 'Normal'
            Remove-Item $f -Force -EA Stop
            L ("  DEL {0,-52} {1,8:N0} KB" -f (Split-Path $p -Leaf), ($sz/1KB))
        } catch { L "  FAIL $p" }
    } else { L "  absnt $p" }
}

# --- C. neuter services in the offline SYSTEM hive -------------------------
L '=== [S2-C] disable Defender services ==='
$defenderSvcs = @(
    'WinDefend', 'WdNisSvc', 'Sense', 'SecurityHealthService',
    'wscsvc', 'WdFilter', 'WdNisDrv', 'WdBoot', 'MsSecFlt',
    'SgrmAgent', 'SgrmBroker', 'SecurityHealthService'
)
foreach ($s in $defenderSvcs) {
    $key = "HKLM\OFFSYS\ControlSet001\Services\$s"
    $chk = & reg query $key 2>&1
    if ($LASTEXITCODE -ne 0) { continue }
    & reg add $key /v Start /t REG_DWORD /d 4 /f 2>&1 | Out-Null
    L "  Start=4 (disabled)  $s"
}

# --- D. kill Defender scheduled tasks -------------------------------------
L '=== [S2-D] remove Defender scheduled tasks ==='
$taskDir = Join-Path $img 'Windows\System32\Tasks\Microsoft\Windows\Windows Defender'
if (Test-Path $taskDir) {
    Get-ChildItem $taskDir -Force | ForEach-Object {
        try {
            $_.Attributes = 'Normal'
            Remove-Item $_.FullName -Force -EA Stop
            L "  DEL task $($_.Name)"
        } catch { L "  FAIL task $($_.Name)" }
    }
    try { Remove-Item $taskDir -Recurse -Force -EA Stop; L '  DEL task folder' } catch {}
} else { L '  absent Windows Defender task folder' }

# --- E. SmartScreen policy (per user: fully off) ---------------------------
L '=== [S2-E] disable SmartScreen ==='
& reg add 'HKLM\OFFSOFT\Policies\Microsoft\Windows\System' /v EnableSmartScreen /t REG_DWORD /d 0 /f 2>&1 | Out-Null
& reg add 'HKLM\OFFSOFT\Policies\Microsoft\Windows\System' /v ShellSmartScreenLevel /t REG_SZ /d Block /f 2>&1 | Out-Null
& reg add 'HKLM\OFFSOFT\Microsoft\Windows\CurrentVersion\Explorer' /v SmartScreenEnabled /t REG_SZ /d Off /f 2>&1 | Out-Null
L '  SmartScreen = Off (policy + shell)'

Write-Output 'STAGE2_COMPLETE'
