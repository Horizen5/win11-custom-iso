import sys, os
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc, save_png
v = Vnc(int(sys.argv[1]))
v.refresh(1)
# crop the console text area: x 165..650, y 80..380  (full-res coords)
x0,y0,x1,y1 = 165, 80, 660, 380
cw, ch = x1-x0, y1-y0
scale = 3
uw, uh = cw*scale, ch*scale
big = bytearray()
for yy in range(uh):
    big.append(0)
    row = y0 + yy//scale
    for xx in range(uw):
        col = x0 + xx//scale
        i = (row*v.w + col)*4
        val = int.from_bytes(v.fb[i:i+4], "big" if v.be else "little")
        big.append((val>>v.rsh)&0xff); big.append((val>>v.gsh)&0xff); big.append((val>>v.bsh)&0xff)
p = r"D:\iso_build\shots\vnc2\zoom.png"
save_png(p, uw, uh, bytes(big))
print("saved", p, uw, uh)
