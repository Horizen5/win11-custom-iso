# -*- coding: utf-8 -*-
"""
guest_cmd.py - type a list of short commands into an already-open cmd window
and screenshot after each.

Usage: python guest_cmd.py <port> <outdir> <tag> "cmd1" "cmd2" ...
"""
import sys, os, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
TAG = sys.argv[3]
CMDS = sys.argv[4:]
os.makedirs(OUT, exist_ok=True)

KEY_F13 = 0xFFCA
v = Vnc(PORT)
print("connected %dx%d" % (v.w, v.h))

def ka():
    v.key(KEY_F13, True); time.sleep(0.02); v.key(KEY_F13, False)

def snap(name):
    v.refresh(1.0); v.save(name, OUT)

i = 0
for c in CMDS:
    i += 1
    v.type_ascii(c)
    time.sleep(0.4)
    ka()
    v.tap(0xFF0D)          # Enter
    # keepalive while command runs
    for _ in range(6):
        ka(); time.sleep(0.4)
    time.sleep(1.5)
    v.refresh(0.8)
    snap("%02d_%s.png" % (i, TAG))
print("done")
