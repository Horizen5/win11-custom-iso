# NewVM.ps1 - 一键创建"不加密"的 Windows 11 虚拟机
# 用法：双击同目录的 NewVM.cmd，或命令行：
#   powershell -ExecutionPolicy Bypass -File NewVM.ps1 -Name "Win11_Test" -Iso "D:\ISO\xxx.iso"
# 特点：不加密、无 vTPM、不要密码；如需 TPM 又不想加密，把 vmx 里
#       managedvm.autoAddVTPM = "software" 那一行的注释去掉即可。

param(
    [string]$Name = "",
    [string]$Iso  = "D:\ISO\Windows11_26H2_zh-cn_26300.9457.iso",
    [int]$SizeGB  = 80,
    [int]$MemMB   = 4096,
    [int]$Cpus    = 2,
    [switch]$Open
)

$ErrorActionPreference = 'Stop'
$VMWARE = 'C:\Program Files\VMware\VMware Workstation'
$VDISK  = Join-Path $VMWARE 'vmware-vdiskmanager.exe'
$VBASE  = 'D:\Users\Administrator\Documents\Virtual Machines'

Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "   一键创建 Windows 11 虚拟机（不加密 / 无密码）" -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan

if (-not $Name) {
    $Name = Read-Host "请输入虚拟机名称（建议英文+数字，例如 Win11_Test）"
}
if (-not $Name) { Write-Host "名称不能为空，已取消。" -ForegroundColor Red; exit 1 }

$dir  = Join-Path $VBASE $Name
$vmdk = Join-Path $dir "$Name.vmdk"
$vmx  = Join-Path $dir "$Name.vmx"

if (Test-Path $vmx) {
    Write-Host "已存在同名虚拟机：$vmx" -ForegroundColor Yellow
    Write-Host "换个名字，或先删掉它再试。" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "[1/3] 创建目录： $dir"
New-Item -ItemType Directory -Force -Path $dir | Out-Null

Write-Host "[2/3] 创建 ${SizeGB}GB 动态磁盘（这是秒级操作）..."
& $VDISK -c -s "${SizeGB}GB" -a lsilogic -t 0 $vmdk | Out-Null
if (-not (Test-Path $vmdk)) { Write-Host "磁盘创建失败！" -ForegroundColor Red; exit 1 }

Write-Host "[3/3] 写入 VM 配置（不加密 / 无 TPM / BIOS 引导）..."

$cdrom = ""
if ($Iso -and (Test-Path -LiteralPath $Iso)) {
    $cdrom = @"
sata0:1.present = "TRUE"
sata0:1.deviceType = "cdrom-image"
sata0:1.fileName = "$Iso"
sata0:1.startConnected = "TRUE"
"@
} else {
    Write-Host "    提示：ISO 未找到（$Iso），先不挂光驱，之后可在设置里挂。" -ForegroundColor Yellow
}

$vmxText = @"
.encoding = "windows-1252"
config.version = "8"
virtualHW.version = "20"

displayName = "$Name"
guestOS = "windows10-64"

memsize = "$MemMB"
numvcpus = "$Cpus"
cpuid.coresPerSocket = "$Cpus"

firmware = "bios"
bios.bootOrder = "hdd,cdrom"

sata0.present = "TRUE"
sata0:0.present = "TRUE"
sata0:0.deviceType = "disk"
sata0:0.fileName = "$Name.vmdk"
sata0:0.mode = "persistent"
$cdrom
ethernet0.present = "TRUE"
ethernet0.connectionType = "nat"
ethernet0.virtualDev = "e1000"
ethernet0.addressType = "generated"
ethernet0.startConnected = "TRUE"

sound.present = "FALSE"
usb.present = "TRUE"
ehci.present = "TRUE"
tools.syncTime = "FALSE"
floppy0.present = "FALSE"

# ---- 关键：不加密、无 vTPM ----
# 如需 TPM 但不想每次输密码，去掉下面这行的 # 注释（软件级 TPM，无需加密）：
# managedvm.autoAddVTPM = "software"

extendedConfigFile = "$Name.vmxf"
"@

Set-Content -LiteralPath $vmx -Value $vmxText -Encoding ASCII

Write-Host ""
Write-Host "完成！虚拟机已创建：" -ForegroundColor Green
Write-Host "  $vmx" -ForegroundColor Green
Write-Host ""
Write-Host "打开方式：VMware Workstation → 文件 → 打开 → 选择上面的 .vmx"
Write-Host "（它会自动出现在左侧虚拟机库里）"
Write-Host ""
Write-Host "无 TPM 时装 Win11 若提示不满足要求：按 Shift+F10，依次执行："
Write-Host "  reg add HKLM\SYSTEM\Setup\LabConfig /v BypassTPMCheck /t REG_DWORD /d 1 /f"
Write-Host "  reg add HKLM\SYSTEM\Setup\LabConfig /v BypassSecureBootCheck /t REG_DWORD /d 1 /f"
Write-Host "  reg add HKLM\SYSTEM\Setup\LabConfig /v BypassRAMCheck /t REG_DWORD /d 1 /f"
Write-Host ""

if ($Open) { & (Join-Path $VMWARE 'vmware.exe') -t $vmx }
