import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

v = Vnc(int(sys.argv[1]))
print("screen %dx%d" % (v.w, v.h))
v.refresh(1)

# 1. click the PowerShell window's title bar area first (activate window)
tx, ty = 600, 170
v.click(tx, ty)
time.sleep(0.8)
# 2. click inside the console text area
cx, cy = 600, 250
v.click(cx, cy)
time.sleep(0.8)
v.refresh(1)
v.save("step_click.png", r"D:\iso_build\shots\vnc2")

# 3. now type a single 'x' and screenshot immediately
v.tap(ord('x'))
time.sleep(0.5)
v.refresh(1)
v.save("step_x.png", r"D:\iso_build\shots\vnc2")

# cleanup
v.tap(0xFF1B)
print("done: click titlebar=%d,%d  console=%d,%d" % (tx,ty,cx,cy))
