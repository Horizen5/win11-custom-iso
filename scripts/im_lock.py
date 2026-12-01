import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc
v = Vnc(int(sys.argv[1]))
v.refresh(1)
v.click(600, 250); time.sleep(0.4)
v.tap(0xFF1B); time.sleep(0.3)   # clear line
# keep IME in English: single Shift (idempotent-ish; if already EN, stays EN in most cases)
print("screen %dx%d" % (v.w, v.h))
