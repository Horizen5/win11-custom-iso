# SpeedTest_VM.ps1 - Create UNENCRYPTED UEFI Win11 VM for install-time benchmark
# ASCII only. Uses absolute paths.
param(
    [Parameter(Mandatory=$true)][string]$Name,
    [Parameter(Mandatory=$true)][string]$Iso,
    [int]$SizeGB = 80,
    [int]$MemMB  = 4096,
    [int]$Cpus   = 2,
    [int]$VncPort = 5901
)

$ErrorActionPreference = 'Stop'
$VMWARE = 'C:\Program Files\VMware\VMware Workstation'
$VDISK  = Join-Path $VMWARE 'vmware-vdiskmanager.exe'
$VBASE  = 'D:\Users\Administrator\Documents\Virtual Machines'

$dir  = Join-Path $VBASE $Name
$vmdk = Join-Path $dir "$Name.vmdk"
$vmx  = Join-Path $dir "$Name.vmx"

if (Test-Path $vmx) {
    Write-Host "ALREADY EXISTS: $vmx" -ForegroundColor Yellow
    exit 1
}
if (-not (Test-Path -LiteralPath $Iso)) {
    Write-Host "ISO NOT FOUND: $Iso" -ForegroundColor Red
    exit 1
}

Write-Host "[1/3] mkdir $dir"
New-Item -ItemType Directory -Force -Path $dir | Out-Null

Write-Host "[2/3] create ${SizeGB}GB virtual disk (nvme, thin)"
$vmdkName = "$Name.vmdk"
& $VDISK -c -s "${SizeGB}GB" -a lsilogic -t 0 $vmdk | Out-Null
if (-not (Test-Path $vmdk)) { Write-Host "DISK CREATE FAILED" -ForegroundColor Red; exit 1 }

Write-Host "[3/3] write vmx (UEFI, no encryption, no vTPM, VNC port $VncPort)"

$vmxText = @"
.encoding = "windows-1252"
config.version = "8"
virtualHW.version = "20"

displayName = "$Name"
guestOS = "windows11-64"

memsize = "$MemMB"
numvcpus = "$Cpus"
cpuid.coresPerSocket = "$Cpus"

firmware = "efi"
efi.bootOrder = "hdd,cdrom"

nvme0.present = "TRUE"
nvme0:0.present = "TRUE"
nvme0:0.deviceType = "disk"
nvme0:0.fileName = "$vmdkName"
nvme0:0.mode = "persistent"

sata0.present = "TRUE"
sata0:0.present = "TRUE"
sata0:0.deviceType = "cdrom-image"
sata0:0.fileName = "$Iso"
sata0:0.startConnected = "TRUE"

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

# ---- benchmark: VNC capture (no GUI window needed) ----
RemoteDisplay.vnc.enabled = "TRUE"
RemoteDisplay.vnc.port = "$VncPort"
RemoteDisplay.vnc.ip = "127.0.0.1"

# ---- NO encryption / NO vTPM on purpose ----

extendedConfigFile = "$Name.vmxf"
"@

Set-Content -LiteralPath $vmx -Value $vmxText -Encoding ASCII
Write-Host "OK: $vmx" -ForegroundColor Green
