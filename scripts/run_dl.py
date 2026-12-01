import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

v = Vnc(int(sys.argv[1]))
print("screen %dx%d" % (v.w, v.h))
v.refresh(1)
v.click(600, 250); time.sleep(0.5)
v.tap(0xFF1B); time.sleep(0.3)

cmd = open(sys.argv[2], encoding='utf-8').read().strip()
print("typing:", cmd)
v.type_ascii(cmd)
time.sleep(0.5)
v.refresh(1)
v.save("typed_cmd.png", r"D:\iso_build\shots\vnc2")
v.tap(0xFF0D)
time.sleep(8)
v.refresh(3)
v.save("cmd_result.png", r"D:\iso_build\shots\vnc2")
print("done")
