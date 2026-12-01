# -*- coding: utf-8 -*-
"""
guest_audit2.py - reliable in-guest audit.

Method:
  1. Win+R -> cmd
  2. run a single cmd line that invokes powershell to write a report file
     to C:\\audit.txt  (we avoid nested quotes by using a here-string written
     via multiple simple `echo >>` lines)
  3. type C:\\audit.txt  (opens it in Notepad)
  4. screenshot Notepad

Usage: python guest_audit2.py <port> <outdir> <tag>
"""
import sys, os, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
TAG = sys.argv[3]
os.makedirs(OUT, exist_ok=True)

KEY_SUPER = 0xFFEB
KEY_R = 0x0072

v = Vnc(PORT)
print("connected %dx%d" % (v.w, v.h))

v.combo(KEY_SUPER, KEY_R)
time.sleep(1.5)
v.paste_enter("cmd", settle=1.8)
time.sleep(2.5)
v.save("02_cmd.png", OUT)

# build the report with plain cmd commands (no nested quotes)
cmds = [
    'clr',
    'echo ===== MEMORY ===== > C:\\audit.txt',
    'wmic OS get TotalVisibleMemorySize,FreePhysicalMemory /value >> C:\\audit.txt',
    'echo ===== COMPUTER ===== >> C:\\audit.txt',
    'wmic ComputerSystem get TotalPhysicalMemory /value >> C:\\audit.txt',
    'echo ===== PROCESSES ===== >> C:\\audit.txt',
    'tasklist >> C:\\audit.txt',
    'echo ===== SERVICES RUNNING ===== >> C:\\audit.txt',
    'sc query type= service state= all | find /C "SERVICE_NAME" >> C:\\audit.txt',
    'echo ===== DISK ===== >> C:\\audit.txt',
    'wmic LogicalDisk where "DeviceID=\'C:\'" get Size,FreeSpace /value >> C:\\audit.txt',
    'echo ===== DEFENDER ===== >> C:\\audit.txt',
    'sc query WinDefend | findstr STATE >> C:\\audit.txt',
    'sc query wuauserv | findstr STATE >> C:\\audit.txt',
    'sc query SysMain | findstr STATE >> C:\\audit.txt',
    'echo ===== DONE ===== >> C:\\audit.txt',
    'notepad C:\\audit.txt',
]
for c in cmds:
    v.paste_enter(c, settle=0.6)
    time.sleep(1.8)

time.sleep(3)
v.save("03_notepad.png", OUT)

# maximise notepad with Win+Up
v.combo(0xFFEB, 0xFF52)
time.sleep(1.5)
v.save("04_notepad_max.png", OUT)
print("done -> %s/04_notepad_max.png" % OUT)
