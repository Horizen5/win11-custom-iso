# -*- coding: utf-8 -*-
"""
guest_audit3.py - robust in-guest audit via a single PowerShell one-liner.

We build ONE ascii PowerShell script, base64-encode it as UTF-16LE and run it
in the guest with `powershell -EncodedCommand <b64>`.  This completely avoids
cmd quoting problems.

The script gathers memory / process / service / disk / OS facts and a few
"does this path exist" probes for components that 精简版 images usually strip,
writes them to C:\\audit.txt and opens it in Notepad (maximised) so we can
screenshot it.

Usage: python guest_audit3.py <port> <outdir> <tag>
"""
import sys, os, time, base64
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
TAG = sys.argv[3]
os.makedirs(OUT, exist_ok=True)

KEY_SUPER = 0xFFEB
KEY_R = 0x0072
KEY_ESC = 0xFF1B

PS = r"""
$ErrorActionPreference='SilentlyContinue'
$o = Get-CimInstance Win32_OperatingSystem
$c = Get-CimInstance Win32_ComputerSystem
$L = New-Object System.Collections.ArrayList
function A($s){ [void]$L.Add($s) }
A '===== MEMORY ====='
A ('TotalPhysical_MB = ' + [int]($c.TotalPhysicalMemory/1MB))
A ('FreePhysical_MB  = ' + [int]($o.FreePhysicalMemory/1KB))
A ('UsedPhysical_MB  = ' + [int](($o.TotalVisibleMemorySize-$o.FreePhysicalMemory)/1KB))
A ''
A '===== PROCESSES ====='
$p = Get-Process
A ('ProcCount = ' + $p.Count)
A 'TOP BY MEM (WorkingSet MB):'
$p | Sort-Object WorkingSet64 -Descending | Select-Object -First 18 | ForEach-Object { A ('{0,-30} {1,7}' -f $_.ProcessName, [int]($_.WorkingSet64/1MB)) }
A ''
A '===== SERVICES ====='
$svc = Get-Service
A ('SvcTotal   = ' + $svc.Count)
A ('SvcRunning = ' + ($svc | Where-Object {$_.Status -eq 'Running'}).Count)
A ('SvcAuto    = ' + ($svc | Where-Object {$_.StartType -eq 'Automatic'}).Count)
A ''
A 'Key services:'
foreach ($n in @('WinDefend','wuauserv','SysMain','DiagTrack','WdNisSvc','Sense','BITS','Spooler','Themes','EventLog','DPS','WSearch','WerSvc','MapsBroker','XblAuthManager','XboxGipSvc','MsMpEng')) {
  $s = Get-Service -Name $n -ErrorAction SilentlyContinue
  if ($s) { A ('{0,-20} {1,-9} {2}' -f $s.Name, $s.Status, $s.StartType) } else { A ('{0,-20} {1}' -f $n, 'NOT PRESENT') }
}
A ''
A '===== DISK C: ====='
$d = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
A ('Size_GB = ' + [math]::Round($d.Size/1GB,2))
A ('Free_GB = ' + [math]::Round($d.FreeSpace/1GB,2))
A ('Used_GB = ' + [math]::Round(($d.Size-$d.FreeSpace)/1GB,2))
A ''
A '===== OS ====='
A ('Caption = ' + $o.Caption)
A ('Version = ' + $o.Version)
A ('Build   = ' + $o.BuildNumber)
A ('Arch    = ' + $o.OSArchitecture)
A ''
A '===== PATH PROBES ====='
foreach ($q in @(
  'C:\Program Files\Windows Defender',
  'C:\Program Files (x86)\Microsoft\Edge\Application',
  'C:\Windows\System32\Recovery\winre.wim',
  'C:\Windows\System32\Sysprep',
  'C:\Windows\WinSxS',
  'C:\Windows\System32\SnippingTool.exe',
  'C:\Windows\System32\mstsc.exe',
  'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe',
  'C:\Windows\System32\Windows.Devices.Bluetooth.dll',
  'C:\Windows\System32\drivers\hidbth.sys'
)) { A ('EXISTS {0} = {1}' -f $q, (Test-Path $q)) }
$L | Set-Content -Path 'C:\audit.txt' -Encoding UTF8
"""

enc = base64.b64encode(PS.encode("utf-16-le")).decode("ascii")
full = "powershell -NoProfile -EncodedCommand " + enc

v = Vnc(PORT)
print("connected %dx%d" % (v.w, v.h))

v.tap(KEY_ESC)
time.sleep(0.8)
v.combo(KEY_SUPER, KEY_R)
time.sleep(1.6)
v.paste_enter("cmd", settle=1.8)
time.sleep(3.0)
v.save("02_cmd.png", OUT)

v.paste_enter(full, settle=1.2)
time.sleep(18)
v.save("03_cmd_done.png", OUT)

v.paste_enter("notepad C:\\audit.txt", settle=1.2)
time.sleep(4)
v.combo(KEY_SUPER, 0xFF52)
time.sleep(1.5)
v.save("04_report.png", OUT)
print("done -> %s/04_report.png" % OUT)
