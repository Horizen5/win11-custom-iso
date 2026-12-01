$ErrorActionPreference='Stop'
$log='D:\iso_build\stage3.log'
function Log($m){ $t=Get-Date -Format 'HH:mm:ss'; "$t $m" | Out-File -Append -FilePath $log; Write-Host $m }
$root='D:\iso_build\iso_root'; $work='D:\iso_build\work'
$srcWim="$work\install.wim"
$dest="$root\sources\install.esd"
if(-not (Test-Path $srcWim)){ throw "Working wim missing: $srcWim" }
if(Test-Path $dest){ Log 'Removing previous install.esd...'; Remove-Item $dest -Force }
Log "Exporting $srcWim -> $dest (Recovery)..."
$r=dism /English /Export-Image /SourceImageFile:"$srcWim" /SourceIndex:1 /DestinationImageFile:"$dest" /Compress:Recovery /CheckIntegrity 2>&1
$r | Out-File -Append -FilePath $log
if($LASTEXITCODE -ne 0){ throw "Recovery export failed: $(($r|Out-String).Trim())" }
$sizeGB=[math]::Round((Get-Item $dest).Length/1GB,2)
$sizeB=(Get-Item $dest).Length
Log "Recovery ESD size: $sizeGB GB ($sizeB bytes)"
if($sizeB -gt 4GB){ throw "ESD is >4GB ($sizeGB GB); mkisofs cannot pack a single file over 4GB. Aborting." }
Log 'Removing working wim...'
Remove-Item $srcWim -Force
Log 'STAGE3 DONE (install.esd ready)'
