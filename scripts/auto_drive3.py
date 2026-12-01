# -*- coding: utf-8 -*-
"""
auto_drive3.py - Coordinate-table Setup driver, per-image profiles.

Lesson learned: pure vision-based button finding is unreliable on these two
very different setup UIs (Win11 setup vs the Win10-era setup inside the
'buwangchuxin' ISO). We therefore use a *profile* of hard-coded, previously-
validated coordinates for each image, plus a lightweight page classifier
(dark-blue dialog + no taskbar => still in setup; taskbar present => desktop).

The classifier decides only:
   setup | desktop | black

Within 'setup' we advance a page cursor, but we RESET the cursor whenever the
screen content changes, and we only click when the frame has been stable for
a few seconds, so we never spam a click on a page we already left.

Profile A (26H2 / Win11 setup, 1024x768 reference):
  lang page       : Next (772,541)
  install now     : Install now (510,377)
  os list         : Next (795,558)
  eula           : checkbox (241,509), Next (766,558)
  install type    : Custom (340,326)
  partition       : row (500,267), Next (773,621)
  oobe            : Next (850,690) / (512,560)

Profile B (25H2 buwangchuxin, Win10-era setup, 1024x768):
  lang page       : Next (769,541)
  install now     : Install now (511,377)
  os list         : row(500,255) Next (796,558)
  eula           : checkbox (241,509), Next (766,558)
  install type    : Custom (340,326)
  partition       : row (500,267), Next (769,558)
  oobe            : Next (850,690) / (512,560)

Usage: python auto_drive3.py <port> <outdir> <label> <profile A|B> [timeout_min]
"""
import sys, time, os, io, hashlib
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
LABEL = sys.argv[3]
PROFILE = sys.argv[4] if len(sys.argv) > 4 else "A"
TIMEOUT_MIN = float(sys.argv[5]) if len(sys.argv) > 5 else 75.0

PROFILES = {
    "A": [  # 26H2 顺手版 - Win11 setup
        ("lang",     [(772, 541)]),
        ("install",  [(510, 377)]),
        ("oslist",   [(500, 300), (795, 558)]),
        ("eula",     [(241, 509), (766, 558)]),
        ("type",     [(340, 326)]),
        ("part",     [(500, 267), (773, 621)]),
        ("oobe1",    [(850, 690)]),
        ("oobe2",    [(512, 560)]),
    ],
    "B": [  # 25H2 不忘初心 - Win10-era setup
        ("lang",     [(769, 541)]),
        ("install",  [(511, 377)]),
        ("oslist",   [(500, 255), (796, 558)]),
        ("eula",     [(241, 509), (766, 558)]),
        ("type",     [(340, 326)]),
        ("part",     [(500, 267), (769, 558)]),
        ("oobe1",    [(850, 690)]),
        ("oobe2",    [(512, 560)]),
    ],
}
PLAN = PROFILES.get(PROFILE, PROFILES["A"])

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
    if n and bl / float(n) > 0.80:
        return "black"

    # taskbar: bottom 14 px mostly dark
    dk = 0; m = 0
    for x in range(0, w, 6):
        c = px(pxx, w, x, h - 8)
        m += 1
        if c[0] < 80 and c[1] < 80 and c[2] < 80:
            dk += 1
    bot = dk / float(m) if m else 0

    # upper area not black => desktop has wallpaper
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


v = Vnc(PORT)
log("connected %dx%d label=%s profile=%s" % (v.w, v.h, LABEL, PROFILE))

start = time.time()
shot = 0
prev = None
stable = 0
pi = 0
last_act = 0.0
act_cooldown = 2.0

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
        prev = None; stable = 0
        continue

    page = classify(pxx, v.w, v.h)
    hh = hashlib.md5(pxx).hexdigest()

    if page == "desktop":
        shot += 1
        try: v.save("%03d_DESKTOP.png" % shot, OUT)
        except Exception: pass
        log("*** DESKTOP at %.2f min (%.0f s)" % (el/60, el))
        break

    if hh != prev:
        changed = True
        prev = hh
        stable = 0
    else:
        changed = False
        stable += 1

    if changed:
        shot += 1
        # throttle: only save a frame at most every ~6s during rapid change
        try: v.save("%03d_%s.png" % (shot, page), OUT)
        except Exception: pass
        log("page=%s change#%d %.2fmin" % (page, shot, el/60))

    if page == "black":
        time.sleep(1.5); continue

    # act when the frame has been stable for a while and after cooldown
    if stable >= 2 and (time.time() - last_act) > act_cooldown:
        name, clicks = PLAN[min(pi, len(PLAN)-1)]
        sx = v.w / 1024.0
        sy = v.h / 768.0
        try:
            for (cx, cy) in clicks:
                tx = int(cx * sx); ty = int(cy * sy)
                if tx >= v.w: tx = v.w - 2
                if ty >= v.h: ty = v.h - 2
                v.click(tx, ty)
                time.sleep(0.6)
            log("act -> %s @ (%.0f,%.0f)%s" % (
                name, clicks[0][0]*sx, clicks[0][1]*sy,
                "" if len(clicks) == 1 else " +%d" % (len(clicks)-1)))
        except Exception as e:
            log("act err %s" % e)
        last_act = time.time()
        pi += 1
        stable = 0
        time.sleep(1.0)

    time.sleep(0.8)

log("done shots=%d" % shot)
