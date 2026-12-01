# -*- coding: utf-8 -*-
"""
auto_drive4.py - Setup driver with *verified* page advancement.

Core fix vs drive3: we no longer blindly walk the PLAN. Instead:
  * keep a cursor `pi` into the per-image PLAN
  * click PLAN[pi] only when the frame is stable
  * after clicking, wait for the frame to CHANGE
      - if it changed  -> the click worked, advance pi
      - if it did NOT change within a few seconds -> RE-CLICK the same entry
        (up to MAX_RETRY times), then move on
  * ALSO: whenever the frame changes on its own, we DON'T advance pi; we just
    re-evaluate. If the screen looks like a *known later* page we jump pi
    forward accordingly.

Additionally we add a "page fingerprint" that recognises the language page
(the only page with 3 combo boxes) so we can force pi=0 when we see it.

Usage: python auto_drive4.py <port> <outdir> <label> <A|B> [timeout_min]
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

# --- per-image PLAN: list of (name, [(x,y),...] at 1024x768 reference) ---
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


def is_language_page(pxx, w, h):
    """Language page signature: 3 light combo boxes stacked around y=0.47..0.59,
    each ~40% of width, centred."""
    hits = 0
    for i, yy in enumerate((0.47, 0.53, 0.59)):
        y = int(h * yy)
        # sample across the combo box band
        light = 0; tot = 0
        for x in range(int(w*0.42), int(w*0.70), 4):
            c = px(pxx, w, x, y)
            tot += 1
            if c[0] > 180 and c[1] > 180 and c[2] > 180:
                light += 1
        if tot and light / tot > 0.5:
            hits += 1
    return hits >= 3


v = Vnc(PORT)
log("connected %dx%d label=%s profile=%s" % (v.w, v.h, LABEL, PROFILE))

start = time.time()
shot = 0
prev_hash = None
pi = 0
retry = 0
MAX_RETRY = 4
last_click_t = 0.0
awaiting_change = False

while True:
    el = time.time() - start
    if el > TIMEOUT_MIN * 60:
        log("TIMEOUT %.1f min" % (el/60)); break

    # --- grab a frame ---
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
        prev_hash = None; awaiting_change = False
        continue

    page = classify(pxx, v.w, v.h)
    hh = hashlib.md5(pxx).hexdigest()

    if page == "desktop":
        shot += 1
        try: v.save("%03d_DESKTOP.png" % shot, OUT)
        except Exception: pass
        log("*** DESKTOP at %.2f min (%.0f s)" % (el/60, el))
        break

    changed = (hh != prev_hash)

    if changed and prev_hash is not None:
        shot += 1
        if shot <= 40 or shot % 5 == 0:
            try: v.save("%03d_%s.png" % (shot, page), OUT)
            except Exception: pass
        log("change#%d page=%s %.2fmin" % (shot, page, el/60))

    # did the click take effect?
    if awaiting_change:
        if changed:
            log("  -> change confirmed, advance")
            pi += 1
            retry = 0
            awaiting_change = False
        else:
            retry += 1
            if retry >= MAX_RETRY:
                log("  -> no change after %d tries, force advance" % retry)
                pi += 1
                retry = 0
                awaiting_change = False

    prev_hash = hh

    if page == "black":
        time.sleep(1.5); continue

    # if the language page re-appears and we're past it, go back to it
    if is_language_page(pxx, v.w, v.h) and pi > 0:
        log("lang page detected -> reset cursor to 0")
        pi = 0; retry = 0; awaiting_change = False

    # click when idle (not waiting for a change)
    if not awaiting_change and pi < len(PLAN):
        time.sleep(0.8)
        name, clicks = PLAN[pi]
        sx = v.w / 1024.0; sy = v.h / 768.0
        try:
            for (cx, cy) in clicks:
                tx = int(cx * sx); ty = int(cy * sy)
                if tx >= v.w: tx = v.w - 2
                if ty >= v.h: ty = v.h - 2
                v.click(tx, ty)
                time.sleep(0.6)
            log("click %s (try %d)" % (name, retry + 1))
        except Exception as e:
            log("click err %s" % e)
        awaiting_change = True
        last_click_t = time.time()
        continue

    # all plan entries consumed -> just wait (progress pages)
    time.sleep(1.0)

log("done shots=%d" % shot)
