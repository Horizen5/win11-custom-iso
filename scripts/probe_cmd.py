# -*- coding: utf-8 -*-
"""probe guest for a set of paths/commands and screenshot."""
import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
TAG = sys.argv[3]
CMDS = sys.argv[4:]

v = Vnc(PORT)
KEY_F13 = 0xFFCA

def ka():
    v.key(KEY_F13, True); time.sleep(0.02); v.key(KEY_F13, False)

i = 0
for c in CMDS:
    i += 1
    v.type_ascii(c); time.sleep(0.4); ka()
    v.tap(0xFF0D)
    for _ in range(5):
        ka(); time.sleep(0.4)
    time.sleep(1.0)

v.refresh(1.0)
v.save("%02d_%s.png" % (i, TAG), OUT)
print("done")
