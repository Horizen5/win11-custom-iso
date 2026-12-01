# Stage 2b: take ownership on Defender payload, then delete.
param()
$ErrorActionPreference = 'Continue'
$log = 'D:\iso_build\work\v5_trim.log'
$img = 'D:\iso_build\mountpro'
function L($m) {
    $t = Get-Date -Format 'HH:mm:ss'
    "$t $m" | Out-File -Append -FilePath $log -Encoding utf8
    Write-Output "$t $m"
}

# Helper: recursively set owner + grant full control, then delete.
function GrantAndDelete([string]$path) {
    if (-not (Test-Path $path)) { L "  absent  $path"; return $false }
    $acl = Get-Acl $path
    if ($acl.Owner -ne 'BUILTIN\Administrators') {
        $acl.SetOwner([System.Security.Principal.NTAccount]'BUILTIN\Administrators')
        try { Set-Acl -Path $path -AclObject $acl -EA Stop } catch { L "  setowner-fail $path : $($_.Exception.Message)" }
    }
    $acl2 = Get-Acl $path
    $rule = New-Object System.Security.AccessControl.FileSystemAccessRule(
        'BUILTIN\Administrators', 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')
    $acl2.SetAccessRule($rule)
    try { Set-Acl -Path $path -AclObject $acl2 -EA Stop } catch { L "  setacl-fail $path" }

    # recurse: fix owner on every child, then delete bottom-up
    Get-ChildItem $path -Recurse -Force -EA SilentlyContinue | ForEach-Object {
        try {
            $a = Get-Acl $_.FullName
            if ($a.Owner -ne 'BUILTIN\Administrators') {
                $a.SetOwner([System.Security.Principal.NTAccount]'BUILTIN\Administrators')
                Set-Acl -Path $_.FullName -AclObject $a -EA SilentlyContinue
            }
            $b = Get-Acl $_.FullName
            $r2 = New-Object System.Security.AccessControl.FileSystemAccessRule(
                'BUILTIN\Administrators', 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')
            $b.SetAccessRule($r2)
            Set-Acl -Path $_.FullName -AclObject $b -EA SilentlyContinue
        } catch {}
    }
    try {
        Remove-Item $path -Recurse -Force -EA Stop
        L "  DELETED $path"
        return $true
    } catch {
        try {
            [System.IO.Directory]::Delete($path, $true)
            L "  DELETED(io) $path"
            return $true
        } catch {
            L "  FAILED  $path : $($_.Exception.Message)"
            return $false
        }
    }
}

L '=== [S2b-A] take-ownership + delete Defender directories ==='
foreach ($p in @(
    'Program Files\Windows Defender',
    'Program Files\Windows Defender Advanced Threat Protection',
    'ProgramData\Microsoft\Windows Defender',
    'ProgramData\Microsoft\Windows Defender Advanced Threat Protection',
    'Windows\System32\SecurityHealth')) {
    GrantAndDelete (Join-Path $img $p) | Out-Null
}

L '=== [S2b-B] take-ownership + delete Defender binaries ==='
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
    'Windows\System32\smartscreenps.dll'
)
foreach ($p in $files) {
    $f = Join-Path $img $p
    if (-not (Test-Path $f)) { L "  absnt $p"; continue }
    $sz = (Get-Item $f -Force).Length
    try {
        $a = Get-Acl $f
        $a.SetOwner([System.Security.Principal.NTAccount]'BUILTIN\Administrators')
        Set-Acl -Path $f -AclObject $a -EA SilentlyContinue
        $b = Get-Acl $f
        $r = New-Object System.Security.AccessControl.FileSystemAccessRule('BUILTIN\Administrators','FullControl','Allow')
        $b.SetAccessRule($r)
        Set-Acl -Path $f -AclObject $b -EA SilentlyContinue
        Remove-Item $f -Force -EA Stop
        L ("  DEL {0,-46} {1,8:N0} KB" -f (Split-Path $p -Leaf), ($sz/1KB))
    } catch { L "  FAIL $p : $($_.Exception.Message)" }
}

L '--- STAGE 2b DONE ---'
Write-Output 'STAGE2B_COMPLETE'
