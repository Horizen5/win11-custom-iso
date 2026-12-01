$ErrorActionPreference = 'Continue'
$log = 'C:\sec_fix2.txt'
if (Test-Path $log) { Remove-Item $log -Force }
function L($m) { $m | Out-File $log -Append -Encoding utf8 }

$svc = 'SecurityHealthService'
$keyPath = "SYSTEM\CurrentControlSet\Services\$svc\Security"

L "===== STEP A: current SD ====="
$cur = (Get-ItemProperty "HKLM:\$keyPath" -Name Security -EA SilentlyContinue).Security
L ("SD bytes: " + ($cur -join ','))

L "===== STEP B: take ownership + grant write on Security key ====="
# Use RegistryKey to open with TakeOwnership then ChangePermissions
$rk = [Microsoft.Win32.Registry]::LocalMachine
$sub = $rk.OpenSubKey($keyPath, [Microsoft.Win32.RegistryKeyPermissionCheck]::ReadWriteSubTree, [System.Security.AccessControl.RegistryRights]::TakeOwnership)
try {
    $acl = $sub.GetAccessControl([System.Security.AccessControl.AccessControlSections]::Owner)
    $me = New-Object System.Security.Principal.NTAccount("Administrators")
    $acl.SetOwner($me)
    $sub.SetAccessControl($acl)
    L "TakeOwnership OK"
} catch { L ("TakeOwnership FAILED: " + $_.Exception.Message) }
$sub.Close()

$sub2 = $rk.OpenSubKey($keyPath, [Microsoft.Win32.RegistryKeyPermissionCheck]::ReadWriteSubTree, [System.Security.AccessControl.RegistryRights]::ChangePermissions)
try {
    $acl2 = $sub2.GetAccessControl()
    $rule = New-Object System.Security.AccessControl.RegistryAccessRule("Administrators", "FullControl", "Allow")
    $acl2.AddAccessRule($rule)
    $ruleS = New-Object System.Security.AccessControl.RegistryAccessRule("SYSTEM", "FullControl", "Allow")
    $acl2.AddAccessRule($ruleS)
    $sub2.SetAccessControl($acl2)
    L "Grant FullControl OK"
} catch { L ("Grant FAILED: " + $_.Exception.Message) }
$sub2.Close()

L "===== STEP C: write standard service SD ====="
$sd = 'D:(A;;CCLCSWRPWPDTLOCRRC;;;SY)(A;;CCDCLCSWRPWPDTLOCRSDRCWDWO;;;BA)(A;;CCLCSWLOCRRC;;;IU)(A;;CCLCSWLOCRRC;;;SU)'
try {
    $g = New-Object System.Security.AccessControl.CommonSecurityDescriptor($false, $false, $sd)
    $bin = New-Object byte[] $g.BinaryLength
    $g.GetBinaryForm($bin, 0)
    Set-ItemProperty "HKLM:\$keyPath" -Name Security -Value $bin -Type Binary -Force
    L ("Wrote SD binary, len=" + $bin.Length)
    L ("new SD bytes: " + ($bin -join ','))
} catch { L ("Write SD FAILED: " + $_.Exception.Message) }

L "===== STEP D: ensure Start=2 ====="
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\$svc" -Name Start -Value 2 -Type DWord -Force
L ("Start = " + (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\$svc" -Name Start).Start)

L "===== STEP E: sc config + start ====="
$r1 = sc.exe config $svc start= auto 2>&1 | Out-String
L ("config -> " + $r1)
$r2 = sc.exe start $svc 2>&1 | Out-String
L ("start -> " + $r2)

L "===== STEP F: verify ====="
L (Get-Service $svc | Format-List Name,Status,StartType | Out-String)

L "===== DONE ====="
Get-Content $log
