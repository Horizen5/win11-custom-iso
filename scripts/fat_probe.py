import struct, hashlib, os

IMG = r"D:\iso_build\probe\efi_bxn.img"
data = open(IMG, "rb").read()

bps = struct.unpack("<H", data[0x0B:0x0D])[0]
spc = data[0x0D]
res = struct.unpack("<H", data[0x0E:0x10])[0]
nfat = data[0x10]
rootEnt = struct.unpack("<H", data[0x11:0x13])[0]
tot16 = struct.unpack("<H", data[0x13:0x15])[0]
fatSz = struct.unpack("<H", data[0x16:0x18])[0]

print("=== 自制 EFI 引导盘 FAT 参数 (vs 微软原版) ===")
print("  每扇区字节: %d   每簇扇区: %d   保留扇区: %d   FAT数: %d" % (bps, spc, res, nfat))
print("  根目录项: %d   总扇区(16): %d   FAT大小: %d 扇区" % (rootEnt, tot16, fatSz))
print("  ※ 微软原版 efisys.bin 为 每簇扇区=1；本盘=%d" % spc)
print()

rootStart = (res + nfat * fatSz) * bps
rootDirSectors = ((rootEnt * 32) + (bps - 1)) // bps
dataStart = (res + nfat * fatSz + rootDirSectors) * bps
print("  根目录起始偏移: 0x%X   数据区起始偏移: 0x%X" % (rootStart, dataStart))
print()


def clusters_of(entry):
    """返回文件占用的簇链"""
    first = struct.unpack("<H", entry[26:28])[0]
    chain = []
    c = first
    fat_off = res * bps
    seen = set()
    while 2 <= c < 0xFF8 and c not in seen and len(chain) < 5000:
        seen.add(c)
        chain.append(c)
        off = fat_off + (c * 3) // 2
        v = struct.unpack("<H", data[off:off+2])[0]
        if c % 2:
            c = v >> 4
        else:
            c = v & 0x0FFF
    return chain


def read_file(entry):
    size = struct.unpack("<I", entry[28:32])[0]
    chain = clusters_of(entry)
    out = bytearray()
    for c in chain:
        off = dataStart + (c - 2) * spc * bps
        out += data[off:off + spc * bps]
    return bytes(out[:size])


def parse_dir(base_off, entries, path=""):
    for i in range(entries):
        e = data[base_off + i*32: base_off + i*32 + 32]
        if len(e) < 32 or e[0] == 0x00:
            continue
        if e[0] == 0xE5:
            continue
        attr = e[11]
        if attr == 0x0F:
            continue
        name = e[0:8].decode("latin1", "ignore").strip()
        ext = e[8:11].decode("latin1", "ignore").strip()
        full = name + ("." + ext if ext else "")
        if attr & 0x10:
            if full in (".", ".."):
                continue
            cl = struct.unpack("<H", e[26:28])[0]
            fo = dataStart + (cl - 2) * spc * bps
            print("%-28s <DIR>" % (path + "/" + full))
            parse_dir(fo, 512, path + "/" + full)
        else:
            blob = read_file(e)
            print("%-28s %10d 字节  MD5=%s" % (path + "/" + full, len(blob), hashlib.md5(blob).hexdigest()))
            open(os.path.join(r"D:\iso_build\probe", full.replace(".", "_") + ".bin"), "wb").write(blob)


print("=== 自制 EFI 引导盘 内容清单 ===")
parse_dir(rootStart, rootEnt)
