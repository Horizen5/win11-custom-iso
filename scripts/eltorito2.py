import sys, struct

def parse(path):
    print("=" * 78)
    print("ISO:", path)
    f = open(path, "rb")
    # Boot Record Volume Descriptor 位于扇区 17
    f.seek(17 * 2048)
    brvd = f.read(2048)
    sig = brvd[7:7+23].decode("ascii", "ignore")
    print("  [扇区17] id=%r  bootSystemId=%r" % (brvd[1:6].decode('ascii','ignore'), sig))
    cat_lba = struct.unpack("<I", brvd[0x47:0x4B])[0]
    print("  Boot Catalog LBA =", cat_lba, "(字节偏移 %d)" % (cat_lba*2048))
    f.seek(cat_lba * 2048)
    cat = f.read(2048)

    def entry(off, label):
        b = cat[off:off+32]
        if len(b) < 32:
            return None
        kind = b[0]
        if kind == 0x01:
            plat = b[1]
            print("  %s: 校验入口 (0x01) platform=0x%02X (%s)" % (label, plat, "x86/BIOS" if plat==0 else ("EFI" if plat==0xEF else "?")))
            return "val"
        if kind == 0x91:
            plat = b[1]
            n = struct.unpack("<H", b[2:4])[0]
            print("  %s: 段头 (0x91) platform=0x%02X (%s) numEntries=%d" % (label, plat, "x86/BIOS" if plat==0 else ("EFI" if plat==0xEF else "?"), n))
            return ("sec", plat, n)
        if kind == 0x88 or kind == 0x00:
            bootable = "可引导" if kind == 0x88 else "不可引导"
            media = b[1]
            sysid = b[4]
            nsec = struct.unpack("<H", b[6:8])[0]
            lba = struct.unpack("<I", b[8:12])[0]
            print("  %s: 引导入口 (0x%02X %s) media=0x%02X sysid=0x%02X sectors=%d LBA=%d (偏移 %d)"
                  % (label, kind, bootable, media, sysid, nsec, lba, lba*2048))
            return ("boot", lba, nsec)
        print("  %s: 未知类型 0x%02X" % (label, kind))
        return None

    r = entry(0, "  [0x00]")
    off = 32
    idx = 1
    while off < 512:
        r = entry(off, "  [0x%02X]" % off)
        if r is None:
            break
        off += 32
        idx += 1
        if idx > 12:
            break
    f.close()

for p in sys.argv[1:]:
    try:
        parse(p)
    except Exception as e:
        print("解析失败:", p, e)
