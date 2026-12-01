"""Build a genuinely transparent 24x24 AND 32x32 ICO (multi-image).

An .ico file = ICONDIR + N * ICONDIRENTRY + N * (BITMAPINFOHEADER + XOR + AND).

For a fully transparent 32bpp image:
  - BITMAPINFOHEADER: biHeight = h*2 (XOR+AND), biBitCount = 32,
    biCompression = BI_RGB(0), biSizeImage = w*h*4
  - XOR bitmap: BGRA top-down... actually for ICO the pixels are stored
    BOTTOM-UP, and alpha byte = 0 for fully transparent.
  - AND mask: 1 bpp, rows padded to 4 bytes, all bits = 1 (transparent).
"""
import struct
import os

def make_ico(sizes, out_path):
    images = []
    for (w, h) in sizes:
        # --- XOR bitmap: w*h*4 bytes BGRA, bottom-up, all zero (alpha=0) ---
        xor = b"\x00" * (w * h * 4)

        # --- AND mask: 1bpp, rows padded to 4 bytes, set to 1 = transparent ---
        row_bytes = ((w + 31) // 32) * 4
        and_mask = b"\xff" * (row_bytes * h)

        # --- BITMAPINFOHEADER ---
        bih = struct.pack(
            "<IiiHHIIiiII",
            40,          # biSize
            w,           # biWidth
            h * 2,       # biHeight (XOR + AND)
            1,           # biPlanes
            32,          # biBitCount
            0,           # biCompression = BI_RGB
            len(xor),    # biSizeImage
            0, 0, 0, 0,
        )
        data = bih + xor + and_mask

        # --- ICONDIRENTRY ---
        entry = struct.pack(
            "<BBBBHHII",
            0 if w >= 256 else w,   # width  (0 means 256)
            0 if h >= 256 else h,   # height
            0,                      # colorCount
            0,                      # reserved
            1,                      # planes
            32,                     # bitCount
            len(data),              # bytesInRes
            0,                      # imageOffset (fixed later)
        )
        images.append((entry, data))

    # --- ICONDIR ---
    header = struct.pack("<HHH", 0, 1, len(images))  # reserved, type=1(icon), count
    offset = 6 + 16 * len(images)

    entries = b""
    blobs = b""
    for entry, data in images:
        e = bytearray(entry)
        struct.pack_into("<I", e, 12, offset)  # imageOffset
        entries += bytes(e)
        blobs += data
        offset += len(data)

    with open(out_path, "wb") as f:
        f.write(header + entries + blobs)

    return os.path.getsize(out_path)


if __name__ == "__main__":
    out = r"D:\iso_build\blank.ico"
    size = make_ico([(24, 24), (32, 32), (48, 48), (256, 256)], out)
    print("wrote", out, size, "bytes")

    # verify
    with open(out, "rb") as f:
        d = f.read()
    res, typ, cnt = struct.unpack_from("<HHH", d, 0)
    print("ICONDIR reserved=%d type=%d count=%d" % (res, typ, cnt))
    for i in range(cnt):
        (w, h, cc, r, pl, bc, br, off) = struct.unpack_from("<BBBBHHII", d, 6 + 16 * i)
        print("  #%d %dx%d bpp=%d bytes=%d off=%d valid=%s"
              % (i, w or 256, h or 256, bc, br, off, off + br <= len(d)))
