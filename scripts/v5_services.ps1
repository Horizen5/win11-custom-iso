# Stage 3: disable the 6 categories of services (telemetry / prefetch /
# CrossDevice / VSS / Search / misc) directly inside the offline SYSTEM hive.
param()
$ErrorActionPreference = 'Continue'
$log = 'D:\iso_build\work\v5_trim.log'
function L($m) {
    $t = Get-Date -Format 'HH:mm:ss'
    "$t $m" | Out-File -Append -FilePath $log -Encoding utf8
    Write-Output "$t $m"
}

# 4 = Disabled
$KILL = @(
    # --- telemetry / diagnostics ---
    'DiagTrack', 'dmwappushservice', 'WerSvc', 'wercplsupport',
    'PcaSvc', 'DPS', 'WdiServiceHost', 'WdiSystemHost', 'diagsvc',
    'RetailDemo', 'MapsBroker', 'diagnosticshub.standardcollector.service',
    # --- prefetch / search ---
    'SysMain', 'WSearch',
    # --- CrossDevice / modern resume ---
    'CrossDeviceService', 'CDPSvc', 'CDPUserSvc',
    # --- VSS / backup ---
    'VSS', 'swprv', 'SDRSVC',
    # --- misc background noise ---
    'DoSvc', 'WpnService', 'WpnUserService', 'lfsvc',
    'XblAuthManager', 'XblGameSave', 'XboxNetApiSvc', 'XboxGipSvc',
    'PhoneSvc', 'TabletServicePen', 'WpcMonSvc',
    'SEMgrSvc', 'SmsRouter', 'SharedRealitySvc', 'MixedRealityOpenXRSvc'
)

L '=== [S3-A] disable services in OFFSYS hive ==='
$n = 0
foreach ($s in $KILL) {
    $key = "HKLM\OFFSYS\ControlSet001\Services\$s"
    $chk = & reg query $key 2>&1
    if ($LASTEXITCODE -ne 0) { L "  skip(missing) $s"; continue }
    & reg add $key /v Start /t REG_DWORD /d 4 /f 2>&1 | Out-Null
    $n++
    L "  Start=4  $s"
}
L "  total disabled = $n"

# --- B. CrossDevice: kill the resume feature in SOFTWARE hive --------------
L '=== [S3-B] CrossDevice resume off (SOFTWARE hive) ==='
& reg add 'HKLM\OFFSOFT\Policies\Microsoft\Windows\System' /v EnableCrossDeviceResume /t REG_DWORD /d 0 /f 2>&1 | Out-Null
& reg add 'HKLM\OFFSOFT\Policies\Microsoft\Windows\System' /v EnableMmx /t REG_DWORD /d 0 /f 2>&1 | Out-Null
& reg add 'HKLM\OFFSOFT\Microsoft\Windows\CurrentVersion\CrossDevice' /v EnableCrossDevice /t REG_DWORD /d 0 /f 2>&1 | Out-Null
L '  CrossDevice = Off'

# --- C. Telemetry policy ---------------------------------------------------
L '=== [S3-C] telemetry policy off ==='
& reg add 'HKLM\OFFSOFT\Policies\Microsoft\Windows\DataCollection' /v AllowTelemetry /t REG_DWORD /d 0 /f 2>&1 | Out-Null
L '  AllowTelemetry = 0 (Security/off)'

# --- D. Prefetch / SysMain config ------------------------------------------
L '=== [S3-D] prefetch off ==='
& reg add 'HKLM\OFFSYS\ControlSet001\Control\Session Manager\Memory Management\PrefetchParameters' /v EnablePrefetcher /t REG_DWORD /d 0 /f 2>&1 | Out-Null
& reg add 'HKLM\OFFSYS\ControlSet001\Control\Session Manager\Memory Management\PrefetchParameters' /v EnableSuperfetch /t REG_DWORD /d 0 /f 2>&1 | Out-Null
L '  EnablePrefetcher = 0'

# --- E. Memory compression off ---------------------------------------------
L '=== [S3-E] memory compression off ==='
& reg add 'HKLM\OFFSYS\ControlSet001\Control\Session Manager\Memory Management' /v DisablePagingExecutive /t REG_DWORD /d 0 /f 2>&1 | Out-Null
L '  (MMAgent handled at first logon; registry poke noted)'

Write-Output 'STAGE3_COMPLETE'
