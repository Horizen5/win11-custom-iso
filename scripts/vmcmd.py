# -*- coding: utf-8 -*-
"""
vmcmd.py - one-shot VNC command helper for interactive driving.

Usage:
  python vmcmd.py <port> shot  <outdir> <name>
  python vmcmd.py <port> click <x> <y> [x2 y2 ...]     (pairs)
  python vmcmd.py <port> key   <keysym> [keysym ...]
  python vmcmd.py <port> type  <ascii-string>
  python vmcmd.py <port> combo <k1> <k2> ...
"""
import sys, os, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

port = int(sys.argv[1])
cmd = sys.argv[2]
v = Vnc(port)

if cmd == "shot":
    outdir = sys.argv[3]; name = sys.argv[4]
    v.refresh(0.8)
    p = os.path.join(outdir, name + ".png")
    v.save(name + ".png", outdir)
    print("saved %s" % p)
elif cmd == "click":
    nums = [int(x) for x in sys.argv[3:]]
    for i in range(0, len(nums) - 1, 2):
        print("click %d,%d" % (nums[i], nums[i+1]))
        v.click(nums[i], nums[i+1])
        time.sleep(0.6)
elif cmd == "key":
    for a in sys.argv[3:]:
        v.tap(int(a, 0))
        time.sleep(0.3)
elif cmd == "type":
    v.type_ascii(sys.argv[3])
elif cmd == "combo":
    v.combo(*[int(a, 0) for a in sys.argv[3:]])
print("ok")
