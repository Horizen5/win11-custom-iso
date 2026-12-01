import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc
v = Vnc(int(sys.argv[1]))
cmd = sys.argv[2]
v.refresh(1)
v.move(600, 250); time.sleep(0.3)
v.click(600, 250); time.sleep(0.6)
v.tap(0xFF1B); time.sleep(0.4)
for ch in cmd:
    ks = ord(ch) if 0x20 <= ord(ch) <= 0x7e else None
    if ks is None: continue
    shift = ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' or ch in '!@#$%^&*()_+{}|:"<>?~'
    if shift:
        v.key(0xFFE1, True); time.sleep(0.05); v.key(ks, True); time.sleep(0.06); v.key(ks, False); v.key(0xFFE1, False)
    else:
        v.key(ks, True); time.sleep(0.05); v.key(ks, False)
    time.sleep(0.06)
time.sleep(0.4)
v.key(0xFF0D, True); time.sleep(0.12); v.key(0xFF0D, False)
print("sent:", cmd)
time.sleep(float(sys.argv[3]) if len(sys.argv) > 3 else 6)
v.refresh(2.5)
v.save("short_result.png", r"D:\iso_build\shots\vnc2")
