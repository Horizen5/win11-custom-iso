$ProgressPreference='SilentlyContinue'
$dir='D:\iso_build'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$adk="$dir\adksetup.exe"
Write-Output ("[{0}] 下载 ADK 安装器" -f (Get-Date))
try {
  Invoke-WebRequest -Uri 'https://go.microsoft.com/fwlink/?linkid=2243395' -OutFile $adk -UseBasicParsing -TimeoutSec 300
  Write-Output ("ADK 安装器下载完成: {0} bytes" -f (Get-Item $adk).Length)
} catch {
  Write-Output ("ADK 下载失败: {0}" -f $_.Exception.Message); exit 1
}
Write-Output ("[{0}] 静默安装 Deployment Tools(含 oscdimg)..." -f (Get-Date))
& $adk /features OptionId.DeploymentTools /ceip off /quiet /norestart *>&1 | Tee-Object "$dir\adk.log"
Write-Output ("ADK 安装退出码: $LASTEXITCODE")
$oscdimg="${env:ProgramFiles(x86)}\Windows Kits\10\Assessment and Deployment Kit\Deployment Tools\amd64\Oscdimg\oscdimg.exe"
if (Test-Path $oscdimg) { Write-Output ("oscdimg 就绪: $oscdimg") } else { Write-Output "oscdimg 未找到，安装可能失败" }
