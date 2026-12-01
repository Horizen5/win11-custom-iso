import sys, time, os
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5901
OUT = r"D:\iso_build\shots\vnc2"

v = Vnc(PORT)
print("screen %dx%d bpp=%d" % (v.w, v.h, v.bpp))
v.refresh(2)

def shot(name):
    v.save(name, OUT)

mode = sys.argv[2] if len(sys.argv) > 2 else 'shot'

if mode == 'shot':
    shot("now.png")

elif mode == 'openps':
    # Win+R
    v.combo(0xFFEB, 0x0072)   # Super + r
    time.sleep(1.2); v.refresh(1)
    shot("s1_run.png")
    # type "powershell"
    v.type_ascii("powershell")
    time.sleep(0.8); v.refresh(1)
    shot("s2_typed.png")
    # Ctrl+Shift+Enter -> run as admin
    v.combo(0xFFE3, 0xFFE1, 0xFF0D)
    time.sleep(2.0); v.refresh(2)
    shot("s3_uac.png")

elif mode == 'cmd':
    # after a shell is open: type command from file arg3
    f = sys.argv[3]
    txt = open(f, encoding='utf-8').read().strip('\n').rstrip('\r')
    v.type_ascii(txt)
    time.sleep(0.4)
    v.tap(0xFF0D)
    time.sleep(3)
    v.refresh(3)
    shot("cmd_out.png")

print("done mode=%s" % mode)
