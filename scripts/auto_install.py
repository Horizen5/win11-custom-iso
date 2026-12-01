# -*- coding: utf-8 -*-
"""
auto_install.py - Fully automatic Windows installer driver over VNC.

Drives a Windows 11 setup wizard by repeatedly:
  1. grabbing the framebuffer
  2. classifying which screen we are on
  3. sending the right key/click
  4. recording a timestamped screenshot

Stops when the desktop is detected (or on timeout).
Usage: python auto_install.py <vnc_port> <outdir> <label> [timeout_min]
"""
import sys, time, os, io
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5901
OUT = sys.argv[2] if len(sys.argv) > 2 else r"D:\iso_build\shots\auto"
LABEL = sys.argv[3] if len(sys.argv) > 3 else "vm"
TIMEOUT_MIN = float(sys.argv[4]) if len(sys.argv) > 4 else 45.0

os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(OUT, LABEL + "_timeline.txt")

def log(msg):
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    print(line, flush=True)
    with io.open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

# ---------------- screen classification ----------------
# The guest screen is 1024x768 in this setup. We sample a grid of pixels and
# use simple heuristics to tell the installer screens apart.
# Each profile returns None if it does not match.

def rgb_at(px, x, y, w):
    i = (y * w + x) * 3
    return px[i], px[i + 1], px[i + 2]

def is_dark_blue(px, x, y, w):
    r, g, b = rgb_at(px, x, y, w)
    return b > 60 and b > r + 25 and g < b

def is_light(px, x, y, w):
    r, g, b = rgb_at(px, x, y, w)
    return r > 200 and g > 200 and b > 200

classify_cache = {"last": None, "same": 0}

def classify(px, w, h):
    """Return a string label describing the current screen."""
    # sample center-left area (dialog body) and top-left (dialog chrome)
    # 1) Windows Setup language page: large uniform blue backdrop, small dialog centered
    blue_ratio = 0
    for yy in range(0, h, 32):
        for xx in range(0, w, 32):
            if is_dark_blue(px, xx, yy, w):
                blue_ratio += 1
    total = (h // 32 + 1) * (w // 32 + 1)

    # 2) partitioning page has a big white list box in the middle
    white_band = 0
    for xx in range(w // 4, 3 * w // 4, 8):
        if is_light(px, xx, int(h * 0.45), w):
            white_band += 1

    rel_blue = blue_ratio / float(total)
    rel_white = white_band / float(len(range(w // 4, 3 * w // 4, 8)))

    if rel_white > 0.6:
        return "partition"
    if rel_blue > 0.75:
        return "setup_blue"
    return "other"

def desktop_like(px, w, h):
    """Very rough desktop detector: bottom strip has the dark taskbar."""
    # taskbar: mostly dark, uniform, spanning full width near the bottom
    y = h - 12
    dark = 0
    for x in range(0, w, 8):
        r, g, b = rgb_at(px, x, y, w)
        if r < 60 and g < 60 and b < 60:
            dark += 1
    n = len(range(0, w, 8))
    return dark / float(n) > 0.75

# ---------------- main loop ----------------
v = Vnc(PORT)
log("connected: %dx%d bpp=%d label=%s" % (v.w, v.h, v.bpp, LABEL))

start = time.time()
last_label = None
label_since = time.time()
shot_no = 0
step = 0

def snap(tag):
    global shot_no
    shot_no += 1
    name = "%02d_%s.png" % (shot_no, tag)
    try:
        v.save(name, OUT)
    except Exception as e:
        print("  save failed:", e)

while True:
    elapsed = time.time() - start
    if elapsed > TIMEOUT_MIN * 60:
        log("TIMEOUT after %.1f min" % (elapsed / 60))
        break

    try:
        v.refresh(1.0)
        px = v.decode_full() if hasattr(v, "decode_full") else None
    except Exception as e:
        log("grab error: %s" % e)
        time.sleep(2)
        continue

    # decode framebuffer to RGB bytes
    px = v.decode_full() if hasattr(v, "decode_full") else None

    if px is None:
        # fallback: build pixel bytes ourselves
        w, h, bpp, be = v.w, v.h, v.bpp, v.be
        px = bytearray(w * h * 3)
        for i in range(w * h):
            val = int.from_bytes(v.fb[i * (bpp // 8):(i + 1) * (bpp // 8)],
                                 "big" if be else "little")
            px[i * 3] = (val >> v.rsh) & 0xff
            px[i * 3 + 1] = (val >> v.gsh) & 0xff
            px[i * 3 + 2] = (val >> v.bsh) & 0xff
        px = bytes(px)

    lab = classify(px, v.w, v.h)

    if lab != last_label:
        log("screen -> %s (%.1fs elapsed)" % (lab, elapsed))
        last_label = lab
        label_since = time.time()
        snap(lab)

    if desktop_like(px, v.w, v.h):
        log("DESKTOP DETECTED at %.1f min (%.0f s)" % (elapsed / 60, elapsed))
        snap("desktop")
        break

    step += 1
    if step % 15 == 0:
        log("... still %s, elapsed %.1f min" % (lab, elapsed / 60))

    # --- act on the current screen ---
    if lab == "setup_blue":
        # language page / any wizard page with blue backdrop: press Enter to advance
        v.tap(0xFF0D)
        time.sleep(1.0)
    elif lab == "partition":
        # highlight disk then click "next" button (bottom-right ~ (773,621) on 1024x768)
        v.click(773, 621)
        time.sleep(1.0)
    else:
        time.sleep(2)

log("driver finished. shots=%d dir=%s" % (shot_no, OUT))
