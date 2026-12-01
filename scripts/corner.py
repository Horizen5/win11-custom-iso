import sys, time, zlib, struct, os
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc, save_png

v = Vnc(int(sys.argv[1]))
print("screen %dx%d" % (v.w, v.h))
v.refresh(1)

# crop bottom-right corner: last 400x70 px
cw, ch = 400, 70
x0, y0 = v.w - cw, v.h - ch
stride = v.w * 4
out = bytearray(cw * ch * 3)
for yy in range(ch):
    for xx in range(cw):
        i = ((y0 + yy) * v.w + (x0 + xx)) * 4
        px = v.fb[i:i+4]
        val = int.from_bytes(px, "big" if v.be else "little")
        out[(yy*cw+xx)*3] = (val >> v.rsh) & 0xff
        out[(yy*cw+xx)*3+1] = (val >> v.gsh) & 0xff
        out[(yy*cw+xx)*3+2] = (val >> v.bsh) & 0xff
# upscale 3x for readability
scale = 3
uw, uh = cw*scale, ch*scale
big = bytearray()
for yy in range(uh):
    big.append(0)
    row = yy // scale
    for xx in range(uw):
        col = xx // scale
        o = (row*cw+col)*3
        big.extend(out[o:o+3])
p = os.path.join(r"D:\iso_build\shots\vnc2", "corner.png")
save_png(p, uw, uh, bytes(big))
print("saved", p, uw, uh, "crop origin", x0, y0)
