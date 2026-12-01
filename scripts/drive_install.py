# -*- coding: utf-8 -*-
"""
drive_install.py - Reliable automatic Windows Setup driver over VNC.

Strategy: action-based state machine with framebuffer change detection.
Every iteration:
  - grab framebuffer (hash it)
  - if hash unchanged for N cycles -> we are stuck on a screen -> click the
    "Next" button coordinate for that screen
  - if hash changed -> screenshot + log, wait for it to settle
Stops when the desktop taskbar pattern appears or timeout.

Usage:
  python drive_install.py <port> <outdir> <label> [flavor] [timeout_min]
    flavor: "shunshou" (26H2, starts at partition page)
            "bwcx"     (25H2, starts at language page)
"""
import sys, time, os, io, hashlib
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
LABEL = sys.argv[3]
FLAVOR = sys.argv[4] if len(sys.argv) > 4 else "shunshou"
TIMEOUT_MIN = float(sys.argv[5]) if len(sys.argv) > 5 else 40.0

os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(OUT, LABEL + "_timeline.txt")

def log(msg):
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    print(line, flush=True)
    with io.open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

# --- known button coordinates on 1024x768 ---
BTN_NEXT_LANG = (772, 541)   # language page  "下一步"
BTN_NEXT_PART = (773, 621)   # partition page "下一步"
BTN_INSTALL_NOW = (480, 585) # generic centered primary action

# Frames-per-settled before we conclude "stuck, needs a click"
STUCK_LIMIT = 5

def fbh(px):
    return hashlib.md5(px).hexdigest()

def decode_rgb(v):
    w, h, bpp, be = v.w, v.h, v.bpp, v.be
    step = bpp // 8
    out = bytearray(w * h * 3)
    fb = v.fb
    for i in range(w * h):
        val = int.from_bytes(fb[i * step:(i + 1) * step], "big" if be else "little")
        out[i * 3] = (val >> v.rsh) & 0xff
        out[i * 3 + 1] = (val >> v.gsh) & 0xff
        out[i * 3 + 2] = (val >> v.bsh) & 0xff
    return bytes(out)

def desktop_like(px, w, h):
    y = h - 10
    dark = 0
    n = 0
    for x in range(0, w, 8):
        i = (y * w + x) * 3
        r, g, b = px[i], px[i + 1], px[i + 2]
        n += 1
        if r < 70 and g < 70 and b < 70:
            dark += 1
    return dark / float(n) > 0.8

v = Vnc(PORT)
log("connected %dx%d bpp=%d label=%s flavor=%s" % (v.w, v.h, v.bpp, LABEL, FLAVOR))

start = time.time()
shot_no = 0
prev_hash = None
same_count = 0
last_click = 0.0

# positions to try, in order, when stuck
CLICK_PLAN = [
    ("lang_next", BTN_NEXT_LANG),
    ("install_now", BTN_INSTALL_NOW),
    ("part_next", BTN_NEXT_PART),
]
plan_i = 0

while True:
    elapsed = time.time() - start
    if elapsed > TIMEOUT_MIN * 60:
        log("TIMEOUT after %.1f min" % (elapsed / 60))
        break

    try:
        v.refresh(1.0)
        px = decode_rgb(v)
    except Exception as e:
        log("grab error: %s" % e)
        time.sleep(1.5)
        continue

    if desktop_like(px, v.w, v.h):
        shot_no += 1
        try:
            v.save("%02d_DESKTOP.png" % shot_no, OUT)
        except Exception:
            pass
        log("DESKTOP DETECTED  elapsed=%.1f min (%.0f s)" % (elapsed / 60, elapsed))
        break

    cur = fbh(px)
    if cur == prev_hash:
        same_count += 1
    else:
        if prev_hash is not None:
            shot_no += 1
            tag = "s%02d" % shot_no
            try:
                v.save("%s.png" % tag, OUT)
            except Exception:
                pass
            log("screen changed -> %s (%.1f min elapsed)" % (tag, elapsed / 60))
            plan_i = 0
        same_count = 0
        prev_hash = cur

    # if the screen has been identical for a while, it is waiting for input
    if same_count >= STUCK_LIMIT and (time.time() - last_click) > 4.0:
        name, (cx, cy) = CLICK_PLAN[min(plan_i, len(CLICK_PLAN) - 1)]
        log("stuck %.0fs -> click %s at (%d,%d)" % (same_count, name, cx, cy))
        try:
            v.click(cx, cy)
        except Exception as e:
            log("click failed: %s" % e)
        last_click = time.time()
        plan_i += 1
        same_count = 0
        time.sleep(3)

    time.sleep(1.0)

log("driver done. shots=%d" % shot_no)
