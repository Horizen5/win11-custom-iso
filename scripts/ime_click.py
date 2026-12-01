import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

v = Vnc(int(sys.argv[1]))
print("screen %dx%d" % (v.w, v.h))
v.refresh(1)

# click the IME indicator at bottom-right of taskbar
# taskbar is ~48px tall at bottom; IME icon is left of clock
x = v.w - 200
y = v.h - 22
v.click(x, y)
time.sleep(1.0)
v.refresh(1.5)
v.save("ime_menu.png", r"D:\iso_build\shots\vnc2")
print("clicked IME area at", x, y)
