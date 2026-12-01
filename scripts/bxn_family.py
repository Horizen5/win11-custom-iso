import hashlib, os, struct, glob

F = r"F:\电脑工具\系统镜像\Win 11"

def eltorito_entries(path):
    """返回 (bios_entry, efi_entry)，每个是 (lba, sectors)"""
    with open(path, "rb") as f:
        f.seek(17 * 2048)
        brvd = f.read(2048)
        if brvd[1:6] != b"CD001" or b"EL TORITO" not in brvd[:64]:
            return None
        cat_lba = struct.unpack("<I", brvd[0x47:0x4B])[0]
        f.seek(cat_lba * 2048)
        cat = f.read(512)
    bios = efi = None
    off = 32
    while off < 512:
        b = cat[off:off+32]
        if len(b) < 32: break
        k = b[0]
        if k == 0x91:
            plat = b[1]
            n = struct.unpack("<H", b[2:4])[0]
            for j in range(n):
                e = cat[off+32*(j+1):off+32*(j+2)]
                if len(e) >= 32 and e[0] == 0x88:
                    lba = struct.unpack("<I", e[8:12])[0]
                    sec = struct.unpack("<H", e[6:8])[0]
                    if plat == 0xEF: efi = (lba, sec)
            off += 32 * (n + 1)
            continue
        if k == 0x88:
            lba = struct.unpack("<I", b[8:12])[0]
            sec = struct.unpack("<H", b[6:8])[0]
            if bios is None: bios = (lba, sec)
        off += 32
    return bios, efi

def md5_at(path, lba, n):
    with open(path, "rb") as f:
        f.seek(lba * 2048)
        return hashlib.md5(f.read(n)).hexdigest()

isos = sorted(glob.glob(os.path.join(F, "【不忘初心*.iso")))
print("找到 %d 个不忘初心 ISO\n" % len(isos))

ref_etfs = "d4befebf3cef129ac087422b9e912788"
bios_md5s, efi_md5s = {}, {}

print("%-58s %-10s %-10s %-12s %-12s" % ("ISO", "BIOS_LBA", "UEFI_LBA", "BIOS指纹", "UEFI指纹"))
print("-" * 112)
for p in isos:
    name = os.path.basename(p)
    try:
        be, ee = eltorito_entries(p)
        bm = md5_at(p, be[0], 4096) if be else "-"
        em = md5_at(p, ee[0], 1474560) if ee else "-"
        print("%-58s %-10s %-10s %-12s %-12s" % (name[:58], be[0] if be else "-", ee[0] if ee else "-", bm[:10], em[:10]))
        bios_md5s.setdefault(bm, []).append(name)
        efi_md5s.setdefault(em, []).append(name)
    except Exception as e:
        print("%-58s 解析失败 %s" % (name[:58], e))

print()
print("### BIOS 引导码指纹分组")
for m, ns in bios_md5s.items():
    tag = "== 微软原版 etfsboot.com" if m == ref_etfs else "** 非原版 **"
    print("  %s  %s  (%d 个)" % (m, tag, len(ns)))
    for n in ns: print("       -", n[:70])

print()
print("### UEFI 引导镜像指纹分组")
for m, ns in efi_md5s.items():
    print("  %s  (%d 个)" % (m, len(ns)))
    for n in ns: print("       -", n[:70])
