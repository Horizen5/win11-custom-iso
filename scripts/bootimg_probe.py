import sys, hashlib, os

# 从 ISO 的指定 LBA 读出字节并算 MD5 / 判型
def probe(path, lba, nbytes, label):
    with open(path, "rb") as f:
        f.seek(lba * 2048)
        b = f.read(nbytes)
    md5 = hashlib.md5(b).hexdigest()
    head = b[:16].hex(" ")
    ascii_head = "".join(chr(c) if 32 <= c < 127 else "." for c in b[:32])
    print("  %-28s LBA=%-7d 读%8d字节" % (label, lba, len(b)))
    print("        MD5 = %s" % md5)
    print("        头16字节 = %s" % head)
    print("        ASCII    = %r" % ascii_head)
    return md5

targets = {
    "不忘初心25H2_9278": (r"F:\电脑工具\系统镜像\Win 11\【不忘初心游戏版】Windows11_25H2_26200.9278_X64_无更新[精简版][3.41G](2026.8.30).iso", 324, 326),
    "不忘初心25H2_8246": (r"F:\电脑工具\系统镜像\Win 11\【不忘初心游戏版】Windows11_25H2_26200.8246_X64_无更新[精简版][3.33G](2026.4.18).iso", 293, 295),
    "官方26H2_26300":    (r"D:\ISO\Windows11_26H2_zh-cn_26300.9457.iso", 553, 555),
}

for name, (p, lba_bios, lba_efi) in targets.items():
    print("=" * 78)
    print("ISO:", name, "->", os.path.basename(p))
    try:
        probe(p, lba_bios, 16384, "BIOS 引导镜像")
        print()
        probe(p, lba_efi, 1024 * 1024, "UEFI 引导镜像(前1MB)")
    except Exception as e:
        print("  读取失败:", e)
