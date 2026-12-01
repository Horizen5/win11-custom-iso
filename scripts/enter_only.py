import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc
v = Vnc(int(sys.argv[1]))
v.refresh(0.5)
time.sleep(0.5)
v.key(0xFF0D, True); time.sleep(0.2); v.key(0xFF0D, False)
print("enter sent")
time.sleep(5)
v.refresh(3)
v.save(sys.argv[2] if len(sys.argv)>2 else "ent.png", r"D:\iso_build\shots\vnc2")
