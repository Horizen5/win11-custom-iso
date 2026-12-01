import hashlib, os

def md5_at(path, lba, n):
    with open(path, "rb") as f:
        f.seek(lba * 2048)
        return hashlib.md5(f.read(n)).hexdigest()

def md5_file(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

print("### 精确长度读取（BIOS 4096 字节 / UEFI 1474560 字节）")
cases = [
    ("不忘初心 25H2-9278", r"F:\电脑工具\系统镜像\Win 11\【不忘初心游戏版】Windows11_25H2_26200.9278_X64_无更新[精简版][3.41G](2026.8.30).iso", 324, 326),
    ("官方 26H2-26300   ", r"D:\ISO\Windows11_26H2_zh-cn_26300.9457.iso", 553, 555),
]
res = {}
for name, p, lb, le in cases:
    b = md5_at(p, lb, 4096)
    e = md5_at(p, le, 1474560)
    res[name.strip()] = (b, e)
    print("  %s  BIOS(4096)=%s" % (name, b))
    print("  %s  UEFI(1.44M)=%s" % (" " * len(name), e))

print()
print("### 官方 26H2 ISO 内文件的真实指纹（作为基准）")
base = r"I:\efi\microsoft\boot"
for fn in ["efisys.bin", "efisys_noprompt.bin", "cdboot.efi", "cdboot_noprompt.efi"]:
    fp = os.path.join(base, fn)
    if os.path.exists(fp):
        print("  %-24s %-34s size=%d" % (fn, md5_file(fp), os.path.getsize(fp)))
    else:
        print("  %-24s (未找到 / 盘符可能已变)" % fn)
bt = r"I:\boot\etfsboot.com"
if os.path.exists(bt):
    print("  %-24s %-34s size=%d" % ("boot/etfsboot.com", md5_file(bt), os.path.getsize(bt)))

print()
print("### 结论判定")
bi = res.get("不忘初心 25H2-9278")
if bi:
    print("  不忘初心 UEFI 镜像 == 官方 efisys.bin ? ", bi[1] == "9bccdd18ac52284b6df253e3c0e04cc9")
