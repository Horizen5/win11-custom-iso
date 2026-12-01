#!/usr/bin/env python3
"""Build the v5 test VM's vmx by cloning a known-good VM's vmx and
substituting only the disk / ISO / VNC port / display name.
Written UTF-8 + CRLF (VMware requires CRLF)."""
import os

SRC = r"D:\Users\Administrator\Documents\Virtual Machines\Bench_26H2_Shunshou\Bench_26H2_Shunshou.vmx"
DIR = r"D:\Users\Administrator\Documents\Virtual Machines\Win11_26H2_v5_Test"
DST = os.path.join(DIR, "Win11_26H2_v5_Test.vmx")

with open(SRC, "r", encoding="utf-8") as f:
    lines = f.read().replace("\r\n", "\n").split("\n")

out = []
drop_keys = ("uuid.bios", "uuid.location", "vm.genid", "vm.genidX",
             "vmotion.", "ethernet0.generatedAddress", "ethernet0.generatedAddressOffset",
             "sata0:0.redo", "checkpoint.vmState", "vm.lastPowerRequestTimestamp",
             "guestInfo.detailed.data", "numa.autosize.cookie", "vmxstats.filename",
             "extendedConfigFile", "monitor.phys_bits_used", "cleanShutdown",
             "softPowerOff", "gui.", "usb.pciSlotNumber", "ethernet0.pciSlotNumber",
             "ehci.pciSlotNumber", "sata0.pciSlotNumber", "tools.capability.",
             "svga.guestBackedPrimaryAware", "nvram", "uuid.action")

for ln in lines:
    s = ln.strip()
    if not s or s.startswith("#"):
        if s:
            out.append(ln)
        continue
    if s.startswith(".encoding"):
        continue
    key = s.split("=")[0].strip()
    if any(key.startswith(k) for k in drop_keys):
        continue
    out.append(ln)

txt = "\n".join(out)

# targeted substitutions
txt = txt.replace(
    'displayName = "Bench_26H2_Shunshou [26H2顺手版 安装10.6min]"',
    'displayName = "Win11_26H2_v5_Test [26H2顺手版v5 Defender删+30服务禁用]"')
txt = txt.replace('sata0:0.fileName = "Bench_26H2_Shunshou.vmdk"',
                  'sata0:0.fileName = "Win11_26H2_v5_Test.vmdk"')
txt = txt.replace(
    'sata0:1.fileName = "C:\\Program Files\\VMware\\VMware Workstation\\windows.iso"',
    'sata0:1.fileName = "D:\\iso_build\\Win11_26H2_顺手版_v5_20261005.iso"')
txt = txt.replace('RemoteDisplay.vnc.port = "5901"', 'RemoteDisplay.vnc.port = "5903"')
txt = txt.replace('vmxstats.filename = "Bench_26H2_Shunshou.scoreboard"',
                  'vmxstats.filename = "Win11_26H2_v5_Test.scoreboard"')
txt = txt.replace('extendedConfigFile = "Bench_26H2_Shunshou.vmxf"',
                  'extendedConfigFile = "Win11_26H2_v5_Test.vmxf"')

# ensure the ISO actually starts connected
if 'sata0:1.startConnected' not in txt:
    txt = txt.replace('sata0:1.fileName = "D:\\iso_build\\Win11_26H2_顺手版_v5_20261005.iso"',
                      'sata0:1.fileName = "D:\\iso_build\\Win11_26H2_顺手版_v5_20261005.iso"\r\nsata0:1.startConnected = "TRUE"')

txt = txt.replace("\n", "\r\n").rstrip("\r\n") + "\r\n"
txt = '.encoding = "UTF-8"\r\n' + txt

with open(DST, "w", encoding="utf-8", newline="") as f:
    f.write(txt)

print("WROTE", DST, len(txt), "bytes")
print("---- content ----")
print(txt)
