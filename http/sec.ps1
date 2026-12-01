# step 1: allow blank-password accounts for programmatic logon (enables vmrun)
reg add "HKLM\SYSTEM\CurrentControlSet\Control\Lsa" /v LimitBlankPasswordUse /t REG_DWORD /d 0 /f
# step 2: dump security-center diagnostics to a file
$o='C:\sec_chk.txt'
'=== 1. SecHealthUI appx ===' | Out-File $o -Encoding utf8
Get-AppxPackage *SecHealthUI* | Format-List Name,Status,InstallLocation | Out-File $o -Append -Encoding utf8
'=== 2. SecurityHealth dir ===' | Out-File $o -Append -Encoding utf8
Test-Path 'C:\Windows\System32\SecurityHealth' | Out-File $o -Append -Encoding utf8
Get-ChildItem 'C:\Windows\System32\SecurityHealth' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name | Out-File $o -Append -Encoding utf8
'=== 3. services ===' | Out-File $o -Append -Encoding utf8
Get-Service SecurityHealthService,wscsvc,WdNisSvc,WinDefend,mpssvc -ErrorAction SilentlyContinue | Select-Object Name,Status,StartType | Format-Table -AutoSize | Out-File $o -Append -Encoding utf8
'=== 4. Defender ===' | Out-File $o -Append -Encoding utf8
Get-MpComputerStatus | Select-Object AMRunningMode,RealTimeProtectionEnabled,AntivirusEnabled | Format-List | Out-File $o -Append -Encoding utf8
'=== 5. OS ===' | Out-File $o -Append -Encoding utf8
(Get-CimInstance Win32_OperatingSystem).Caption | Out-File $o -Append -Encoding utf8
'=== DONE ===' | Out-File $o -Append -Encoding utf8
type C:\sec_chk.txt
