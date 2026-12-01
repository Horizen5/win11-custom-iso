$ErrorActionPreference='Stop'
$log='D:\iso_build\stage2.log'
function Log($m){ $t=Get-Date -Format 'HH:mm:ss'; "$t $m" | Out-File -Append -FilePath $log; Write-Host $m }
$mount='D:\iso_build\mount'; $work='D:\iso_build\work'; $tools='D:\iso_build\tools'
dism /English /Cleanup-Mountpoints 2>&1 | Out-File -Append -FilePath $log
if(-not (Test-Path "$mount\Windows")){
  if(Test-Path $mount){ Remove-Item $mount -Recurse -Force }
  New-Item -ItemType Directory -Force -Path $mount | Out-Null
  Log 'Mounting working wim...'
  $r=dism /English /Mount-Image /ImageFile:"$work\install.wim" /Index:1 /MountDir:"$mount" 2>&1
  $r | Out-File -Append -FilePath $log
  if($LASTEXITCODE -ne 0){ throw "Mount failed: $(($r|Out-String).Trim())" }
} else { Log 'Already mounted; reusing' }
if(-not (Test-Path (Join-Path $mount 'Windows'))){ throw 'Mount did not produce Windows dir' }
Log 'Mount OK, injecting tools...'
$PF=Join-Path $mount 'Program Files'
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
# Create shortcuts pointing to the eventual deployed path (C:\Program Files\...), not the offline mount path
$ws=New-Object -ComObject WScript.Shell
$smDir=Join-Path $mount 'Users\Default\AppData\Roaming\Microsoft\Windows\Start Menu\Programs'
$dtDir=Join-Path $mount 'Users\Public\Desktop'
New-Item -ItemType Directory -Force -Path $smDir | Out-Null
New-Item -ItemType Directory -Force -Path $dtDir | Out-Null
$links=@(
  @{name='HiBit Uninstaller'; tgt=('HiBit Uninstaller\'+$hibit.Name)},
  @{name='Wise Care 365';    tgt='WiseCare\Wise Care 365.exe'},
  @{name='Clash Verge';      tgt='Clash Verge\Clash Verge\clash-verge.exe'},
  @{name='Everything';       tgt='Everything\Everything.exe'},
  @{name='WizTree';          tgt='WizTree\WizTree64.exe'},
  @{name='WinRAR';           tgt='WinRAR\WinRAR.exe'}
)
foreach($l in $links){
  $tgtPath='C:\Program Files\'+$l.tgt
  foreach($dir in @($smDir,$dtDir)){
    $lnk=Join-Path $dir ($l.name+'.lnk')
    $sc=$ws.CreateShortcut($lnk); $sc.TargetPath=$tgtPath; $sc.WorkingDirectory=Split-Path $tgtPath; $sc.Save()
    Log "Shortcut: $lnk -> $tgtPath"
  }
}
Log 'Committing wim...'
$r=dism /English /Unmount-Image /MountDir:"$mount" /Commit 2>&1
$r | Out-File -Append -FilePath $log
if($LASTEXITCODE -ne 0){ throw "Commit failed: $(($r|Out-String).Trim())" }
Log 'STAGE2 DONE (tools injected + committed)'
