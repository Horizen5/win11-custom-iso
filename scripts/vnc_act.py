import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5901
OUT = r"D:\iso_build\shots\vnc2"

v = Vnc(PORT)
print("screen %dx%d" % (v.w, v.h))
act = sys.argv[2]
if act == 'enter':
    v.tap(0xFF0D); time.sleep(3); v.refresh(3); v.save("after_enter.png", OUT)
elif act == 'esc':
    v.tap(0xFF1B); time.sleep(1); v.refresh(1); v.save("after_esc.png", OUT)
elif act == 'shot':
    v.refresh(1); v.save("shot.png", OUT)
print("ok")
