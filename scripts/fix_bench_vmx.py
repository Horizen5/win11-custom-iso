# -*- coding: utf-8 -*-
# Rebuild bench VM vmx based on the KNOWN-WORKING Win11_26H2_UEFI_Test.vmx template.
# Key fixes vs. broken attempt:
#   - disk on sata0:0 (NOT nvme0:0)  -> nvme caused "msg.NVME.configFailed"
#   - ethernet0.virtualDev = "e1000" -> e1000e caused "failed to register e1000e device"
#   - NO RemoteDisplay.vnc.* at all  -> VNC removed in Workstation >= 15.5
import io, os, glob

JOBS = [
    {
        "vmx": r"D:\Users\Administrator\Documents\Virtual Machines\Bench_26H2_Shunshou\Bench_26H2_Shunshou.vmx",
        "name": "Bench_26H2_Shunshou",
        "iso": r"D:\iso_build\Win11_26H2_顺手版_v4_20261004.iso",
    },
    {
        "vmx": r"D:\Users\Administrator\Documents\Virtual Machines\Bench_25H2_Buwangchuxin\Bench_25H2_Buwangchuxin.vmx",
        "name": "Bench_25H2_Buwangchuxin",
        "iso": r"F:\电脑工具\系统镜像\Win 11\【不忘初心游戏版】Windows11_25H2_26200.9278_X64_无更新[精简版][3.41G](2026.8.30).iso",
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

extendedConfigFile = "{name}.vmxf"
'''

def clean(vmx_path):
    d = os.path.dirname(vmx_path)
    removed = []
    for pat in ("*.dmp", "vmware*.log", "*.scoreboard", "*.vmem", "*.vmsd", "nvram", "*.vmxf"):
        for f in glob.glob(os.path.join(d, pat)):
            try:
                os.remove(f); removed.append(os.path.basename(f))
            except Exception:
                pass
    for f in glob.glob(os.path.join(d, "*.lck")):
        if os.path.isdir(f):
            try:
                os.rmdir(f); removed.append(os.path.basename(f) + "/")
            except Exception:
                pass
    return removed

for j in JOBS:
    if not os.path.exists(j["iso"]):
        print("ISO MISSING: " + j["iso"]); continue
    rm = clean(j["vmx"])
    if rm:
        print("cleaned: " + ", ".join(rm))
    txt = TPL.format(name=j["name"], iso=j["iso"])
    with io.open(j["vmx"], "w", encoding="utf-8", newline="\r\n") as f:
        f.write(txt)
    print("REWRITTEN: " + j["vmx"])

print("\n=== verify ===")
for j in JOBS:
    with io.open(j["vmx"], "r", encoding="utf-8") as f:
        t = f.read()
    print("  vnc present: " + str("vnc" in t.lower()))
    for line in t.splitlines():
        if any(k in line for k in ("sata0:0", "sata0:1", "ethernet0.virtualDev",
                                   "firmware", "secureBoot", "displayName", "numvcpus")):
            print("    " + line)
    print("    ISO exists: " + str(os.path.exists(j["iso"])))
    print("")
