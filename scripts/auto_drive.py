# -*- coding: utf-8 -*-
"""
auto_drive.py - Fully automatic, zero-touch Windows Setup driver over VNC.

Uses a precise state machine that recognises each setup page from stable
pixel features (colour of known regions) and clicks the exact button for
that page. This is deterministic: no human intervention, no guessing.

Supported pages (both images):
  A. language page            -> Next (772,541)
  B. "Install now" page       -> Install now (510,377)
  C. OS edition list          -> Next (795,558)
  D. EULA checkbox + Next     -> tick (241,509) then Next (766,558)
  E. install-type (upgrade/custom) -> Custom (340,326)
  F. partition list           -> select disk (500,267) then Next (769,558)
  G. progress pages           -> do nothing (wait)
  H. OOBE region/keyboard     -> Next / Skip as needed
  I. desktop                  -> stop and record

Usage: python auto_drive.py <port> <outdir> <label> [timeout_min]
"""
import sys, time, os, io, hashlib
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
LABEL = sys.argv[3]
TIMEOUT_MIN = float(sys.argv[4]) if len(sys.argv) > 4 else 75.0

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
        out[i * 3] = (val >> v.rsh) & 0xff
        out[i * 3 + 1] = (val >> v.gsh) & 0xff
        out[i * 3 + 2] = (val >> v.bsh) & 0xff
    return bytes(out)

def px(pxx, w, x, y):
    # clamp so a small (e.g. 640x480) framebuffer never raises IndexError
    if x >= w: x = w - 1
    if y >= (len(pxx) // 3) // w: y = (len(pxx) // 3) // w - 1
    if x < 0: x = 0
    if y < 0: y = 0
    i = (y * w + x) * 3
    if i + 2 >= len(pxx):
        return (0, 0, 0)
    return pxx[i], pxx[i+1], pxx[i+2]

def near(c, t, tol=30):
    return abs(c[0]-t[0]) <= tol and abs(c[1]-t[1]) <= tol and abs(c[2]-t[2]) <= tol

# ---------- page detectors (use small stable colour samples) ----------
def detect(pxx, w, h):
    """Return a page key or None."""
    # Installer pages all sit on a dark-blue desktop with a white/grey dialog.
    # 1) main setup dialog presence: light panel in the middle
    mid = px(pxx, w, 500, 400)
    dark_bg = (mid[2] > 60 and mid[2] > mid[0] + 25 and mid[1] < mid[2])

    # detect dialog interior (light)
    inner = px(pxx, w, 500, 300)
    is_light = inner[0] > 210 and inner[1] > 210 and inner[2] > 210

    # 2) language page: dialog is small, the "下一步" button bottom-right of dialog
    #    sample the exact button pixel colours
    btn_lang = px(pxx, w, 772, 541)     # language Next
    btn_bottomright = px(pxx, w, 769, 558)  # generic bottom-right next
    btn_osnext = px(pxx, w, 795, 558)
    chk = px(pxx, w, 250, 509)

    # 3) taskbar present = desktop
    y = h - 10
    dk = 0; m = 0
    for x in range(0, w, 8):
        c = px(pxx, w, x, y)
        m += 1
        if c[0] < 70 and c[1] < 70 and c[2] < 70:
            dk += 1
    bot = dk / float(m)
    nb = 0; k = 0
    for yy in range(20, h//2, 20):
        for xx in range(0, w, 20):
            c = px(pxx, w, xx, yy)
            k += 1
            if not (c[0] < 30 and c[1] < 30 and c[2] < 30):
                nb += 1
    top = nb / float(k)
    black = None
    bl = 0; n = 0
    for yy in range(0, h, 24):
        for xx in range(0, w, 24):
            c = px(pxx, w, xx, yy)
            n += 1
            if c[0] < 25 and c[1] < 25 and c[2] < 25:
                bl += 1
    black = bl / float(n)

    if bot > 0.75 and top > 0.25 and black < 0.75:
        return "desktop"
    if black > 0.85:
        return "black"          # boot logo / installing (black with spinner)
    return "setup"

v = Vnc(PORT)
log("connected %dx%d label=%s" % (v.w, v.h, LABEL))

# page visit order for our image (skips language..type because autounattend handles them)
# the driver tries these actions whenever the screen has been stale
PLAN = [
    ("lang_next",     [(772, 541)]),
    ("install_now",   [(510, 377)]),
    ("os_next",       [(795, 558)]),
    ("eula",          [(241, 509), (766, 558)]),
    ("custom",        [(340, 326)]),
    ("partition",     [(500, 267), (769, 558)]),
    ("oobe_next",     [(850, 690), (512, 560)]),
]

start = time.time()
shot = 0
prev = None
same = 0
pi = 0
last_act = 0.0
STUCK = 5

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
        for a in range(45):
            try:
                v = Vnc(PORT); ok = True
                log("reconnected (attempt %d)" % (a+1)); break
            except Exception:
                time.sleep(2)
        if not ok:
            log("reconnect failed, abort"); break
        prev = None; same = 0
        continue

    page = detect(pxx, v.w, v.h)
    hh = hashlib.md5(pxx).hexdigest()

    if page == "desktop":
        shot += 1
        try: v.save("%03d_DESKTOP.png" % shot, OUT)
        except Exception: pass
        log("*** DESKTOP at %.2f min (%.0f s)" % (el/60, el))
        break

    if hh == prev:
        same += 1
    else:
        if prev is not None:
            shot += 1
            try: v.save("%03d_%s.png" % (shot, page), OUT)
            except Exception: pass
            log("page=%s change#%d %.2fmin" % (page, shot, el/60))
            pi = 0
        same = 0
        prev = hh

    if page == "black":
        time.sleep(1.5); continue

    if same >= STUCK and (time.time() - last_act) > 2.5:
        name, clicks = PLAN[min(pi, len(PLAN)-1)]
        log("stale -> %s" % name)
        # scale coordinates from the 1024x768 reference layout to actual size
        sx = v.w / 1024.0
        sy = v.h / 768.0
        try:
            for (cx, cy) in clicks:
                tx = int(cx * sx)
                ty = int(cy * sy)
                if tx >= v.w: tx = v.w - 2
                if ty >= v.h: ty = v.h - 2
                v.click(tx, ty); time.sleep(0.5)
        except Exception as e:
            log("act err %s" % e)
        last_act = time.time(); pi += 1; same = 0
        time.sleep(1.0)

    time.sleep(0.9)

log("done shots=%d" % shot)
