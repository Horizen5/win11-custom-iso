$ErrorActionPreference = 'Continue'
$log = 'C:\sec_fix.txt'
if (Test-Path $log) { Remove-Item $log -Force }
function L($m) { $m | Out-File $log -Append -Encoding utf8 }

L "===== BEFORE ====="
$before = sc.exe qc SecurityHealthService 2>&1 | Out-String
L $before
$q0 = Get-Service SecurityHealthService | Format-List Name,Status,StartType,DisplayName | Out-String
L $q0
L ("reg Start = " + (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\SecurityHealthService' -Name Start -EA SilentlyContinue).Start)

$key = 'HKLM:\SYSTEM\CurrentControlSet\Services\SecurityHealthService'

L "===== STEP1: fix Start via registry ====="
try {
    Set-ItemProperty -Path $key -Name Start -Value 2 -Type DWord -Force -EA Stop
    L "Set-ItemProperty Start=2 OK"
} catch {
    L ("Set-ItemProperty FAILED: " + $_.Exception.Message)
    $r = reg.exe add $key.Replace(':','') /v Start /t REG_DWORD /d 2 /f 2>&1 | Out-String
    L ("reg.exe add -> " + $r)
}

L "===== STEP2: try sc config ====="
$sc1 = sc.exe config SecurityHealthService start= auto 2>&1 | Out-String
L $sc1

L "===== STEP3: verify Start ====="
L ("reg Start now = " + (Get-ItemProperty $key -Name Start -EA SilentlyContinue).Start)

L "===== STEP4: start service ====="
$s1 = Start-Service SecurityHealthService -EA SilentlyContinue -ErrorVariable ev1 2>&1 | Out-String
L ("Start-Service -> " + $s1)
if ($ev1) { L ("Start-Service ERR: " + ($ev1 | Out-String)) }
$s2 = sc.exe start SecurityHealthService 2>&1 | Out-String
L ("sc start -> " + $s2)

L "===== STEP5: check dependencies ====="
$dep = @('SecurityHealthService','wscsvc','WinDefend','SecurityHealthHost','mpssvc')
foreach ($d in $dep) {
    try {
        $sv = Get-Service $d -EA Stop
        L ("{0,-24} {1,-10} {2}" -f $sv.Name, $sv.Status, $sv.StartType)
    } catch { L ("$d  NOT FOUND") }
}

L "===== AFTER ====="
L (Get-Service SecurityHealthService | Format-List Name,Status,StartType | Out-String)

L "===== DONE ====="
Get-Content $log
