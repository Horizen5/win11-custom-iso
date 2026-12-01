# -*- coding: utf-8 -*-
"""
drive3.py - Automatic Windows Setup driver over VNC (robust desktop detection).

Screens go: black boot logo -> setup wizard -> (reboot) -> black -> OOBE -> desktop

Strategy:
  * staleness detection: if the framebuffer has not changed for N cycles,
    try the next candidate "advance" target (click + Enter).
  * desktop detection: bottom taskbar band is dark AND the top half of the
    screen is NOT almost entirely black (excludes the boot logo) AND there is
    a reasonable amount of colour variance (excludes pure-black screens).

Usage: python drive3.py <port> <outdir> <label> [timeout_min] [start_at]
   start_at: "boot" (default) - wait for the installer, then drive
             "menu" - already at the setup wizard
"""
import sys, time, os, io, hashlib
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
LABEL = sys.argv[3]
TIMEOUT_MIN = float(sys.argv[4]) if len(sys.argv) > 4 else 60.0

os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(OUT, LABEL + "_timeline.txt")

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

def analyze(px, w, h):
    """Return (is_black, bottom_dark_ratio, top_nonblack_ratio, variance_ok)."""
    # overall blackness
    black = 0
    n = 0
    for y in range(0, h, 24):
        for x in range(0, w, 24):
            i = (y * w + x) * 3
            n += 1
            if px[i] < 25 and px[i+1] < 25 and px[i+2] < 25:
                black += 1
    black_ratio = black / float(n)

    # bottom band (taskbar zone)
    y = h - 10
    dk = 0; m = 0
    for x in range(0, w, 8):
        i = (y * w + x) * 3
        m += 1
        if px[i] < 70 and px[i+1] < 70 and px[i+2] < 70:
            dk += 1
    bot = dk / float(m)

    # top half non-black ratio
    nb = 0; k = 0
    for y in range(20, h // 2, 20):
        for x in range(0, w, 20):
            i = (y * w + x) * 3
            k += 1
            if not (px[i] < 30 and px[i+1] < 30 and px[i+2] < 30):
                nb += 1
    top_nb = nb / float(k)

    return black_ratio, bot, top_nb

def is_desktop(px, w, h):
    br, bot, top = analyze(px, w, h)
    # desktop = dark taskbar at the bottom + plenty of non-black content above
    return (bot > 0.75) and (top > 0.25) and (br < 0.75)

def is_black(px, w, h):
    br, bot, top = analyze(px, w, h)
    return br > 0.85

W, H = 1024, 768
TARGETS = [
    ("next_br",      (773, 621)),
    ("next_lang",    (772, 541)),
    ("install_now",  (510, 377)),
    ("os_next",      (795, 558)),
    ("next_center",  (511, 560)),
    ("next_br2",     (776, 620)),
    ("ok_center",    (512, 470)),
    ("skip",         (850, 690)),
]

v = Vnc(PORT)
log("connected %dx%d bpp=%d label=%s" % (v.w, v.h, v.bpp, LABEL))

start = time.time()
shot_no = 0
prev = None
same = 0
tid = 0
last_action = 0.0
STUCK = 6
wizard_seen = False

while True:
    elapsed = time.time() - start
    if elapsed > TIMEOUT_MIN * 60:
        log("TIMEOUT %.1f min" % (elapsed/60))
        break

    try:
        v.refresh(0.9)
        px = decode_rgb(v)
    except Exception as e:
        log("grab err %s" % e); time.sleep(1.2); continue

    br, bot, top = analyze(px, v.w, v.h)

    if is_desktop(px, v.w, v.h):
        shot_no += 1
        try: v.save("%03d_DESKTOP.png" % shot_no, OUT)
        except Exception: pass
        log("*** DESKTOP DETECTED  elapsed=%.2f min (%.0f s)" % (elapsed/60, elapsed))
        break

    h_ = hashlib.md5(px).hexdigest()
    if h_ == prev:
        same += 1
    else:
        if prev is not None:
            shot_no += 1
            try: v.save("%03d_s%02d.png" % (shot_no, shot_no), OUT)
            except Exception: pass
            bl = "BLACK" if br > 0.85 else "screen"
            log("%s change #%d at %.2f min (black=%.2f bot=%.2f top=%.2f)"
                % (bl, shot_no, elapsed/60, br, bot, top))
            tid = 0
        same = 0
        prev = h_

    if br > 0.85:
        # black screen: could be boot logo or reboot; just wait
        time.sleep(2)
        continue

    if same >= STUCK and (time.time() - last_action) > 3.0:
        name, (cx, cy) = TARGETS[min(tid, len(TARGETS)-1)]
        log("stale %d -> %s @(%d,%d)" % (same, name, cx, cy))
        try:
            v.click(cx, cy); time.sleep(0.35); v.tap(0xFF0D)
        except Exception as e:
            log("act err %s" % e)
        last_action = time.time(); tid += 1; same = 0
        time.sleep(1.2)

    time.sleep(0.9)

log("done shots=%d" % shot_no)
