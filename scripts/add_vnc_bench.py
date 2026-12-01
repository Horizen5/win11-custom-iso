# -*- coding: utf-8 -*-
# Re-add VNC to bench VMs. VNC works fine on this host (proven by Win11_26H2_UEFI_Test
# which has RemoteDisplay.vnc.enabled=TRUE port 5903 and produced many screenshots).
# The earlier crash was caused by nvme0:0 + e1000e, NOT by VNC -- that was a misdiagnosis.
import io, os, glob

JOBS = [
    {
        "vmx": r"D:\Users\Administrator\Documents\Virtual Machines\Bench_26H2_Shunshou\Bench_26H2_Shunshou.vmx",
        "name": "Bench_26H2_Shunshou",
        "iso": r"D:\iso_build\Win11_26H2_顺手版_v4_20261004.iso",
        "vnc": "5901",
    },
    {
        "vmx": r"D:\Users\Administrator\Documents\Virtual Machines\Bench_25H2_Buwangchuxin\Bench_25H2_Buwangchuxin.vmx",
        "name": "Bench_25H2_Buwangchuxin",
        "iso": r"F:\电脑工具\系统镜像\Win 11\【不忘初心游戏版】Windows11_25H2_26200.9278_X64_无更新[精简版][3.41G](2026.8.30).iso",
        "vnc": "5902",
    },
]

TPL = '''.encoding = "UTF-8"
config.version = "8"
virtualHW.version = "20"
displayName = "{name}"
guestOS = "windows10-64"
memsize = "4096"
numvcpus = "2"
cpuid.coresPerSocket = "2"
firmware = "efi"
uefi.secureBoot.enabled = "FALSE"

sata0.present = "TRUE"
sata0:0.present = "TRUE"
sata0:0.deviceType = "disk"
sata0:0.fileName = "{name}.vmdk"
sata0:0.mode = "persistent"
sata0:1.present = "TRUE"
sata0:1.deviceType = "cdrom-image"
sata0:1.fileName = "{iso}"
sata0:1.startConnected = "TRUE"

ethernet0.present = "TRUE"
ethernet0.connectionType = "nat"
ethernet0.virtualDev = "e1000"
ethernet0.addressType = "generated"
ethernet0.startConnected = "TRUE"

sound.present = "FALSE"
usb.present = "TRUE"
ehci.present = "TRUE"
tools.syncTime = "FALSE"
floppy0.present = "FALSE"

RemoteDisplay.vnc.enabled = "TRUE"
RemoteDisplay.vnc.port = "{vnc}"

extendedConfigFile = "{name}.vmxf"
'''

for j in JOBS:
    if not os.path.exists(j["iso"]):
        print("ISO MISSING: " + j["iso"]); continue
    txt = TPL.format(name=j["name"], iso=j["iso"], vnc=j["vnc"])
    with io.open(j["vmx"], "w", encoding="utf-8", newline="\r\n") as f:
        f.write(txt)
    print("REWRITTEN (VNC " + j["vnc"] + "): " + j["vmx"])

print("\n=== verify ===")
for j in JOBS:
    with io.open(j["vmx"], "r", encoding="utf-8") as f:
        t = f.read()
    for line in t.splitlines():
        if any(k in line for k in ("vnc", "sata0:0.deviceType", "sata0:1.fileName",
                                   "ethernet0.virtualDev", "firmware", "displayName")):
            print("  " + line)
    print("  ISO ok: " + str(os.path.exists(j["iso"])))
    print("")
