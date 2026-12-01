"""VM 批量命令执行器：一次运行，把一批 PowerShell 命令送进 VM 并抓全部结果。
用法: python vm_batch.py <port> <outdir> <cmdfile>
cmdfile 每行一条命令。脚本会：清行 -> 逐条输入 -> 每条后回车 -> 抓最终一屏。
"""
import sys, time, os
sys.path.insert(0, r"D:\iso_build\scripts")
sys.stdout.reconfigure(encoding='utf-8')
from vnc_drive import Vnc

if len(sys.argv) < 4:
    print("usage: vm_batch.py <port> <outdir> <cmdfile>"); sys.exit(1)
PORT, OUT, CMDFILE = int(sys.argv[1]), sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)

v = Vnc(PORT)
print("screen %dx%d bpp=%d" % (v.w, v.h, v.bpp))
v.refresh(1.5)

# clear current input line: Esc then Ctrl+C
v.tap(0xFF1B); time.sleep(0.2)

cmds = [l for l in open(CMDFILE, encoding='utf-8').read().split('\n') if l.strip() and not l.startswith('#')]
print("commands:", len(cmds))

# We type all commands separated by Enter, with result dumped to a file at the end.
# Better: send each command, let it run, and at the end `type` the log.
for i, c in enumerate(cmds):
    v.type_ascii(c)
    time.sleep(0.25)
    v.tap(0xFF0D)
    time.sleep(0.8)
    print("sent %d/%d: %s" % (i+1, len(cmds), c[:70]))

time.sleep(2)
v.refresh(3)
v.save("batch_result.png", OUT)
print("saved batch_result.png")
