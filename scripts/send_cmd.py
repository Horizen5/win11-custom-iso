import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

v = Vnc(int(sys.argv[1]))
cmd = open(sys.argv[2], encoding='utf-8').read().strip()
print("screen %dx%d" % (v.w, v.h))
v.refresh(1)

# warm-up: harmless pointer move + click into console
v.move(600, 250); time.sleep(0.3)
v.click(600, 250); time.sleep(0.6)
v.tap(0xFF1B); time.sleep(0.4)

# type slowly
for ch in cmd:
    ks = ord(ch) if 0x20 <= ord(ch) <= 0x7e else None
    if ks is None: continue
    shift = ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' or ch in '!@#$%^&*()_+{}|:"<>?~'
    if shift:
        v.key(0xFFE1, True); time.sleep(0.05)
        v.key(ks, True); time.sleep(0.06); v.key(ks, False)
        v.key(0xFFE1, False)
    else:
        v.key(ks, True); time.sleep(0.05); v.key(ks, False)
    time.sleep(0.06)
print("typed:", cmd)
time.sleep(0.5)
v.refresh(0.8)
v.save("final_typed.png", r"D:\iso_build\shots\vnc2")

# Enter - long press, both keysyms
v.key(0xFF0D, True); time.sleep(0.12); v.key(0xFF0D, False)
time.sleep(0.5)
print("enter sent")
time.sleep(8)
v.refresh(3)
v.save("final_result.png", r"D:\iso_build\shots\vnc2")
