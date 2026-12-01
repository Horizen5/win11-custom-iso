# -*- coding: utf-8 -*-
"""
drive2.py - Robust automatic Windows Setup driver over VNC.

Principle: "if the screen has not changed for a while, click the area that
advances the wizard, trying a list of known button positions in order."

This avoids fragile pixel classification: we simply detect *staleness* and
sweep through candidate click targets (plus Enter/Tab as fallbacks) until the
screen changes.

Records a timeline plus periodic screenshots. Stops at desktop or timeout.

Usage: python drive2.py <port> <outdir> <label> [timeout_min] [mode]
   mode: "generic" (default) - alternating clicks + Enter
         "part"              - starts at the partitioning page
"""
import sys, time, os, io, hashlib
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
LABEL = sys.argv[3]
TIMEOUT_MIN = float(sys.argv[4]) if len(sys.argv) > 4 else 40.0
MODE = sys.argv[5] if len(sys.argv) > 5 else "generic"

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

def desktop_like(px, w, h):
    # Windows desktop: dark taskbar across the bottom AND non-uniform content above
    y = h - 10
    dark = 0; n = 0
    for x in range(0, w, 8):
        i = (y * w + x) * 3
        n += 1
        if px[i] < 70 and px[i+1] < 70 and px[i+2] < 70:
            dark += 1
    return dark / float(n) > 0.8

W, H = 1024, 768
# candidate "advance" targets, tried in rotation when stuck
TARGETS = [
    ("btn_next_br",      (773, 621)),   # bottom-right Next (partition / most pages)
    ("btn_next_lang",    (772, 541)),   # language page Next
    ("btn_install_now",  (510, 377)),   # "现在安装"
    ("btn_next_center",  (511, 377)),   # generic centered primary
    ("btn_next_br2",     (774, 620)),
    ("btn_center_wide",  (512, 560)),   # EULA / version list OK area
    ("btn_br_small",     (795, 621)),
]

v = Vnc(PORT)
log("connected %dx%d bpp=%d label=%s mode=%s" % (v.w, v.h, v.bpp, LABEL, MODE))

start = time.time()
shot_no = 0
prev = None
same = 0
tid = 0
last_action = 0.0
STUCK = 5

while True:
    elapsed = time.time() - start
    if elapsed > TIMEOUT_MIN * 60:
        log("TIMEOUT %.1f min" % (elapsed / 60))
        break

    try:
        v.refresh(1.0)
        px = decode_rgb(v)
    except Exception as e:
        log("grab err %s" % e); time.sleep(1.5); continue

    if desktop_like(px, v.w, v.h):
        shot_no += 1
        try: v.save("%03d_DESKTOP.png" % shot_no, OUT)
        except Exception: pass
        log("*** DESKTOP DETECTED  elapsed=%.1f min (%.0f s)" % (elapsed/60, elapsed))
        break

    h = hashlib.md5(px).hexdigest()
    if h == prev:
        same += 1
    else:
        if prev is not None:
            shot_no += 1
            try: v.save("%03d_screen.png" % shot_no, OUT)
            except Exception: pass
            log("screen change #%d at %.2f min" % (shot_no, elapsed/60))
            tid = 0
        same = 0
        prev = h

    if same >= STUCK and (time.time() - last_action) > 3.5:
        name, (cx, cy) = TARGETS[min(tid, len(TARGETS)-1)]
        log("stale %ds -> try %s @(%d,%d)" % (same, name, cx, cy))
        try:
            v.click(cx, cy)
            time.sleep(0.4)
            v.tap(0xFF0D)      # Enter as backup
        except Exception as e:
            log("act err %s" % e)
        last_action = time.time()
        tid += 1
        same = 0
        time.sleep(1.5)

    # periodic snapshot so we always have evidence
    if int(elapsed) % 120 == 0 and int(elapsed) > 0:
        shot_no += 1
        try: v.save("%03d_t%dmin.png" % (shot_no, int(elapsed/60)), OUT)
        except Exception: pass
        time.sleep(1.0)

    time.sleep(1.0)

log("done shots=%d" % shot_no)
