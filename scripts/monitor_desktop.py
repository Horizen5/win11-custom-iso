# -*- coding: utf-8 -*-
"""
monitor_desktop.py - watch a VNC port until the Windows desktop appears,
then log the elapsed time since a given T0.

Usage: python monitor_desktop.py <port> <outdir> <label> "<T0 string>" [timeout_min]
The T0 string is "YYYY-MM-DD HH:MM:SS".
"""
import sys, time, os, io, datetime, hashlib
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
LABEL = sys.argv[3]
T0S = sys.argv[4]
TIMEOUT_MIN = float(sys.argv[5]) if len(sys.argv) > 5 else 90.0
T0 = datetime.datetime.strptime(T0S, "%Y-%m-%d %H:%M:%S")

os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(OUT, LABEL + "_monitor.txt")

def log(m):
    s = "[%s] %s" % (time.strftime("%H:%M:%S"), m)
    print(s, flush=True)
    with io.open(LOG, "a", encoding="utf-8") as f:
        f.write(s + "\n")


def decode_rgb(v):
    w, h, bpp, be, step = v.w, v.h, v.bpp, v.be, v.bpp // 8
    out = bytearray(w * h * 3)
    fb = v.fb
    for i in range(w * h):
        val = int.from_bytes(fb[i*step:(i+1)*step], "big" if be else "little")
        out[i*3]   = (val >> v.rsh) & 0xff
        out[i*3+1] = (val >> v.gsh) & 0xff
        out[i*3+2] = (val >> v.bsh) & 0xff
    return bytes(out)


def px(p, w, x, y):
    if x >= w: x = w-1
    if x < 0: x = 0
    hh = (len(p)//3)//w
    if y >= hh: y = hh-1
    if y < 0: y = 0
    i = (y*w+x)*3
    if i+2 >= len(p): return (0,0,0)
    return p[i], p[i+1], p[i+2]


def is_desktop(p, w, h):
    # taskbar strip at the very bottom is dark, wide, and continuous
    dk = 0; m = 0
    for x in range(0, w, 4):
        c = px(p, w, x, h-6)
        m += 1
        if c[0] < 80 and c[1] < 80 and c[2] < 80:
            dk += 1
    bot = dk/float(m) if m else 0
    # wallpaper: a good fraction of the upper area is a solid blue-ish colour
    blue = 0; k = 0
    for y in range(30, int(h*0.6), 18):
        for x in range(0, w, 18):
            c = px(p, w, x, y)
            k += 1
            if c[2] > 90 and c[2] > c[0] and (c[1] > 40):
                blue += 1
    top = blue/float(k) if k else 0
    # not the boot logo: boot logo is mostly black
    blk = 0; n = 0
    for y in range(0, h, 20):
        for x in range(0, w, 20):
            c = px(p, w, x, y)
            n += 1
            if c[0] < 25 and c[1] < 25 and c[2] < 25:
                blk += 1
    blackfrac = blk/float(n) if n else 0
    return (bot > 0.55 and top > 0.55 and blackfrac < 0.5)


start = time.time()
v = None
last_shot = 0
proc = 0

while True:
    el = time.time() - start
    if el > TIMEOUT_MIN*60:
        log("TIMEOUT"); break
    if v is None:
        try:
            v = Vnc(PORT)
            log("connected %dx%d" % (v.w, v.h))
        except Exception as e:
            time.sleep(3); continue
    try:
        v.refresh(0.9)
        p = decode_rgb(v)
    except Exception as e:
        log("conn lost %s -> reconnect" % e)
        v = None; time.sleep(3); continue

    if is_desktop(p, v.w, v.h):
        # confirm with a second look
        time.sleep(3)
        try:
            v.refresh(0.9); p2 = decode_rgb(v)
        except Exception:
            p2 = p
        if is_desktop(p2, v.w, v.h):
            elapsed = (datetime.datetime.now() - T0).total_seconds()
            proc += 1
            try: v.save("%02d_DESKTOP.png" % proc, OUT)
            except Exception: pass
            log("*** DESKTOP READY at %s  (T0+%.1f min = %.0f s)" % (
                datetime.datetime.now().strftime("%H:%M:%S"),
                elapsed/60.0, elapsed))
            break

    # keep a heartbeat + periodic screenshot
    now = time.time()
    if now - last_shot > 120:
        last_shot = now
        proc += 1
        try: v.save("%02d_progress.png" % proc, OUT)
        except Exception: pass
        log("progress @ T0+%.1f min" % ((datetime.datetime.now()-T0).total_seconds()/60.0))

    time.sleep(4)
