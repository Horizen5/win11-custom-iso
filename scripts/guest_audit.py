# -*- coding: utf-8 -*-
"""
guest_audit.py - open a console in the guest via Win+R, run a series of simple
audit commands (each on its own line), then screenshot the console.

We deliberately keep every command SIMPLE ascii with no nested quotes so that
pasting is reliable.

Usage: python guest_audit.py <port> <outdir> <tag>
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

# 1) Win+R  -> open Run box
v.combo(KEY_SUPER, KEY_R)
time.sleep(1.5)
v.save("01_run.png", OUT)

# 2) launch an interactive cmd
v.paste_enter("cmd", settle=1.6)
time.sleep(2.5)
v.save("02_cmd.png", OUT)

# 3) run audit commands, one per line
lines = [
    "clr",
    "echo ==== MEMORY ====",
    "systeminfo | findstr /C:\"Total Physical Memory\" /C:\"Available Physical Memory\"",
    "echo ==== PROCESS COUNT ====",
    "tasklist /FI \"STATUS eq RUNNING\" | find /C /V \"\"",
    "echo ==== TOP MEMORY ====",
    "tasklist /FO TABLE | sort /R /+65 | more +4 | head -15",
    "echo ==== DONE ====",
]
for ln in lines:
    v.paste_enter(ln, settle=0.7)
    time.sleep(1.6)

time.sleep(3)
v.save("03_result.png", OUT)
print("done -> %s/03_result.png" % OUT)
