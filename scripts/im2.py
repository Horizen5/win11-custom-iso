import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

v = Vnc(int(sys.argv[1]))
print("screen %dx%d" % (v.w, v.h))
v.refresh(1)

# clear
v.tap(0xFF1B); time.sleep(0.2)

# try Ctrl+Space (switch IME on/off)
v.combo(0xFFE3, 0x0020)
time.sleep(0.8)

# then type test
for ch in "abc123":
    v.tap(ord(ch)); time.sleep(0.12)
time.sleep(0.5)
v.refresh(1.5)
v.save("ctrltest.png", r"D:\iso_build\shots\vnc2")
v.tap(0xFF1B)
print("done ctrl+space test")
