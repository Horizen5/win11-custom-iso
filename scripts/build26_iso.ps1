$ErrorActionPreference = 'Stop'
$log = 'D:\iso_build\build26_iso.log'
function Log($m) {
    $t = Get-Date -Format 'HH:mm:ss'
    "$t $m" | Out-File -Append -FilePath $log -Encoding utf8
    Write-Output "$t $m"
}

$root = 'D:\iso_build\iso_root26'
$out  = 'D:\iso_build\Win11_26H2_Pro_Custom.iso'
$mk   = 'C:\Program Files\VMware\VMware Workstation\mkisofs.exe'

if (-not (Test-Path $mk)) { throw "mkisofs not found: $mk" }
if (-not (Test-Path "$root\sources\install.esd")) { throw "install.esd missing" }
if (-not (Test-Path "$root\autounattend.xml")) { throw "autounattend.xml missing at ISO root" }
if (-not (Test-Path "$root\boot\etfsboot.com")) { throw "BIOS boot image missing" }

# install.esd is bigger than the 4GB ISO9660 single-file cap, so the ISO is
# written as a UDF bridge (same trick Microsoft uses for its own large ISOs).
$esd = Get-Item "$root\sources\install.esd"
$esdGB = [math]::Round($esd.Length / 1GB, 2)
Log "install.esd = $esdGB GB (UDF bridge will be used, 4GB cap does not apply)"

# bootfix.bin is what produces the "Press any key to boot from CD or DVD" prompt.
# It has been renamed; make sure it is really gone.
if (Test-Path "$root\boot\bootfix.bin") {
    Log 'Removing boot/bootfix.bin (kills the "press any key" prompt)'
    Remove-Item "$root\boot\bootfix.bin" -Force
}

if (Test-Path $out) { Log 'Removing previous ISO...'; Remove-Item $out -Force }

# BIOS-only El Torito boot. mkisofs cannot emit a correct UEFI El Torito entry
# (-eltorito-platform efi unsupported), so UEFI boot is deliberately not advertised.
$volid = 'CCCOMA_X64FRE_ZH-CN_DV9'
Log "Volume label: $volid"
Log 'Building BIOS-boot ISO with mkisofs...'

& $mk -iso-level 3 -udf -volid $volid -J -joliet-long `
    -boot-load-seg 0x07C0 -boot-load-size 8 `
    -eltorito-boot boot/etfsboot.com -no-emul-boot `
    -o $out $root

if ($LASTEXITCODE -ne 0) { throw "mkisofs FAILED (exit $LASTEXITCODE)" }

$iso = Get-Item $out
$sizeGB = [math]::Round($iso.Length / 1GB, 2)
Log "ISO OK: $out"
Log ("Size: {0} bytes = {1} GB" -f $iso.Length, $sizeGB)
if ($sizeGB -gt 4) { Log "WARNING: ISO exceeds the 4GB target ($sizeGB GB)" } else { Log 'ISO is within the 4GB target' }
Log 'BUILD DONE'
