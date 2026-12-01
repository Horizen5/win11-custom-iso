# -*- coding: utf-8 -*-
"""probe_cmd2.py - type lines from a file into the guest cmd and screenshot."""
import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
TAG = sys.argv[3]
LISTFILE = sys.argv[4]

lines = [l.rstrip("\n") for l in open(LISTFILE, encoding="utf-8") if l.strip()]

v = Vnc(PORT)
KEY_F13 = 0xFFCA

def ka():
    v.key(KEY_F13, True); time.sleep(0.02); v.key(KEY_F13, False)

# make sure the IME is in English mode (Shift toggles 中/英 in the CN IME)
v.tap(0xFFE1); time.sleep(0.8)
v.tap(0xFFE1); time.sleep(0.8)

for i, c in enumerate(lines, 1):
    v.type_ascii(c); time.sleep(0.4); ka()
    v.tap(0xFF0D)
    for _ in range(5):
        ka(); time.sleep(0.4)
    time.sleep(1.0)

v.refresh(1.0)
v.save("99_%s.png" % TAG, OUT)
print("done")
