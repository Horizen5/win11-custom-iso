import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

v = Vnc(int(sys.argv[1]))
print("screen %dx%d" % (v.w, v.h))
v.refresh(1)

v.click(600, 250); time.sleep(0.6)
v.tap(0xFF1B); time.sleep(0.4)   # close popup

# single Shift press = toggle Chinese/English in Windows IME
v.key(0xFFE1, True); time.sleep(0.08); v.key(0xFFE1, False)
time.sleep(1.0)

# test
for ch in "abc":
    v.tap(ord(ch)); time.sleep(0.15)
time.sleep(0.6)
v.refresh(1.2)
v.save("test_shift.png", r"D:\iso_build\shots\vnc2")
print("done shift test")
