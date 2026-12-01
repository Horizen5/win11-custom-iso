import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

v = Vnc(int(sys.argv[1]))
n = int(sys.argv[2]) if len(sys.argv) > 2 else 3
v.refresh(0.5)
for i in range(n):
    # long-press Enter, twice keysyms
    v.key(0xFF0D, True); time.sleep(0.15); v.key(0xFF0D, False)
    time.sleep(0.3)
    v.key(0xFF8D, True); time.sleep(0.15); v.key(0xFF8D, False)
    time.sleep(0.5)
print("sent enter x%d" % n)
time.sleep(6)
v.refresh(3)
v.save("after_enter2.png", r"D:\iso_build\shots\vnc2")
