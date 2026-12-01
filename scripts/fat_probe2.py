import struct, hashlib, os, re

OUT = r"D:\iso_build\probe"
os.makedirs(OUT, exist_ok=True)


def extract(bxn_iso, lba, n):
    with open(bxn_iso, "rb") as f:
        f.seek(lba * 2048)
        return f.read(n)


class Fat:
    def __init__(self, blob):
        self.d = blob
        self.bps = struct.unpack("<H", blob[0x0B:0x0D])[0]
        self.spc = blob[0x0D]
        self.res = struct.unpack("<H", blob[0x0E:0x10])[0]
        self.nfat = blob[0x10]
        self.rootEnt = struct.unpack("<H", blob[0x11:0x13])[0]
        self.fatSz = struct.unpack("<H", blob[0x16:0x18])[0]
        self.rootStart = (self.res + self.nfat * self.fatSz) * self.bps
        rds = ((self.rootEnt * 32) + (self.bps - 1)) // self.bps
        self.dataStart = (self.res + self.nfat * self.fatSz + rds) * self.bps

    def info(self):
        return ("每扇区%d 每簇%d扇区 保留%d FAT数%d 根目录项%d FAT大小%d扇区"
                % (self.bps, self.spc, self.res, self.nfat, self.rootEnt, self.fatSz))

    def chain(self, first):
        out, c, seen = [], first, set()
        while 2 <= c < 0xFF8 and c not in seen and len(out) < 4096:
            seen.add(c); out.append(c)
            off = self.res * self.bps + (c * 3) // 2
            if off + 2 > len(self.d): break
            v = struct.unpack("<H", self.d[off:off+2])[0]
            c = (v >> 4) if (c % 2) else (v & 0x0FFF)
        return out

    def read(self, e):
        size = struct.unpack("<I", e[28:32])[0]
        if size > 4 * 1024 * 1024:
            return b""
        b = bytearray()
        for c in self.chain(struct.unpack("<H", e[26:28])[0]):
            o = self.dataStart + (c - 2) * self.spc * self.bps
            if o >= len(self.d): break
            b += self.d[o:o + self.spc * self.bps]
        return bytes(b[:size])

    def walk(self, off, n, path="", acc=None, depth=0):
        if acc is None: acc = []
        for i in range(n):
            e = self.d[off + i*32: off + i*32 + 32]
            if len(e) < 32 or e[0] == 0x00: continue
            if e[0] == 0xE5 or e[11] == 0x0F: continue
            nm = e[0:8].decode("latin1", "ignore").strip()
            ex = e[8:11].decode("latin1", "ignore").strip()
            fn = nm + ("." + ex if ex else "")
            fn = re.sub(r"[^\x20-\x7e]", "", fn)
            if not fn: continue
            if e[11] & 0x10:
                if fn in (".", ".."): continue
                cl = struct.unpack("<H", e[26:28])[0]
                if depth < 4 and cl >= 2:
                    self.walk(self.dataStart + (cl-2)*self.spc*self.bps, 512, path + "/" + fn, acc, depth+1)
            else:
                blob = self.read(e)
                acc.append((path + "/" + fn, len(blob), hashlib.md5(blob).hexdigest(), blob))
        return acc


BXN = r"F:\电脑工具\系统镜像\Win 11\【不忘初心游戏版】Windows11_25H2_26200.9278_X64_无更新[精简版][3.41G](2026.8.30).iso"
TOT = 5760 * 512  # FAT BPB 声明的总字节

print("=" * 78)
print("### 不忘初心自制 EFI 引导盘（完整 %d 字节 = %.2f MB）" % (TOT, TOT/1048576))
blob = extract(BXN, 326, TOT)
open(os.path.join(OUT, "efi_bxn_full.img"), "wb").write(blob)
print("  盘整体 MD5 =", hashlib.md5(blob).hexdigest())
f = Fat(blob)
print("  FAT 参数:", f.info())
for name, size, md5, data in f.walk(f.rootStart, f.rootEnt):
    print("    %-34s %10d  %s" % (name, size, md5))
    safe = re.sub(r"[^A-Za-z0-9_.]", "_", name.strip("/").replace("/", "_"))
    open(os.path.join(OUT, "bxn_" + safe), "wb").write(data)

print()
print("=" * 78)
print("### 微软官方 efisys.bin / efisys_noprompt.bin")
for fn in ["efisys.bin", "efisys_noprompt.bin"]:
    p = "I:\\efi\\microsoft\\boot\\" + fn
    if not os.path.exists(p):
        print("  未找到", p); continue
    b = open(p, "rb").read()
    print("  --- %s  整体MD5=%s  size=%d" % (fn, hashlib.md5(b).hexdigest(), len(b)))
    fo = Fat(b)
    print("      FAT 参数:", fo.info())
    for name, size, md5, data in fo.walk(fo.rootStart, fo.rootEnt):
        print("      %-30s %10d  %s" % (name, size, md5))
        safe = re.sub(r"[^A-Za-z0-9_.]", "_", fn + "_" + name.strip("/").replace("/", "_"))
        open(os.path.join(OUT, safe), "wb").write(data)

print()
print("=" * 78)
print("### 『按任意键』提示串检索")
for tag, p in [("不忘初心 BOOTX64.EFI", os.path.join(OUT, "bxn_EFI_BOOT_BOOTX64.EFI")),
               ("官方 cdboot.efi", r"I:\efi\microsoft\boot\cdboot.efi"),
               ("官方 cdboot_noprompt.efi", r"I:\efi\microsoft\boot\cdboot_noprompt.efi")]:
    if not os.path.exists(p):
        print("  %-26s (缺文件)" % tag); continue
    b = open(p, "rb").read()
    hits = []
    for pat in [b"Press any key", b"any key to boot", b"boot from CD or DVD", b"CD or DVD"]:
        if pat in b:
            hits.append(pat.decode())
    # UTF-16 也查一遍
    for pat in [b"P\x00r\x00e\x00s\x00s\x00 \x00a\x00n\x00y\x00"]:
        if pat in b:
            hits.append("Press any(UTF16)")
    print("  %-26s size=%-9d 命中: %s" % (tag, len(b), hits if hits else "无 → 无提示"))
