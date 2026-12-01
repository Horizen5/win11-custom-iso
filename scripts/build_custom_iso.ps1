# build_custom_iso.ps1
# 把基底 Win11 ISO 的 Pro 映像注入 6 个工具后，重封为 BIOS+UEFI 双启 ISO
$ErrorActionPreference = 'Stop'
$base = 'D:\iso_build'
$isoPath = "$base\Win11_base.iso"
$mount = "$base\mount"
$isoRoot = "$base\iso_root"
$boot = "$base\bootfiles"
$work = "$base\work"
New-Item -ItemType Directory -Force -Path $mount, $isoRoot, $boot, $work | Out-Null

# 优先用 ADK 自带 DISM/oscdimg（对 24H2 映像更稳）
$adk = "${env:ProgramFiles(x86)}\Windows Kits\10\Assessment and Deployment Kit\Deployment Tools\amd64"
$dism = if (Test-Path "$adk\DISM\dism.exe") { "$adk\DISM\dism.exe" } else { 'dism.exe' }
$oscdimg = if (Test-Path "$adk\Oscdimg\oscdimg.exe") { "$adk\Oscdimg\oscdimg.exe" } else { 'oscdimg.exe' }
Write-Output ("使用的 DISM: $dism")
Write-Output ("使用的 oscdimg: $oscdimg")

# ---------- 1. 挂载基底 ISO ----------
Write-Output '挂载基底 ISO...'
$img = Mount-DiskImage -ImagePath $isoPath -PassThru
$drive = (($img | Get-Volume).DriveLetter) + ':\'
Write-Output ("ISO 挂载于 $drive")

# ---------- 2. 提取启动文件 ----------
Copy-Item "$drive boot\etfsboot.com" $boot -Force
Copy-Item "$drive efi\microsoft\boot\efisys.bin" $boot -Force
Write-Output '已提取 etfsboot.com / efisys.bin'

# ---------- 3. 复制 ISO 内容(跳过 sources\install.* 稍后替换) ----------
Write-Output '复制 ISO 内容到 iso_root...'
robocopy "$drive" "$isoRoot" /E /XD sources /R:1 /W:1 /NFL /NDL /NJH /NJS | Out-Null
robocopy "$drive sources" "$isoRoot\sources" /E /XF install.wim install.esd boot.wim /R:1 /W:1 /NFL /NDL /NJH /NJS | Out-Null

# ---------- 4. 定位 Pro 索引 ----------
$srcWim = if (Test-Path "$drive sources\install.wim") { "$drive sources\install.wim" } else { "$drive sources\install.esd" }
Write-Output "分析映像: $srcWim"
$info = & $dism /English /Get-ImageInfo /ImageFile:$srcWim
$idx = $null
foreach ($line in $info) {
    if ($line -match 'Index : (\d+)') { $cur = [int]$Matches[1] }
    if ($line -match 'Name :\s*(.*)') { $name = $Matches[1].Trim() }
    if ($name -and $name -eq 'Windows 11 Pro') { $idx = $cur; break }
}
if (-not $idx) {
    # 退而求其次：含 Pro 的首个
    $cur = $null; $name = $null
    foreach ($line in $info) {
        if ($line -match 'Index : (\d+)') { $cur = [int]$Matches[1] }
        if ($line -match 'Name :\s*(.*)') { $name = $Matches[1].Trim() }
        if ($name -and $name -match 'Pro' -and $name -notmatch 'Education|Workstation') { $idx = $cur; break }
    }
}
if (-not $idx) { throw '未找到 Windows 11 Pro 索引' }
Write-Output ("选定索引: $idx (Windows 11 Pro)")

# ---------- 5. 导出 Pro 为单一 wim ----------
$proWim = "$work\install_pro.wim"
Write-Output "导出 Pro 映像..."
& $dism /English /Export-Image /SourceImageFile:$srcWim /SourceIndex:$idx /DestinationImageFile:$proWim | Out-Null

# ---------- 6. 挂载可写 ----------
Write-Output '挂载映像以注入工具...'
& $dism /Mount-Image /ImageFile:$proWim /Index:1 /MountDir:$mount /Writable | Out-Null

# ---------- 7. 注入 6 个工具 ----------
$tools = @(
    @{ Name='HiBit Uninstaller'; Src="$base\tools\HiBit Uninstaller\卸载神器HiBit_Uninstaller.exe"; Dst="$mount\Program Files\HiBit Uninstaller"; Exe='卸载神器HiBit_Uninstaller.exe' },
    @{ Name='Wise Care 365';     Src="$base\tools\WiseCare\Wise Care 365.exe";                  Dst="$mount\Program Files\WiseCare";        Exe='Wise Care 365.exe' },
    @{ Name='WinRAR';            Src="$base\tools\WinRAR";                                      Dst="$mount\Program Files\WinRAR";        Exe='WinRAR.exe' },
    @{ Name='Clash Verge';       Src="$base\tools\Clash Verge";                                Dst="$mount\Program Files\Clash Verge";   Exe='clash-verge.exe' },
    @{ Name='Everything';        Src="$base\tools\Everything";                                 Dst="$mount\Program Files\Everything";     Exe='Everything.exe' },
    @{ Name='WizTree';           Src="$base\tools\WizTree";                                    Dst="$mount\Program Files\WizTree";       Exe='WizTree64.exe' }
)
$ws = New-Object -ComObject WScript.Shell
$startMenu = "$mount\Users\Default\AppData\Roaming\Microsoft\Windows\Start Menu\Programs"
New-Item -ItemType Directory -Force -Path $startMenu | Out-Null
foreach ($t in $tools) {
    Copy-Item $t.Src $t.Dst -Recurse -Force
    $target = Join-Path $t.Dst $t.Exe
    $lnk = Join-Path $startMenu ($t.Name + '.lnk')
    $sc = $ws.CreateShortcut($lnk)
    $sc.TargetPath = $target
    $sc.WorkingDirectory = Split-Path $target
    $sc.Save()
    Write-Output ("已注入: " + $t.Name)
}

# ---------- 8. 提交 ----------
Write-Output '提交映像修改...'
& $dism /Unmount-Image /MountDir:$mount /Commit | Out-Null

# ---------- 9. 导出为高压缩 ESD(控体积) ----------
$dstEsm = "$isoRoot\sources\install.esd"
Write-Output "导出为 ESD(Recovery 压缩)..."
& $dism /English /Export-Image /SourceImageFile:$proWim /SourceIndex:1 /DestinationImageFile:$dstEsm /Compress:Recovery | Out-Null

# ---------- 10. 重封 ISO(BIOS+UEFI 双启) ----------
$timestamp = Get-Date -Format 'MM/dd/yyyy,HH:mm:ss'
$outIso = "$base\Win11_custom.iso"
Write-Output "重封 ISO -> $outIso"
& $oscdimg -bootdata:2`#p0`,e`,b"$boot\etfsboot.com"`#pEF`,e`,b"$boot\efisys.bin" -u2 -udfver102 -t"$timestamp" "$isoRoot" "$outIso"
Write-Output ('完成。ISO 大小: ' + [math]::Round((Get-Item $outIso).Length/1GB,2) + ' GB')
