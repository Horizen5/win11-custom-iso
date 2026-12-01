$ErrorActionPreference='Stop'
$log='D:\iso_build\stage1.log'
function Log($m){ $t=Get-Date -Format 'HH:mm:ss'; "$t $m" | Out-File -Append -FilePath $log; Write-Host $m }
$root='D:\iso_build\iso_root'; $work='D:\iso_build\work'

# Resolve base ISO dir. Build path from codepoint literals to avoid source-file encoding corruption of Chinese chars.
$pan=[char]0x76D8; $U='U'; $sys=[char]0x7CFB; $tong=[char]0x7EDF; $zhong=[char]0x91CD; $zhuang=[char]0x88C5
$isoDir="D:\FTP\$U$pan\$U$pan\$sys$tong$zhong$zhuang\ISO"
$baseItem=Get-ChildItem $isoDir -ErrorAction SilentlyContinue | Where-Object{$_.Name -like '*Windows11*25H2*.iso'} | Select-Object -First 1
if(-not $baseItem){ throw 'Base ISO not found under ISO dir' }
$base=$baseItem.FullName
Log "Base ISO: $base  ($([math]::Round($baseItem.Length/1GB,2)) GB)"

# Clean previous iso_root (it still holds the too-big 26H2 content)
if(Test-Path $root){ Log 'Removing old iso_root...'; Remove-Item $root -Recurse -Force }
New-Item -ItemType Directory -Force -Path $root | Out-Null

# Mount base ISO
Log 'Mounting base ISO...'
$dimg=Mount-DiskImage -ImagePath $base -PassThru
$drive=($dimg | Get-Volume).DriveLetter
if(-not $drive){ throw 'Mount produced no drive letter' }
$src=$drive+':\'
Start-Sleep -Seconds 2
Log "Mounted at $src"

# Capture volume label for stage4
$label=(Get-Volume -DriveLetter $drive).FileSystemLabel
Log "Volume label: $label"
$label | Out-File -FilePath 'D:\iso_build\volid.txt' -Encoding ascii

# Copy everything except the image file
Log 'Robocopy base contents (excluding install.esd)...'
robocopy "$src" "$root" /E /XF install.wim install.esd /R:2 /W:2 /NFL /NDL /NJH
if($LASTEXITCODE -gt 7){ throw "robocopy failed with exit $LASTEXITCODE" }
Log "robocopy done (exit $LASTEXITCODE)"

# Determine target index via ASCII-safe checks.
# NOTE: dism's Chinese output is captured in the console codepage (GBK), so Chinese
# name strings are not reliably byte-comparable. Use ASCII markers instead:
# plain Pro = first index whose display name lacks 'Admin' and 'mac' markers.
$srcImg=Join-Path $src 'sources\install.esd'
$info=dism /English /Get-WimInfo /WimFile:"$srcImg" 2>&1
$info | Out-File -Append -FilePath $log
$targetIndex=$null; $curIdx=$null; $targetName=''
foreach($line in ($info | Out-String -Stream)){
  if($line -match 'Index : (\d+)'){ $curIdx=[int]$Matches[1] }
  if($line -match 'Name : (.+)'){
    $nm=$Matches[1].Trim()
    if($nm -notlike '*Admin*' -and $nm -notlike '*mac*'){ $targetIndex=$curIdx; $targetName=$nm; break }
  }
}
if(-not $targetIndex){ throw 'Could not locate Windows 11 Pro index' }
Log "Selected SourceIndex: $targetIndex (name: $targetName)"

# Export chosen index to a working WIM (Fast compression)
if(-not (Test-Path $work)){ New-Item -ItemType Directory -Force -Path $work | Out-Null }
$dest="$work\install.wim"
if(Test-Path $dest){ Remove-Item $dest -Force }
Log "Exporting index $targetIndex -> $dest (Fast)..."
$r=dism /English /Export-Image /SourceImageFile:"$srcImg" /SourceIndex:$targetIndex /DestinationImageFile:"$dest" /Compress:Fast 2>&1
$r | Out-File -Append -FilePath $log
if($LASTEXITCODE -ne 0){ throw "Export failed: $(($r|Out-String).Trim())" }
Log "Export OK. WIM size: $([math]::Round((Get-Item $dest).Length/1GB,2)) GB"

# Unmount base ISO
Dismount-DiskImage -ImagePath $base | Out-Null
Log 'STAGE1 DONE'
