import sys, time
sys.path.insert(0, r'D:\iso_build\scripts')
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

PORT = 5901
def send(cmd, wait=4.0, shotname='auto.png'):
    v = Vnc(PORT); v.refresh(1.0)
    v.tap(0xFF1B); time.sleep(0.35)
    for ch in cmd:
        o = ord(ch)
        if not (0x20 <= o <= 0x7e):
            continue
        sh = ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' or ch in '!@#$%^&*()_+{}|:"<>?~'
        if sh:
            v.key(0xFFE1, True); time.sleep(0.03)
            v.key(o, True); time.sleep(0.05); v.key(o, False)
            v.key(0xFFE1, False)
        else:
            v.key(o, True); time.sleep(0.05); v.key(o, False)
        time.sleep(0.05)
    time.sleep(0.6)
    v.key(0xFF0D, True); time.sleep(0.2); v.key(0xFF0D, False)
    time.sleep(wait)
    v.refresh(2.0)
    v.save(shotname, r'D:\iso_build\shots\vnc2')
    v.s.close()
    print('SENT:', cmd)

if __name__ == '__main__':
    cmd = sys.argv[1]
    wait = float(sys.argv[2]) if len(sys.argv) > 2 else 4.0
    name = sys.argv[3] if len(sys.argv) > 3 else 'auto.png'
    send(cmd, wait, name)
