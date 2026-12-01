# FixBenchVM.ps1 - rewrite bench vmx with UTF-8 encoding so Chinese ISO paths survive
$ErrorActionPreference = 'Stop'

$jobs = @(
  @{ Vmx = 'D:\Users\Administrator\Documents\Virtual Machines\Bench_26H2_Shunshou\Bench_26H2_Shunshou.vmx';
     Name = 'Bench_26H2_Shunshou';
     Iso = 'D:\iso_build\Win11_26H2_顺手版_v4_20261004.iso';
     VncPort = 5901 },
  @{ Vmx = 'D:\Users\Administrator\Documents\Virtual Machines\Bench_25H2_Buwangchuxin\Bench_25H2_Buwangchuxin.vmx';
     Name = 'Bench_25H2_Buwangchuxin';
     Iso = 'F:\电脑工具\系统镜像\Win 11\【不忘初心游戏版】Windows11_25H2_26200.9278_X64_无更新[精简版][3.41G](2026.8.30).iso';
     VncPort = 5902 }
)

foreach ($j in $jobs) {
    if (-not (Test-Path -LiteralPath $j.Iso)) {
        Write-Host "ISO MISSING: $($j.Iso)" -ForegroundColor Red
        continue
    }
    $vmxText = @"
.encoding = "UTF-8"
config.version = "8"
virtualHW.version = "20"

displayName = "$($j.Name)"
guestOS = "windows11-64"

memsize = "4096"
numvcpus = "2"
cpuid.coresPerSocket = "2"

firmware = "efi"
efi.bootOrder = "hdd,cdrom"

nvme0.present = "TRUE"
nvme0:0.present = "TRUE"
nvme0:0.deviceType = "disk"
nvme0:0.fileName = "$($j.Name).vmdk"
nvme0:0.mode = "persistent"

sata0.present = "TRUE"
sata0:1.present = "TRUE"
sata0:1.deviceType = "cdrom-image"
sata0:1.fileName = "$($j.Iso)"
sata0:1.startConnected = "TRUE"

ethernet0.present = "TRUE"
ethernet0.connectionType = "nat"
ethernet0.virtualDev = "e1000e"
ethernet0.addressType = "generated"
ethernet0.startConnected = "TRUE"

sound.present = "FALSE"
usb.present = "TRUE"
ehci.present = "TRUE"
tools.syncTime = "FALSE"
floppy0.present = "FALSE"
msg.autoAnswer = "TRUE"

RemoteDisplay.vnc.enabled = "TRUE"
RemoteDisplay.vnc.port = "$($j.VncPort)"
RemoteDisplay.vnc.ip = "127.0.0.1"

extendedConfigFile = "$($j.Name).vmxf"
"@
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($j.Vmx, $vmxText, $utf8NoBom)
    Write-Host "REWRITTEN: $($j.Vmx)" -ForegroundColor Green
}

Write-Host ""
Write-Host "=== verify ==="
foreach ($j in $jobs) {
    $t = [System.IO.File]::ReadAllText($j.Vmx, [System.Text.Encoding]::UTF8)
    ($t -split "`r?`n") | Where-Object { $_ -match 'encoding|firmware|cdrom-image|sata0:1.fileName|vnc.port|displayName' } | ForEach-Object { Write-Host ("  " + $_) }
    Write-Host ""
}
