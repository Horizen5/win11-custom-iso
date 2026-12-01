# Stage 4: remove SecHealthUI appx bundle + leftover SecurityHealth dlls.
param()
$ErrorActionPreference = 'Continue'
$log = 'D:\iso_build\work\v5_trim.log'
$img = 'D:\iso_build\mountpro'
function L($m) {
    $t = Get-Date -Format 'HH:mm:ss'
    "$t $m" | Out-File -Append -FilePath $log -Encoding utf8
    Write-Output "$t $m"
}
function TakeOwn([string]$p) {
    try {
        $a = Get-Acl $p
        $a.SetOwner([System.Security.Principal.NTAccount]'BUILTIN\Administrators')
        Set-Acl -Path $p -AclObject $a -EA SilentlyContinue
        $b = Get-Acl $p
        $r = New-Object System.Security.AccessControl.FileSystemAccessRule('BUILTIN\Administrators','FullControl','ContainerInherit,ObjectInherit','None','Allow')
        $b.SetAccessRule($r)
        Set-Acl -Path $p -AclObject $b -EA SilentlyContinue
    } catch {}
}

L '=== [S4-A] delete Microsoft.SecHealthUI bundle folder ==='
$p = Join-Path $img 'Program Files\WindowsApps\Microsoft.SecHealthUI_1000.26100.9457.0_x64__8wekyb3d8bbwe'
if (Test-Path $p) {
    TakeOwn $p
    Get-ChildItem $p -Recurse -Force -EA SilentlyContinue | ForEach-Object { TakeOwn $_.FullName }
    try { Remove-Item $p -Recurse -Force -EA Stop; L '  DELETED SecHealthUI bundle' }
    catch {
        try { [System.IO.Directory]::Delete($p,$true); L '  DELETED(io) SecHealthUI bundle' }
        catch { L "  FAILED: $($_.Exception.Message)" }
    }
} else { L '  absent' }

L '=== [S4-B] delete leftover SecurityHealth dlls ==='
foreach ($f in @('SecurityHealthCore.dll','SecurityHealthSsoUdk.dll','SecurityHealthUdk.dll')) {
    $fp = Join-Path $img "Windows\System32\$f"
    if (Test-Path $fp) {
        TakeOwn $fp
        try { Remove-Item $fp -Force -EA Stop; L "  DEL $f" } catch { L "  FAIL $f" }
    } else { L "  absnt $f" }
}

Write-Output 'STAGE4_COMPLETE'
