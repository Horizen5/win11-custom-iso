# -*- coding: utf-8 -*-
"""
drive4.py - Automatic Windows Setup driver with auto-reconnect.

Same as drive3 but re-establishes the VNC connection whenever it drops
(WinError 10053 / EOF), which happens while the guest is rebooting or when
the VNC service restarts during boot.

Usage: python drive4.py <port> <outdir> <label> [timeout_min]
"""
import sys, time, os, io, hashlib, socket
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

PORT = int(sys.argv[1])
OUT = sys.argv[2]
LABEL = sys.argv[3]
TIMEOUT_MIN = float(sys.argv[4]) if len(sys.argv) > 4 else 70.0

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
    black = 0; n = 0
    for y in range(0, h, 24):
        for x in range(0, w, 24):
            i = (y * w + x) * 3
            n += 1
            if px[i] < 25 and px[i+1] < 25 and px[i+2] < 25:
                black += 1
    br = black / float(n)

    y = h - 10
    dk = 0; m = 0
    for x in range(0, w, 8):
        i = (y * w + x) * 3
        m += 1
        if px[i] < 70 and px[i+1] < 70 and px[i+2] < 70:
            dk += 1
    bot = dk / float(m)

    nb = 0; k = 0
    for y in range(20, h // 2, 20):
        for x in range(0, w, 20):
            i = (y * w + x) * 3
            k += 1
            if not (px[i] < 30 and px[i+1] < 30 and px[i+2] < 30):
                nb += 1
    top = nb / float(k)
    return br, bot, top

def is_desktop(px, w, h):
    br, bot, top = analyze(px, w, h)
    return (bot > 0.75) and (top > 0.25) and (br < 0.75)

TARGETS = [
    ("next_br",      (773, 621)),
    ("next_lang",    (772, 541)),
    ("install_now",  (510, 377)),
    ("os_next",      (795, 558)),
    ("next_center",  (511, 560)),
    ("next_br2",     (776, 620)),
    ("ok_center",    (512, 470)),
    ("centered",     (512, 384)),
]

def connect():
    for attempt in range(60):
        try:
            vv = Vnc(PORT)
            log("connected %dx%d (attempt %d)" % (vv.w, vv.h, attempt + 1))
            return vv
        except Exception as e:
            if attempt % 5 == 0:
                log("connect retry %d: %s" % (attempt + 1, e))
            time.sleep(2)
    raise RuntimeError("cannot connect")

v = connect()
start = time.time()
shot_no = 0
prev = None
same = 0
tid = 0
last_action = 0.0
STUCK = 6

while True:
    elapsed = time.time() - start
    if elapsed > TIMEOUT_MIN * 60:
        log("TIMEOUT %.1f min" % (elapsed / 60)); break

    try:
        v.refresh(0.9)
        px = decode_rgb(v)
    except Exception as e:
        log("conn lost (%s) -> reconnect" % e)
        try:
            v = connect()
            prev = None; same = 0
        except Exception as e2:
            log("reconnect failed: %s" % e2); break
        continue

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
            log("change #%d %.2fmin black=%.2f bot=%.2f top=%.2f"
                % (shot_no, elapsed/60, br, bot, top))
            tid = 0
        same = 0
        prev = h_

    if br > 0.85:
        time.sleep(2); continue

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
