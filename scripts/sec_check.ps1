$ErrorActionPreference='SilentlyContinue'
$o='C:\sec_chk.txt'
"=== 1. SecHealthUI appx package ===" | Out-File $o -Encoding utf8
Get-AppxPackage *SecHealthUI* | Format-List Name,Status,InstallLocation | Out-File $o -Append -Encoding utf8
"=== 2. SecurityHealth platform dir ===" | Out-File $o -Append -Encoding utf8
Test-Path 'C:\Windows\System32\SecurityHealth' | Out-File $o -Append -Encoding utf8
Get-ChildItem 'C:\Windows\System32\SecurityHealth' -ErrorAction SilentlyContinue | Select-Object Name | Out-File $o -Append -Encoding utf8
"=== 3. services ===" | Out-File $o -Append -Encoding utf8
Get-Service SecurityHealthService,wscsvc,WdNisSvc,WinDefend,mpssvc -ErrorAction SilentlyContinue | Select-Object Name,Status,StartType | Format-Table -AutoSize | Out-File $o -Append -Encoding utf8
"=== 4. Defender status ===" | Out-File $o -Append -Encoding utf8
Get-MpComputerStatus | Select-Object AMRunningMode,RealTimeProtectionEnabled,AntivirusEnabled | Format-List | Out-File $o -Append -Encoding utf8
"=== 5. optional feature / OS build ===" | Out-File $o -Append -Encoding utf8
(Get-CimInstance Win32_OperatingSystem).Caption | Out-File $o -Append -Encoding utf8
(Get-CimInstance Win32_OperatingSystem).BuildNumber | Out-File $o -Append -Encoding utf8
"=== DONE ===" | Out-File $o -Append -Encoding utf8
Write-Host 'SEC_CHK_DONE'
