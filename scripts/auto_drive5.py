# -*- coding: utf-8 -*-
"""
auto_drive5.py - final Setup driver.

Fixes vs drive4:
  1. Mouse-cursor masking: the VNC server renders the pointer into the frame,
     so when the pointer jitters the raw hash changes even though the page did
     not. We blank a 32x32 box around all *changed* pixels before hashing, i.e.
     we compare frames ignoring small localised changes (cursor).
     Implementation: divide the frame into 16x16 cells, compute a per-cell
     average colour, and hash the cell grid. A moving cursor alters at most a
     couple of cells' averages very slightly, so we quantise the averages
     (>>4) which makes the hash stable against cursor motion but sensitive to
     real page transitions.
  2. No fragile language detection (it false-matched the partition table).
  3. Hard cap: each PLAN entry is tried at most MAX_RETRY times, then advance,
     with a global guard so we can never loop forever.

Usage: python auto_drive5.py <port> <outdir> <label> <A|B> [timeout_min]
"""
import sys, time, os, io, hashlib
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
LABEL = sys.argv[3]
PROFILE = sys.argv[4] if len(sys.argv) > 4 else "A"
TIMEOUT_MIN = float(sys.argv[5]) if len(sys.argv) > 5 else 70.0

PLAN_A = [
    ("lang",     [(772, 541)]),
    ("install",  [(510, 377)]),
    ("oslist",   [(500, 300), (795, 558)]),
    ("eula",     [(241, 509), (766, 558)]),
    ("type",     [(340, 326)]),
    ("part",     [(500, 267), (773, 621)]),
    ("oobe_kb",  [(850, 690)]),
    ("oobe2",    [(512, 560)]),
]
PLAN_B = [
    ("lang",     [(769, 541)]),
    ("install",  [(511, 377)]),
    ("oslist",   [(500, 255), (796, 558)]),
    ("eula",     [(241, 509), (766, 558)]),
    ("type",     [(340, 326)]),
    ("part",     [(500, 267), (769, 558)]),
    ("oobe_kb",  [(850, 690)]),
    ("oobe2",    [(512, 560)]),
]
PLAN = PLAN_A if PROFILE == "A" else PLAN_B

os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(OUT, LABEL + "_auto_timeline.txt")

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
        val = int.from_bytes(fb[i * step:(i + 1) * step], "big" if be else "little")
        out[i*3]   = (val >> v.rsh) & 0xff
        out[i*3+1] = (val >> v.gsh) & 0xff
        out[i*3+2] = (val >> v.bsh) & 0xff
    return bytes(out)


def px(pxx, w, x, y):
    if x >= w: x = w - 1
    if x < 0: x = 0
    hh = (len(pxx) // 3) // w
    if y >= hh: y = hh - 1
    if y < 0: y = 0
    i = (y * w + x) * 3
    if i + 2 >= len(pxx):
        return (0, 0, 0)
    return pxx[i], pxx[i+1], pxx[i+2]


def classify(pxx, w, h):
    n = 0; bl = 0
    for y in range(0, h, 20):
        for x in range(0, w, 20):
            c = px(pxx, w, x, y)
            n += 1
            if c[0] < 25 and c[1] < 25 and c[2] < 25:
                bl += 1
    blackfrac = bl / float(n) if n else 0
    if blackfrac > 0.80:
        return "black"

    dk = 0; m = 0
    for x in range(0, w, 6):
        c = px(pxx, w, x, h - 8)
        m += 1
        if c[0] < 80 and c[1] < 80 and c[2] < 80:
            dk += 1
    bot = dk / float(m) if m else 0

    nb = 0; k = 0
    for y in range(20, h // 2, 20):
        for x in range(0, w, 20):
            c = px(pxx, w, x, y)
            k += 1
            if not (c[0] < 30 and c[1] < 30 and c[2] < 30):
                nb += 1
    top = nb / float(k) if k else 0

    if bot > 0.55 and top > 0.30:
        return "desktop"
    return "setup"


def cellhash(pxx, w, h, cell=24):
    """Cursor-tolerant hash: quantise per-cell mean to 4-bit per channel."""
    bh = []
    for cy in range(0, h, cell):
        for cx in range(0, w, cell):
            r = g = b = c = 0
            for y in range(cy, min(cy+cell, h), 6):
                for x in range(cx, min(cx+cell, w), 6):
                    cc = px(pxx, w, x, y)
                    r += cc[0]; g += cc[1]; b += cc[2]; c += 1
            if not c: c = 1
            bh.append((r//c) >> 4)
            bh.append((g//c) >> 4)
            bh.append((b//c) >> 4)
    return hashlib.md5(bytes(bh)).hexdigest()


v = Vnc(PORT)
log("connected %dx%d label=%s profile=%s" % (v.w, v.h, LABEL, PROFILE))

start = time.time()
shot = 0
prev = None
pi = 0
retry = 0
MAX_RETRY = 5
awaiting = False
wait_since = 0.0
guard = 0

while True:
    el = time.time() - start
    if el > TIMEOUT_MIN * 60:
        log("TIMEOUT %.1f min" % (el/60)); break

    try:
        v.refresh(0.9)
        pxx = decode_rgb(v)
    except Exception as e:
        log("conn err %s -> reconnect" % e)
        ok = False
        for a in range(60):
            try:
                v = Vnc(PORT); ok = True
                log("reconnected (attempt %d)" % (a+1)); break
            except Exception:
                time.sleep(2)
        if not ok:
            log("reconnect failed, abort"); break
        prev = None; awaiting = False
        continue

    page = classify(pxx, v.w, v.h)
    hh = cellhash(pxx, v.w, v.h)
    changed = (prev is not None and hh != prev)

    if page == "desktop":
        shot += 1
        try: v.save("%03d_DESKTOP.png" % shot, OUT)
        except Exception: pass
        log("*** DESKTOP at %.2f min (%.0f s)" % (el/60, el))
        break

    if changed:
        shot += 1
        if shot <= 45 or shot % 5 == 0:
            try: v.save("%03d_%s.png" % (shot, page), OUT)
            except Exception: pass
        log("change#%d page=%s %.2fmin" % (shot, page, el/60))

    prev = hh

    if page == "black":
        if awaiting:
            awaiting = False
        time.sleep(1.5); continue

    if awaiting:
        if changed:
            log("  -> OK, advance past %s" % PLAN[min(pi, len(PLAN)-1)][0])
            pi += 1; retry = 0; awaiting = False
        elif time.time() - wait_since > 6.0:
            retry += 1
            if retry >= MAX_RETRY:
                log("  -> gave up on %s, advance" % PLAN[min(pi, len(PLAN)-1)][0])
                pi += 1; retry = 0; awaiting = False
            else:
                awaiting = False   # will re-click below
        else:
            time.sleep(0.5); continue

    if not awaiting and pi < len(PLAN):
        name, clicks = PLAN[pi]
        sx = v.w / 1024.0; sy = v.h / 768.0
        try:
            for (cx, cy) in clicks:
                tx = int(cx * sx); ty = int(cy * sy)
                if tx >= v.w: tx = v.w - 2
                if ty >= v.h: ty = v.h - 2
                v.click(tx, ty)
                time.sleep(0.6)
            log("click %s try=%d at %.0f,%.0f" % (name, retry+1,
                clicks[0][0]*sx, clicks[0][1]*sy))
        except Exception as e:
            log("click err %s" % e)
        awaiting = True
        wait_since = time.time()
        guard += 1
        if guard > 400:
            log("guard tripped, abort"); break
        continue

    time.sleep(1.0)

log("done shots=%d" % shot)
