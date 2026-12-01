import hashlib, os

BXN = r"F:\电脑工具\系统镜像\Win 11\【不忘初心游戏版】Windows11_25H2_26200.9278_X64_无更新[精简版][3.41G](2026.8.30).iso"
BXN_LBA = 326
OUT = r"D:\iso_build\probe"
os.makedirs(OUT, exist_ok=True)

SIZE = 1474560

def read_lba(path, lba, n):
    with open(path, "rb") as f:
        f.seek(lba * 2048)
        return f.read(n)

def rd(p):
    with open(p, "rb") as f:
        return f.read()

img_bxn = read_lba(BXN, BXN_LBA, SIZE)
open(os.path.join(OUT, "efi_bxn.img"), "wb").write(img_bxn)

efi_official = rd(r"I:\efi\microsoft\boot\efisys.bin")
efi_noprompt = rd(r"I:\efi\microsoft\boot\efisys_noprompt.bin")

print("长度: 不忘初心=%d  官方efisys=%d  官方noprompt=%d" % (len(img_bxn), len(efi_official), len(efi_noprompt)))
print()
print("MD5:")
print("  不忘初心镜像      ", hashlib.md5(img_bxn).hexdigest())
print("  官方 efisys.bin   ", hashlib.md5(efi_official).hexdigest())
print("  官方 noprompt     ", hashlib.md5(efi_noprompt).hexdigest())
print()

def diffstat(a, b, la, lb):
    n = min(len(a), len(b))
    d = [i for i in range(n) if a[i] != b[i]]
    # 找出连续差异区间
    ranges = []
    if d:
        s = d[0]; p = d[0]
        for i in d[1:]:
            if i == p + 1:
                p = i
            else:
                ranges.append((s, p)); s = i; p = i
        ranges.append((s, p))
    print("  %s vs %s : 差异字节 %d，差异区间 %d 段" % (la, lb, len(d), len(ranges)))
    for (s, e) in ranges[:6]:
        print("       [0x%06X - 0x%06X]  长度 %d" % (s, e, e - s + 1))
    return ranges

print("=== 官方 efisys.bin  vs  官方 efisys_noprompt.bin ===")
r1 = diffstat(efi_official, efi_noprompt, "efisys", "noprompt")
print()
print("=== 不忘初心镜像  vs  官方 efisys.bin ===")
r2 = diffstat(img_bxn, efi_official, "不忘初心", "efisys")
print()
print("=== 不忘初心镜像  vs  官方 efisys_noprompt.bin ===")
r3 = diffstat(img_bxn, efi_noprompt, "不忘初心", "noprompt")
print()

# 关键判定：官方两版差异区间上，不忘初心跟谁更像
n = min(len(efi_official), len(efi_noprompt))
dn = [i for i in range(n) if efi_official[i] != efi_noprompt[i]]
if dn:
    match_o = sum(1 for i in dn if img_bxn[i] == efi_official[i])
    match_n = sum(1 for i in dn if img_bxn[i] == efi_noprompt[i])
    print("在官方两版有差异的 %d 个字节上：" % len(dn))
    print("  不忘初心 与 efisys.bin(带提示)     相同: %d (%.1f%%)" % (match_o, 100.0*match_o/len(dn)))
    print("  不忘初心 与 efisys_noprompt(无提示) 相同: %d (%.1f%%)" % (match_n, 100.0*match_n/len(dn)))
