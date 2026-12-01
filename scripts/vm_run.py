"""高效 VNC 命令执行器：一次运行完成多条命令（用剪贴板粘贴，避免逐字映射问题）。
用法: python vm_run.py <port> <outdir> <cmdfile> [wait_sec] [--ascii]
cmdfile: 每行一条命令；空行/以#开头忽略。
"""
import sys, time, os
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

PORT = int(sys.argv[1]); OUT = sys.argv[2]; CMDFILE = sys.argv[3]
WAIT = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
USE_ASCII = '--ascii' in sys.argv
os.makedirs(OUT, exist_ok=True)

v = Vnc(PORT)
print("screen %dx%d bpp=%d" % (v.w, v.h, v.bpp))
v.refresh(1.0)

# clear any pending input line
v.tap(0xFF1B); time.sleep(0.3)

cmds = [l for l in open(CMDFILE, encoding='utf-8').read().split('\n') if l.strip() and not l.strip().startswith('#')]
print("commands:", len(cmds))

for i, c in enumerate(cmds):
    if USE_ASCII:
        v.type_ascii(c); time.sleep(0.3); v.tap(0xFF0D)
    else:
        v.paste_enter(c, settle=0.5)
    print("  [%d/%d] %s" % (i+1, len(cmds), c[:80]))
    time.sleep(WAIT)

v.refresh(3)
v.save("result.png", OUT)
print("saved result.png")
