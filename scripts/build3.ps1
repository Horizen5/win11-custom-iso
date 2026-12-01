$ErrorActionPreference='Stop'
$log='D:\iso_build\build.log'
Set-Content -Path $log -Value $null
function Log($m){ $t=Get-Date -Format 'HH:mm:ss'; "$t $m" | Out-File -Append -FilePath $log; Write-Host $m }
function Run-Dism($dargs){
    $r = & dism @dargs 2>&1
    $r | Out-File -Append -FilePath $log
    if($LASTEXITCODE -ne 0){ throw "DISM FAILED (exit $LASTEXITCODE): $(($r | Out-String).Trim())" }
}
try {
    $base='D:\ISO\Windows11_26H2_zh-cn_26300.9457.iso'
    $root='D:\iso_build\iso_root'
    $work='D:\iso_build\work'
    $mount='D:\iso_build\mount'
    $mk='C:\Program Files\VMware\VMware Workstation\mkisofs.exe'

    # Safety: detach any leftover mounted image before deleting dirs
    Log 'Detaching any leftover mounted image...'
    dism /English /Unmount-Image /MountDir:"$mount" /Discard 2>&1 | Out-File -Append -FilePath $log

    if(Test-Path $root){ Remove-Item $root -Recurse -Force }
    if(Test-Path $work){ Remove-Item $work -Recurse -Force }
    if(Test-Path $mount){ Remove-Item $mount -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $root,$work,$mount | Out-Null

    # 1) Mount base ISO (read-only)
    Log 'Mounting base ISO...'
    $v=Mount-DiskImage -ImagePath $base -PassThru | Get-Volume
    $src=$v.DriveLetter+':'
    Start-Sleep -Seconds 3

    # 2) Copy everything except install.wim / install.esd
    Log 'Robocopying ISO content (excluding install.wim)...'
    robocopy "$src\" "$root\" /E /XF install.wim install.esd /R:2 /W:2 /NFL /NDL /NJH | Out-File -Append -FilePath $log
    Log 'Content copy finished'

    # 3) Export Windows 11 Pro (index 4) -> working wim (Fast)
    Log 'Exporting Windows 11 Pro (index 4) to working wim...'
    Run-Dism @('/English','/Export-Image','/SourceImageFile:'+"$src\sources\install.wim",'/SourceIndex:4','/DestinationImageFile:'+"$work\install.wim",'/Compress:Fast')
    Log 'Export done'

    Dismount-DiskImage -ImagePath $base | Out-Null
    Log 'Base dismounted'

    # 4) Mount working wim (default = writable)
    Log 'Mounting working wim...'
    Run-Dism @('/English','/Mount-Image','/ImageFile:'+"$work\install.wim",'/Index:1','/MountDir:'+"$mount")
    if(-not (Test-Path (Join-Path $mount 'Windows'))){ throw 'Mount did not produce a Windows directory' }
    Log 'Mount OK'

    # 5) Inject 6 tools
    $PF=Join-Path $mount 'Program Files'
    $tools='D:\iso_build\tools'
    function Copy-Tool($srcPath, $dstRel){
        $d=Join-Path $PF $dstRel
        New-Item -ItemType Directory -Force -Path (Split-Path $d) | Out-Null
        if(Test-Path $srcPath -PathType Container){ Copy-Item -Path $srcPath -Destination $d -Recurse -Force }
        else { Copy-Item -Path $srcPath -Destination $d -Force }
        Log "Copied: $dstRel"
    }
    $hibit=Get-ChildItem -Path (Join-Path $tools 'HiBit Uninstaller') -Filter '*HiBit_Uninstaller.exe' | Select-Object -First 1
    if(-not $hibit){ throw 'HiBit exe not found' }
    Copy-Tool $hibit.FullName ('HiBit Uninstaller\'+$hibit.Name)
    Copy-Tool (Join-Path $tools 'WiseCare\Wise Care 365.exe') 'WiseCare\Wise Care 365.exe'
    Copy-Tool (Join-Path $tools 'Clash Verge') 'Clash Verge'
    Copy-Tool (Join-Path $tools 'Everything') 'Everything'
    Copy-Tool (Join-Path $tools 'WizTree') 'WizTree'
    Copy-Tool (Join-Path $tools 'WinRAR') 'WinRAR'

    # 6) Shortcuts in Default Start Menu + Public Desktop
    $ws=New-Object -ComObject WScript.Shell
    $smDir=Join-Path $mount 'Users\Default\AppData\Roaming\Microsoft\Windows\Start Menu\Programs'
    $dtDir=Join-Path $mount 'Users\Public\Desktop'
    New-Item -ItemType Directory -Force -Path $smDir | Out-Null
    $links=@(
        @{name='HiBit Uninstaller'; tgt=('HiBit Uninstaller\'+$hibit.Name)},
        @{name='Wise Care 365';    tgt='WiseCare\Wise Care 365.exe'},
        @{name='Clash Verge';      tgt='Clash Verge\Clash Verge\clash-verge.exe'},
        @{name='Everything';       tgt='Everything\Everything.exe'},
        @{name='WizTree';          tgt='WizTree\WizTree64.exe'},
        @{name='WinRAR';           tgt='WinRAR\WinRAR.exe'}
    )
    foreach($l in $links){
        $tgtPath=Join-Path $PF $l.tgt
        foreach($dir in @($smDir,$dtDir)){
            $lnk=Join-Path $dir ($l.name+'.lnk')
            $sc=$ws.CreateShortcut($lnk)
            $sc.TargetPath=$tgtPath
            $sc.WorkingDirectory=Split-Path $tgtPath
            $sc.Save()
            Log "Shortcut: $lnk"
        }
    }

    # 7) Commit
    Log 'Committing wim...'
    Run-Dism @('/English','/Unmount-Image','/MountDir:'+"$mount",'/Commit')

    # 8) Export to ESD (Recovery / max compression)
    Log 'Exporting to install.esd (Recovery compression)...'
    Run-Dism @('/English','/Export-Image','/SourceImageFile:'+"$work\install.wim",'/SourceIndex:1','/DestinationImageFile:'+"$root\sources\install.esd",'/Compress:Recovery','/CheckIntegrity')
    Remove-Item "$work\install.wim" -Force
    Log 'ESD export done'

    # 9) Build bootable ISO (BIOS+UEFI)
    $out='D:\iso_build\Win11_custom.iso'
    if(Test-Path $out){ Remove-Item $out -Force }
    Log 'Building ISO with mkisofs...'
    $mkres = & $mk -iso-level 3 -udf -volid "CCCOMA_X64FRE" -J -joliet-long `
        -boot-load-seg 0x07C0 -boot-load-size 8 `
        -eltorito-boot boot/etfsboot.com -no-emul-boot `
        -eltorito-alt-boot -e efi/microsoft/boot/efisys.bin -no-emul-boot `
        -allow-limited-size -o $out $root 2>&1
    $mkres | Out-File -Append -FilePath $log
    if($LASTEXITCODE -ne 0){ throw "mkisofs FAILED (exit $LASTEXITCODE)" }

    $sz=(Get-Item $out).Length
    Log ("FINAL ISO: {0:N2} GB  ({1} bytes)" -f ($sz/1GB), $sz)
    if($sz -le 5GB){ Log 'SUCCESS: within 5GB budget' } else { Log 'WARNING: exceeds 5GB budget' }
    Log '=== BUILD COMPLETE ==='
} catch {
    Log ("ERROR: "+$_.Exception.Message)
    Log ($_.ScriptStackTrace)
    throw
}
