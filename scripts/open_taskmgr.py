# -*- coding: utf-8 -*-
"""open the guest Task Manager and screenshot its Performance/Memory view."""
import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
v = Vnc(PORT)

KEY_SUPER = 0xFFEB
KEY_R = 0x0072
KEY_F13 = 0xFFCA

def ka():
    v.key(KEY_F13, True); time.sleep(0.02); v.key(KEY_F13, False)

# close current windows
v.tap(0xFF1B); time.sleep(0.5)
ka()
# open run box -> taskmgr
v.combo(KEY_SUPER, KEY_R); time.sleep(1.6); ka()
v.type_ascii("taskmgr"); time.sleep(0.4)
v.tap(0xFF0D)
time.sleep(7); ka()
v.refresh(1.0); v.save("30_taskmgr.png", OUT)

# maximise
v.combo(KEY_SUPER, 0xFF52); time.sleep(1.5); ka()
v.refresh(1.0); v.save("31_taskmgr_max.png", OUT)
print("done")
