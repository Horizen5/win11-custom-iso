$ErrorActionPreference='Stop'
$log='D:\iso_build\stage4.log'
function Log($m){ $t=Get-Date -Format 'HH:mm:ss'; "$t $m" | Out-File -Append -FilePath $log; Write-Host $m }
$root='D:\iso_build\iso_root'
$out='D:\iso_build\Win11_custom.iso'
$mk='C:\Program Files\VMware\VMware Workstation\mkisofs.exe'
if(-not (Test-Path $mk)){ throw "mkisofs not found: $mk" }
# Use the canonical Microsoft volume label (ASCII-safe). The captured 不忘初心 label is
# Chinese and gets corrupted through ASCII encoding, and setup does not require a specific label.
$volid='CCCOMA_X64FRE'
Log "Volume label: $volid"
if(Test-Path $out){ Log 'Removing previous iso...'; Remove-Item $out -Force }
Log 'Building dual-boot ISO (BIOS + UEFI)...'
$bootImg="$root\boot\etfsboot.com"
$efiImg="$root\efi\microsoft\boot\efisys.bin"
if(-not (Test-Path $bootImg)){ throw "BIOS boot image missing: $bootImg" }
if(-not (Test-Path $efiImg)){ throw "UEFI boot image missing: $efiImg" }
& $mk -iso-level 3 -udf -volid $volid -J -joliet-long `
  -boot-load-seg 0x07C0 -boot-load-size 8 `
  -eltorito-boot "$bootImg" -no-emul-boot `
  -eltorito-alt-boot -b "$efiImg" -no-emul-boot `
  -o $out $root
if($LASTEXITCODE -ne 0){ throw "mkisofs failed exit $LASTEXITCODE" }
$sizeGB=[math]::Round((Get-Item $out).Length/1GB,2)
Log "ISO size: $sizeGB GB"
if((Get-Item $out).Length -gt 5GB){ Log "WARNING: ISO exceeds 5GB budget ($sizeGB GB)" } else { Log 'ISO within 5GB budget' }
Log 'STAGE4 DONE'
