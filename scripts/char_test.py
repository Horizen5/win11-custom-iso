import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

v = Vnc(int(sys.argv[1]))
print("screen %dx%d" % (v.w, v.h))
v.refresh(1)

# type a test string slowly with big gaps, then screenshot WITHOUT enter
test = "abc123-._/\\"
for ch in test:
    ks = ord(ch) if 0x20 <= ord(ch) <= 0x7e else None
    if ks:
        v.tap(ks)
        time.sleep(0.12)
time.sleep(0.5)
v.refresh(1.5)
v.save("char_test.png", r"D:\iso_build\shots\vnc2")
# now clear
v.tap(0xFF1B)
time.sleep(0.3)
print("done")
