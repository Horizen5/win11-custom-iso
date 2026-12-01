$ProgressPreference='SilentlyContinue'
$dir='D:\iso_build'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$env:TMP="$dir\tmp"; $env:TEMP="$dir\tmp"
New-Item -ItemType Directory -Force -Path "$dir\tmp" | Out-Null
$mct="$dir\MediaCreationTool.exe"
Write-Output ("[{0}] 开始下载 Media Creation Tool" -f (Get-Date))
try {
  Invoke-WebRequest -Uri 'https://go.microsoft.com/fwlink/?linkid=2156295' -OutFile $mct -UseBasicParsing -TimeoutSec 600
  Write-Output ("MCT 下载完成: {0} bytes" -f (Get-Item $mct).Length)
} catch {
  Write-Output ("MCT 下载失败: {0}" -f $_.Exception.Message); exit 1
}
Write-Output ("[{0}] 启动 MCT 生成 ISO（约需下载5GB）" -f (Get-Date))
& $mct /Eula Accept /Retail /Media ISO /ISOFile "$dir\Win11_base.iso" *>&1 | Tee-Object "$dir\mct.log"
Write-Output ("MCT 退出码: $LASTEXITCODE")
if (Test-Path "$dir\Win11_base.iso") {
  Write-Output ("ISO 生成完成: {0} bytes ({1:0.2f} GB)" -f (Get-Item "$dir\Win11_base.iso").Length, ((Get-Item "$dir\Win11_base.iso").Length/1GB))
} else {
  Write-Output "ISO 未生成。mct.log 末尾:"
  Get-Content "$dir\mct.log" -Tail 25 -ErrorAction SilentlyContinue
}
