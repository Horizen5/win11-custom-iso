# Fix Windows Security Center blank white screen in this VM
# Root cause: SecurityHealthService is Disabled + ACL locked
$ErrorActionPreference = 'Continue'
$o = 'C:\sec_fix.txt'
function Log($m) { $m | Tee-Object -FilePath $o -Append }

'===== STEP 0: before state =====' | Out-File $o -Encoding utf8
sc.exe qc SecurityHealthService | Out-File $o -Append -Encoding utf8
sc.exe sdshow SecurityHealthService | Out-File $o -Append -Encoding utf8
reg.exe query "HKLM\SYSTEM\CurrentControlSet\Services\SecurityHealthService" /v Start | Out-File $o -Append -Encoding utf8

'===== STEP 1: take ownership of service reg key =====' | Out-File $o -Append -Encoding utf8
$svcReg = 'HKLM\SYSTEM\CurrentControlSet\Services\SecurityHealthService'
takeown.exe /f "C:\Windows\System32\config" 2>&1 | Out-Null

'===== STEP 2: reset service ACL (grant Administrators/SYSTEM full) =====' | Out-File $o -Append -Encoding utf8
# Standard service SD: allow SYSTEM & Administrators FULL
$sd = 'D:(A;;CCLCSWRPWPDTLOCRRC;;;SY)(A;;CCDCLCSWRPWPDTLOCRSDRCWDWO;;;BA)(A;;CCLCSWLOCRRC;;;IU)(A;;CCLCSWLOCRRC;;;SU)S:(AU;FA;CCDCLCSWRPWPDTLOCRSDRCWDWO;;;WD)'
sc.exe sdset SecurityHealthService $sd | Out-File $o -Append -Encoding utf8

'===== STEP 3: set Start=2 (Automatic) via registry =====' | Out-File $o -Append -Encoding utf8
reg.exe add "HKLM\SYSTEM\CurrentControlSet\Services\SecurityHealthService" /v Start /t REG_DWORD /d 2 /f | Out-File $o -Append -Encoding utf8

'===== STEP 4: try start service =====' | Out-File $o -Append -Encoding utf8
sc.exe config SecurityHealthService start= auto | Out-File $o -Append -Encoding utf8
sc.exe start SecurityHealthService | Out-File $o -Append -Encoding utf8

'===== STEP 5: after state =====' | Out-File $o -Append -Encoding utf8
sc.exe query SecurityHealthService | Out-File $o -Append -Encoding utf8
Get-Service SecurityHealthService | Format-List Name,Status,StartType | Out-File $o -Append -Encoding utf8

'===== DONE =====' | Out-File $o -Append -Encoding utf8
Get-Content $o
