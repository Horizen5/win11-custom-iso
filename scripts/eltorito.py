import sys, struct

def parse(path):
    print("="*70)
    print("ISO:", path)
    try:
        with open(path, "rb") as f:
            data = f.read()
    except Exception as e:
        print("  打开失败:", e)
        return

    base = 16 * 2048
    bootrec = None
    for i in range(64):
        off = base + i * 2048
        if data[off+1:off+6] != b"CD001":
            break
        if data[off] == 0:
            bootrec = off
            break
    if bootrec is None:
        print("  未找到 Boot Record Volume Descriptor")
        return

    cat_lba = struct.unpack("<I", data[bootrec+0x47:bootrec+0x4b])[0]
    print("  Boot catalog LBA = %d (offset 0x%X)" % (cat_lba, cat_lba*2048))
    coff = cat_lba * 2048
    val = data[coff:coff+32]
    print("  校验入口: id=0x%02X platform=0x%02X" % (val[0], val[1]))

    idx = coff + 32
    for _ in range(16):
        e = data[idx:idx+32]
        if len(e) < 32:
            break
        bi = e[0]
        if bi == 0x00:
            print("  [目录结束]")
            break
        if bi in (0x90, 0x91):
            platform = e[1]
            n = struct.unpack("<H", e[2:4])[0]
            pname = {0x00: "BIOS/x86", 0x01: "PPC", 0x02: "Mac", 0xEF: "UEFI"}.get(platform, "?")
            print("  段头: id=0x%02X platform=0x%02X(%s) entries=%d" % (bi, platform, pname, n))
        elif bi in (0x87, 0x88):
            media = e[1]
            secs = struct.unpack("<H", e[6:8])[0]
            lba = struct.unpack("<I", e[8:12])[0]
            mname = {0: "no-emul", 1: "1.2M", 2: "1.44M", 3: "2.88M", 4: "HDD"}.get(media, "?")
            print("  引导入口: bootable=0x%02X media=%s LBA=%d 扇区数=%d" % (bi, mname, lba, secs))
        else:
            print("  未知项 byte=0x%02X" % bi)
        idx += 32

files = [
    r"F:\电脑工具\系统镜像\Win 11\【不忘初心游戏版】Windows11_25H2_26200.9278_X64_无更新[精简版][3.41G](2026.8.30).iso",
    r"D:\ISO\Windows11_26H2_zh-cn_26300.9457.iso",
    r"D:\iso_build\Win11_custom.iso",
]
for f in files:
    parse(f)
