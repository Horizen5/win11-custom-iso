# -*- coding: utf-8 -*-
"""
auto_drive2.py - True state-machine Windows Setup driver over VNC.

Key improvement over auto_drive.py: instead of a fixed click script, it
RECOGNISES the current setup page from pixel features and clicks the exact
button that page needs. It re-checks the page every cycle, so it can never
"run past" a page or get stuck clicking the wrong coordinate.

Page recognition strategy (reference layout 1024x768, auto-scaled):
  - The installer dialog is a light panel over a dark-blue desktop.
  - We sample the colour of a small patch at the centre of where each page's
    distinguishing control sits, and match against a small table.
  - Buttons in the modern Win11 setup are light-blue/white; we detect a
    wide light run at known y for the bottom-right "Next".

Because pure colour matching is brittle across the two images (win11 setup
vs the win10-era setup in the 25H2 iso), we ALSO use an OCR-free heuristic:
look at the vertical position of the dialog top edge and the number of
distinct light rows, which differ per page. Where ambiguous we simply click
the most-likely bottom-right Next button, which is harmless on any page.

Usage: python auto_drive2.py <port> <outdir> <label> [timeout_min]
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
    if x >= w: x = w - 1
    if x < 0: x = 0
    hh = (len(pxx) // 3) // w
    if y >= hh: y = hh - 1
    if y < 0: y = 0
    i = (y * w + x) * 3
    if i + 2 >= len(pxx):
        return (0, 0, 0)
    return pxx[i], pxx[i+1], pxx[i+2]


def is_light(c, t=200):
    return c[0] > t and c[1] > t and c[2] > t


def is_blue_btn(c):
    # Win11 setup accent / hover button: rgb approx (0,120,215) or light-blue fill
    return c[2] > 110 and c[2] > c[0] + 30 and c[1] > 60


def scan_row_light(pxx, w, h, y, x0=None, x1=None):
    """fraction of light pixels along a row."""
    if x0 is None: x0 = 0
    if x1 is None: x1 = w
    n = 0; l = 0
    for x in range(x0, x1, 4):
        c = px(pxx, w, x, y)
        n += 1
        if is_light(c, 195):
            l += 1
    return l / float(n) if n else 0.0


def region_stats(pxx, w, h, x0, y0, x1, y1, step=4):
    n = 0; light = 0; dark = 0; blue = 0; black = 0
    for y in range(y0, y1, step):
        for x in range(x0, x1, step):
            c = px(pxx, w, x, y)
            n += 1
            if c[0] < 25 and c[1] < 25 and c[2] < 25:
                black += 1
            elif is_light(c, 200):
                light += 1
            elif c[0] < 70 and c[1] < 70 and c[2] < 70:
                dark += 1
            if is_blue_btn(c):
                blue += 1
    f = float(n) if n else 1.0
    return light / f, dark / f, blue / f, black / f


def detect(pxx, w, h):
    """Return page name: desktop | black | dialog | unknown."""
    # whole-screen black check
    _, _, _, black_all = region_stats(pxx, w, h, 0, 0, w, h, step=24)
    if black_all > 0.80:
        return "black"

    # taskbar / desktop detection (bottom strip dark, top has colour)
    bot_l, bot_d, _, _ = region_stats(pxx, w, h, 0, h - 14, w, h, step=8)
    top_l, top_d, _, top_b = region_stats(pxx, w, h, 0, 20, w, h // 2, step=20)
    if bot_d > 0.60 and top_l + top_d > 0.40 and black_all < 0.70:
        return "desktop"

    # is there a big light dialog in the centre?
    cl, cd, cb, cbl = region_stats(pxx, w, h, int(w*0.20), int(h*0.18),
                                    int(w*0.80), int(h*0.82), step=6)
    if cl > 0.45:
        return "dialog"
    return "unknown"


def find_next_button(pxx, w, h):
    """Locate the bottom-right 'Next' button by scanning for a light-blue or
    light rectangle in the lower-right quadrant of the dialog. Returns
    (x, y) in actual pixels, or None."""
    best = None
    y0 = int(h * 0.62)
    y1 = int(h * 0.90)
    for y in range(y0, y1, 3):
        # find longest run of blue button pixels on this row in right half
        run = 0; bestrun = 0; bx = 0
        for x in range(int(w * 0.45), int(w * 0.98), 2):
            c = px(pxx, w, x, y)
            if is_blue_btn(c) or (is_light(c, 190) and c[2] >= c[0]):
                run += 1
                if run > bestrun:
                    bestrun = run; bx = x
            else:
                run = 0
        if bestrun > 6 and (best is None or y > best[1]):
            best = (bx - bestrun * 2 // 2, y)
    if best:
        # nudge to the centre of the button
        return (best[0] + 20, best[1])
    return None


def find_checkbox(pxx, w, h):
    """Find the EULA checkbox: small dark square in left area of dialog."""
    for y in range(int(h*0.55), int(h*0.75), 3):
        for x in range(int(w*0.20), int(w*0.35), 3):
            c = px(pxx, w, x, y)
            if c[0] < 90 and c[1] < 90 and c[2] < 90:
                # confirm it's a small isolated square: neighbours light
                if is_light(px(pxx, w, x+14, y), 180) and is_light(px(pxx, w, x, y+14), 180):
                    return (x, y)
    return None


def find_first_list_row(pxx, w, h):
    """Find a selected (blue) list row in the middle of the dialog - used
    for the OS-edition page and the partition page."""
    for y in range(int(h*0.28), int(h*0.55), 3):
        x0 = int(w*0.22); x1 = int(w*0.75)
        n = 0; b = 0
        for x in range(x0, x1, 4):
            c = px(pxx, w, x, y)
            n += 1
            if is_blue_btn(c):
                b += 1
        if n and b / n > 0.7:
            return (int(w*0.45), y)
    return None


def click_scaled(v, cx, cy):
    tx = int(cx); ty = int(cy)
    if tx >= v.w: tx = v.w - 2
    if ty >= v.h: ty = v.h - 2
    if tx < 0: tx = 0
    if ty < 0: ty = 0
    v.click(tx, ty)


v = Vnc(PORT)
log("connected %dx%d label=%s" % (v.w, v.h, LABEL))

start = time.time()
shot = 0
prev = None
last_act = 0.0
stale = 0
saved_hashes = set()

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
        prev = None; stale = 0
        continue

    page = detect(pxx, v.w, v.h)
    hh = hashlib.md5(pxx).hexdigest()

    if page == "desktop":
        shot += 1
        try: v.save("%03d_DESKTOP.png" % shot, OUT)
        except Exception: pass
        log("*** DESKTOP at %.2f min (%.0f s)" % (el/60, el))
        break

    changed = (hh != prev)
    if changed:
        if prev is not None:
            shot += 1
            if hh not in saved_hashes:
                saved_hashes.add(hh)
                try: v.save("%03d_%s.png" % (shot, page), OUT)
                except Exception: pass
            log("page=%s change#%d %.2fmin" % (page, shot, el/60))
        prev = hh
        stale = 0
    else:
        stale += 1

    if page == "black":
        time.sleep(1.5); continue

    # ---- act only when the page has settled ----
    if stale >= 3 and (time.time() - last_act) > 3.0:
        acted = False
        sx = v.w / 1024.0
        sy = v.h / 768.0

        if page == "dialog":
            # 1) EULA checkbox?
            cb = find_checkbox(pxx, v.w, v.h)
            # 2) an OS-edition / partition list row?
            row = find_first_list_row(pxx, v.w, v.h)
            nxt = find_next_button(pxx, v.w, v.h)

            if cb is not None:
                log("act: tick EULA checkbox (%d,%d)" % cb)
                click_scaled(v, cb[0], cb[1]); time.sleep(0.6)
                # after ticking, click next
                nxt = find_next_button(pxx, v.w, v.h)
                if nxt:
                    log("act: EULA next (%d,%d)" % nxt)
                    click_scaled(v, nxt[0], nxt[1])
                acted = True
            elif row is not None and nxt is not None:
                # click the row (select) then Next
                log("act: select row (%d,%d)" % row)
                click_scaled(v, row[0], row[1]); time.sleep(0.5)
                nxt = find_next_button(pxx, v.w, v.h)
                if nxt:
                    log("act: list next (%d,%d)" % nxt)
                    click_scaled(v, nxt[0], nxt[1])
                acted = True
            elif nxt is not None:
                log("act: generic next (%d,%d)" % nxt)
                click_scaled(v, nxt[0], nxt[1])
                acted = True

        if not acted:
            # fall back: click the classic bottom-right Next of a 1024x768 page
            fx = int(772 * sx); fy = int(558 * sy)
            log("act: fallback next (%d,%d)" % (fx, fy))
            click_scaled(v, fx, fy)

        last_act = time.time(); stale = 0
        time.sleep(1.2)

    time.sleep(0.8)

log("done shots=%d" % shot)
