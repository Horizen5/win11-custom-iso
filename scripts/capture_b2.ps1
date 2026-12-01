$vmrun = "C:\Program Files\VMware\VMware Workstation\vmrun.exe"
$vmx = "D:\Users\Administrator\Documents\Virtual Machines\Win11_26H2_B2\Win11_26H2_B2.vmx"
$out = "D:\iso_build\shots\b2run"
New-Item -ItemType Directory -Force -Path $out | Out-Null
$vmdk = "D:\Users\Administrator\Documents\Virtual Machines\Win11_26H2_B2\Win11_26H2_B2.vmdk"

$max = 22
for ($i = 1; $i -le $max; $i++) {
    $ts = Get-Date -Format "HH:mm:ss"
    $sz = [math]::Round((Get-Item $vmdk -ErrorAction SilentlyContinue).Length / 1MB, 1)
    $fn = "{0}\shot_{1:D2}.png" -f $out, $i
    $cap = & $vmrun -T ws captureScreen $vmx $fn 2>&1
    $capLine = if ($cap) { $cap -join " " } else { "ok" }
    Write-Output ("[{0}] #{1:D2} disk={2}MB capture={3}" -f $ts, $i, $sz, $capLine)
    if ($i -lt $max) { Start-Sleep -Seconds 18 }
}
Write-Output "=== 结束 ==="
