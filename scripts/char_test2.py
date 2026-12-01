import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

v = Vnc(int(sys.argv[1]))
print("screen %dx%d" % (v.w, v.h))
v.refresh(1)

# click into the PowerShell window (center-ish, adjusted for new res)
cx, cy = int(v.w * 0.38), int(v.h * 0.42)
v.click(cx, cy)
time.sleep(0.6)

# clear line
v.tap(0xFF1B); time.sleep(0.3)

# test typing letters now that IME is English
for ch in "abc123":
    v.tap(ord(ch)); time.sleep(0.12)
time.sleep(0.5)
v.refresh(1.5)
v.save("char_test2.png", r"D:\iso_build\shots\vnc2")
v.tap(0xFF1B)
print("clicked + typed abc123")
