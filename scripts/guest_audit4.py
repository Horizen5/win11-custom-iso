# -*- coding: utf-8 -*-
"""
guest_audit4.py - run the audit via the already-open Run box, with periodic
mouse jiggle so the guest display never sleeps.

Usage: python guest_audit4.py <port> <outdir> <tag> [mode]
  mode = runbox   (default) : assumes Run dialog is open, types cmd /c ... 
  mode = runbox-notepad      : same but opens notepad at the end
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
  'C:\Windows\System32\OneDriveSetup.exe'
)) { A ('EXISTS {0} = {1}' -f $q, (Test-Path $q)) }
$L | Set-Content -Path 'C:\audit.txt' -Encoding UTF8
"""

enc = base64.b64encode(PS.encode("utf-16-le")).decode("ascii")
# Run box: cmd /c powershell ... (stays open long enough? No -- we then open notepad)
cmdline = "cmd /c powershell -NoProfile -EncodedCommand " + enc

v = Vnc(PORT)
print("connected %dx%d" % (v.w, v.h))

def jiggle(n=1):
    # keypresses wake a sleeping display; Shift alone has no side effect
    for i in range(n):
        v.key(0xFFE1, True); time.sleep(0.03); v.key(0xFFE1, False)
        time.sleep(0.2)

# wake the display first (a keypress does it; Shift is harmless)
jiggle(2); time.sleep(1.0)

# ensure Run dialog is open
v.tap(KEY_ESC); time.sleep(0.6)
jiggle()
v.combo(KEY_SUPER, KEY_R); time.sleep(1.5)
jiggle()

# paste the whole command into the Run box and hit Enter
v.set_clipboard(cmdline)
time.sleep(1.0)
jiggle()
v.combo(0xFFE3, 0x0076)   # Ctrl+V
time.sleep(1.0)
v.refresh(0.8); v.save("10_run_typed.png", OUT)

# press Enter, then jiggle while the command runs
v.tap(KEY_RETURN)
for i in range(40):       # ~20 s of jiggling
    jiggle(2)
    time.sleep(0.2)
v.refresh(0.8); v.save("11_after_run.png", OUT)

# snapshot: open the report with notepad via Run
v.combo(KEY_SUPER, KEY_R); time.sleep(1.5)
v.set_clipboard("notepad C:\\audit.txt")
time.sleep(0.8)
v.combo(0xFFE3, 0x0076); time.sleep(0.8)
v.tap(KEY_RETURN)
time.sleep(4)
v.combo(KEY_SUPER, 0xFF52)  # maximise
time.sleep(1.5)
v.refresh(0.8); v.save("12_report.png", OUT)

# also produce a scrolled capture
v.combo(0xFFE3, 0xFF50)  # Ctrl+Home
time.sleep(1)
v.refresh(0.8); v.save("13_report_top.png", OUT)
print("done -> %s/12_report.png" % OUT)
