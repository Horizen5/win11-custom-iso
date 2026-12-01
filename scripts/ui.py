import sys, time
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding="utf-8")
from vnc_drive import Vnc

def warm_click(v):
    v.move(400, 240); time.sleep(0.3)
    v.move(401, 241); time.sleep(0.2)
    v.click(400, 240); time.sleep(0.6)

def run_dialog(v, text, wait=6.0):
    """Win+R -> type text -> enter"""
    warm_click(v)
    v.key(0xFFEB, True); time.sleep(0.08)
    v.key(ord('r'), True); time.sleep(0.08); v.key(ord('r'), False)
    v.key(0xFFEB, False); time.sleep(2.0)
    for ch in text:
        o = ord(ch)
        sh = ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' or ch in '!@#$%^&*()_+{}|:"<>?~'
        if sh:
            v.key(0xFFE1, True); time.sleep(0.03); v.key(o, True); time.sleep(0.05); v.key(o, False); v.key(0xFFE1, False)
        else:
            v.key(o, True); time.sleep(0.05); v.key(o, False)
        time.sleep(0.05)
    time.sleep(0.6)
    v.key(0xFF0D, True); time.sleep(0.2); v.key(0xFF0D, False)
    time.sleep(wait)
    v.refresh(2.0)

if __name__ == "__main__":
    op = sys.argv[1]
    v = Vnc(5901); v.refresh(1.2)
    if op == "ps":
        run_dialog(v, "p" + "owershell", 7.0)
        v.save("ps_open.png", r"D:\iso_build\shots\vnc2")
    elif op == "run":
        run_dialog(v, sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 6.0)
        v.save(sys.argv[4] if len(sys.argv) > 4 else "rundlg.png", r"D:\iso_build\shots\vnc2")
    elif op == "shot":
        v.refresh(2.0)
        v.save(sys.argv[2] if len(sys.argv) > 2 else "shot.png", r"D:\iso_build\shots\vnc2")
    v.s.close(); print("done", op)
