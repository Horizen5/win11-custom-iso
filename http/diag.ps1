# READ-ONLY diagnostics for SecurityHealthService
$ErrorActionPreference = 'Continue'
$o = 'C:\sec_diag.txt'
'===== sc qc (config) =====' | Out-File $o -Encoding utf8
sc.exe qc SecurityHealthService 2>&1 | Out-File $o -Append -Encoding utf8
'===== sc query =====' | Out-File $o -Append -Encoding utf8
sc.exe query SecurityHealthService 2>&1 | Out-File $o -Append -Encoding utf8
'===== service SD (current ACL) =====' | Out-File $o -Append -Encoding utf8
sc.exe sdshow SecurityHealthService 2>&1 | Out-File $o -Append -Encoding utf8
'===== registry Start value =====' | Out-File $o -Append -Encoding utf8
reg.exe query "HKLM\SYSTEM\CurrentControlSet\Services\SecurityHealthService" /v Start 2>&1 | Out-File $o -Append -Encoding utf8
'===== key ACL (icacls) =====' | Out-File $o -Append -Encoding utf8
reg.exe query "HKLM\SYSTEM\CurrentControlSet\Services\SecurityHealthService" /s 2>&1 | Select-Object -First 30 | Out-File $o -Append -Encoding utf8
'===== binary exists? =====' | Out-File $o -Append -Encoding utf8
sc.exe qc SecurityHealthService 2>&1 | Select-String "BINARY_PATH_NAME" | Out-File $o -Append -Encoding utf8
'===== DONE =====' | Out-File $o -Append -Encoding utf8
Get-Content $o
