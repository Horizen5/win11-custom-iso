"""vz.py - unified VNC driver helper.

Usage:
  python vz.py shot [outdir]
  python vz.py type "<text>" [wait_secs] [outdir]
  python vz.py key <name>
  python vz.py click <x> <y> [outdir]
  python vz.py paste "<text>" [wait_secs] [outdir]
"""
import sys, time, os
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

OUT = r"D:\iso_build\shots\vnc2"
PORT = 5901

KEYS = {
    "enter": 0xFF0D,
    "esc": 0xFF1B,
    "tab": 0xFF09,
    "shift": 0xFFE1,
    "ctrl": 0xFFE3,
    "alt": 0xFFE9,
    "win": 0xFFEB,
    "space": 0x0020,
    "up": 0xFF52,
    "down": 0xFF54,
    "left": 0xFF51,
    "right": 0xFF53,
    "bs": 0xFF08,
    "tab": 0xFF09,
}


def connect():
    v = Vnc(PORT)
    v.refresh(0.8)
    return v


def shot(name="auto.png", outdir=None):
    v = connect()
    v.refresh(1.6)
    v.save(name, outdir or OUT)
    v.s.close()


def warm(v):
    """Wake screen / give focus."""
    v.move(600, 260); time.sleep(0.25)
    v.move(601, 261); time.sleep(0.25)
    v.click(600, 260); time.sleep(0.5)
    v.tap(0xFF1B); time.sleep(0.4)
    v.tap(0xFFE1); time.sleep(0.2)   # shift = toggle to EN input mode


def type_text(v, s, settle=0.05):
    for ch in s:
        o = ord(ch)
        if not (0x20 <= o <= 0x7e):
            continue
        shift = ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" or ch in '!@#$%^&*()_+{}|:"<>?~'
        if shift:
            v.key(0xFFE1, True); time.sleep(0.03)
            v.key(o, True); time.sleep(0.05); v.key(o, False)
            time.sleep(0.02); v.key(0xFFE1, False)
        else:
            v.key(o, True); time.sleep(0.04); v.key(o, False)
        time.sleep(settle)


def enter(v, times=2, gap=0.8):
    for i in range(times):
        v.key(0xFF0D, True); time.sleep(0.15); v.key(0xFF0D, False)
        if i < times - 1:
            time.sleep(gap)


def cmd(text, wait=6.0, name="auto.png", outdir=None, warmup=True):
    """Type a command, press enter twice, wait, screenshot."""
    v = connect()
    if warmup:
        warm(v)
    type_text(v, text)
    time.sleep(0.4)
    enter(v, 2, 0.9)
    time.sleep(wait)
    v.refresh(2.0)
    v.save(name, outdir or OUT)
    v.s.close()
    print("cmd sent:", text)


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__); sys.exit(0)
    op = args[0].lower()
    if op == "shot":
        shot(args[1] if len(args) > 1 else "auto.png",
             args[2] if len(args) > 2 else None)
    elif op == "type":
        v = connect(); warm(v); type_text(v, args[1])
        enter(v, 2, 0.9)
        w = float(args[2]) if len(args) > 2 else 6.0
        time.sleep(w); v.refresh(2.0)
        v.save("auto.png", args[3] if len(args) > 3 else OUT)
        v.s.close()
    elif op == "paste":
        v = connect(); warm(v); v.paste(args[1], 0.7)
        time.sleep(0.3); enter(v, 2, 0.9)
        w = float(args[2]) if len(args) > 2 else 6.0
        time.sleep(w); v.refresh(2.0)
        v.save("auto.png", args[3] if len(args) > 3 else OUT)
        v.s.close()
    elif op == "key":
        v = connect()
        k = args[1].lower()
        if k in KEYS:
            v.tap(KEYS[k])
        time.sleep(0.5); v.refresh(1.2)
        v.save("auto.png", args[2] if len(args) > 2 else OUT)
        v.s.close()
    elif op == "click":
        v = connect()
        v.move(int(args[1]), int(args[2])); time.sleep(0.2)
        v.click(int(args[1]), int(args[2]))
        time.sleep(1.5); v.refresh(1.5)
        v.save("auto.png", args[3] if len(args) > 3 else OUT)
        v.s.close()
    else:
        print("unknown op", op)
