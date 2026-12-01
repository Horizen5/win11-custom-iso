import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

v = Vnc(int(sys.argv[1]))
print("screen %dx%d" % (v.w, v.h))
v.refresh(1)

# clear line first
v.tap(0xFF1B); time.sleep(0.3)

# switch input method: Win+Space
v.combo(0xFFEB, 0x0020)
time.sleep(1.0)
v.refresh(1.2)
v.save("im_switch.png", r"D:\iso_build\shots\vnc2")
print("sent Win+Space")
