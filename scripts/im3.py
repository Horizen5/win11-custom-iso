import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

v = Vnc(int(sys.argv[1]))
print("screen %dx%d" % (v.w, v.h))
v.refresh(1)

# make sure PowerShell focused
v.click(600, 250); time.sleep(0.6)

# close candidate popup
v.tap(0xFF1B); time.sleep(0.4)

# switch input method: Ctrl+Shift
v.combo(0xFFE3, 0xFFE1); time.sleep(0.8)

# test typing
for ch in "abc":
    v.tap(ord(ch)); time.sleep(0.15)
time.sleep(0.6)
v.refresh(1.2)
v.save("test_ctrlshift.png", r"D:\iso_build\shots\vnc2")
v.tap(0xFF1B)
print("done")
