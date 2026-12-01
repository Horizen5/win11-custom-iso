# -*- coding: utf-8 -*-
"""
guest_ps.py - open PowerShell in the guest and run a list of PS commands read
from a file, one per line, screenshotting after each.

Usage: python guest_ps.py <port> <outdir> <tag> <cmdlist.txt>
"""
import sys, os, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
TAG = sys.argv[3]
LISTFILE = sys.argv[4]
os.makedirs(OUT, exist_ok=True)

lines = [l.rstrip("\n") for l in open(LISTFILE, encoding="utf-8") if l.strip()]

KEY_SUPER = 0xFFEB
KEY_R = 0x0072
KEY_F13 = 0xFFCA

v = Vnc(PORT)
print("connected %dx%d" % (v.w, v.h))

def ka():
    v.key(KEY_F13, True); time.sleep(0.02); v.key(KEY_F13, False)

def snap(name):
    v.refresh(1.0); v.save(name, OUT)

# wake + ensure English IME
ka(); time.sleep(0.5)
v.tap(0xFFE1); time.sleep(0.5)          # Shift -> toggle to EN in Chinese IME

# open a run box and launch powershell (bypassing cmd quoting entirely)
v.combo(KEY_SUPER, KEY_R); time.sleep(1.6); ka()
v.type_ascii("powershell"); time.sleep(0.4)
snap("00_ps_run.png")
v.tap(0xFF0D)
time.sleep(4); ka()
snap("01_ps_open.png")

for i, c in enumerate(lines, 1):
    v.type_ascii(c); time.sleep(0.4); ka()
    v.tap(0xFF0D)
    for _ in range(4):
        ka(); time.sleep(0.4)
    time.sleep(0.8)
    snap("%02d_%s.png" % (i, TAG))

print("done")
