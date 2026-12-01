# -*- coding: utf-8 -*-
"""
guest_audit5.py - final in-guest audit.

Reliability fixes:
  * refresh() before every save() so frames are real
  * keepalive uses F13 (0xFFCA) keypresses - NOT Shift (Shift x5 triggers
    Sticky Keys) and NOT bare mouse moves (don't wake the display)
  * the audit is launched from the Run box with a single encoded PowerShell
    command, so there is no interactive cmd session to lose

Usage: python guest_audit5.py <port> <outdir> <tag>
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
KEY_RETURN = 0xFF0D
KEY_F13 = 0xFFCA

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
foreach ($n in @('WinDefend','wuauserv','SysMain','DiagTrack','WdNisSvc','Sense','BITS','Spooler','Themes','EventLog','DPS','WSearch','WerSvc','MapsBroker','XblAuthManager','XboxGipSvc')) {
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
  'C:\Windows\System32\drivers\hidbth.sys',
  'C:\Windows\System32\curl.exe',
  'C:\Windows\System32\OneDriveSetup.exe',
  'C:\Windows\System32\MicrosoftEdgeCP.exe'
)) { A ('EXISTS {0} = {1}' -f $q, (Test-Path $q)) }
$L | Set-Content -Path 'C:\audit.txt' -Encoding UTF8
"""

enc = base64.b64encode(PS.encode("utf-16-le")).decode("ascii")
cmdline = "powershell -NoProfile -EncodedCommand " + enc

v = Vnc(PORT)
print("connected %dx%d" % (v.w, v.h))

def keepalive(n=1):
    for _ in range(n):
        v.key(KEY_F13, True); time.sleep(0.03); v.key(KEY_F13, False)
        time.sleep(0.25)

def snap(name):
    v.refresh(1.0)
    v.save(name, OUT)

# wake
keepalive(2)
snap("20_awake.png")

# Win+R, paste the command, Enter
v.combo(KEY_SUPER, KEY_R); time.sleep(1.6); keepalive()
v.set_clipboard(cmdline); time.sleep(1.0)
v.combo(0xFFE3, 0x0076); time.sleep(1.0); keepalive()
snap("21_run_filled.png")
v.tap(KEY_RETURN)
for _ in range(30):
    keepalive(); time.sleep(0.4)
time.sleep(3)
keepalive()
snap("22_after_run.png")

# open the report
v.combo(KEY_SUPER, KEY_R); time.sleep(1.6); keepalive()
v.set_clipboard("notepad C:\\audit.txt"); time.sleep(1.0)
v.combo(0xFFE3, 0x0076); time.sleep(1.0); keepalive()
v.tap(KEY_RETURN)
time.sleep(4); keepalive()
v.combo(KEY_SUPER, 0xFF52); time.sleep(1.5)   # maximise
snap("23_report.png")
v.combo(0xFFE3, 0xFF50); time.sleep(1.0)       # Ctrl+Home
snap("24_report_top.png")
print("done")
