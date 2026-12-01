import socket, struct, zlib, sys, time, os

# args: frames interval port outdir
frames = int(sys.argv[1]) if len(sys.argv) > 1 else 10
interval = float(sys.argv[2]) if len(sys.argv) > 2 else 15.0
PORT = int(sys.argv[3]) if len(sys.argv) > 3 else 5902
OUT = sys.argv[4] if len(sys.argv) > 4 else r"D:\iso_build\shots\b2vnc"
HOST = "127.0.0.1"
os.makedirs(OUT, exist_ok=True)


def save_png(path, w, h, rgb):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])
    comp = zlib.compress(bytes(raw), 9)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")

        def chunk(typ, data):
            c = struct.pack(">I", len(data)) + typ + data
            c += struct.pack(">I", zlib.crc32(typ + data) & 0xffffffff)
            f.write(c)

        chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        chunk(b"IDAT", comp)
        chunk(b"IEND", b"")


def main():
    s = socket.create_connection((HOST, PORT), timeout=10)

    def rd(n):
        buf = b""
        while len(buf) < n:
            d = s.recv(n - len(buf))
            if not d:
                raise EOFError("recv closed")
            buf += d
        return buf

    def wr(b):
        s.sendall(b)

    ver = rd(12)
    wr(ver)
    nsec = rd(1)[0]
    secs = rd(nsec)
    chosen = 1 if 1 in secs else (secs[0] if secs else 1)
    wr(bytes([chosen]))
    res = struct.unpack(">I", rd(4))[0]
    if res != 0:
        raise RuntimeError("security handshake failed: %d" % res)
    wr(bytes([1]))
    w, h = struct.unpack(">HH", rd(4))
    pf = rd(16)
    bpp, depth, be, tc = pf[0], pf[1], pf[2], pf[3]
    rmax, gmax, bmax = struct.unpack(">HHH", pf[4:10])
    rsh, gsh, bsh = pf[10], pf[11], pf[12]
    nlen = struct.unpack(">I", rd(4))[0]
    name = rd(nlen)
    print("screen %dx%d bpp=%d depth=%d be=%d rsh=%d gsh=%d bsh=%d" % (w, h, bpp, depth, be, rsh, gsh, bsh))

    wr(bytes([2]) + bytes([0]) + struct.pack(">H", 1) + struct.pack(">I", 0))

    def decode(pix):
        out = bytearray(w * h * 3)
        if bpp == 32:
            pos = 0
            for i in range(w * h):
                v = int.from_bytes(pix[pos:pos + 4], "big" if be else "little")
                pos += 4
                out[i * 3] = (v >> rsh) & 0xff
                out[i * 3 + 1] = (v >> gsh) & 0xff
                out[i * 3 + 2] = (v >> bsh) & 0xff
        elif bpp == 16:
            pos = 0
            for i in range(w * h):
                v = int.from_bytes(pix[pos:pos + 2], "big" if be else "little")
                pos += 2
                out[i * 3] = (v >> rsh) & 0xff
                out[i * 3 + 1] = (v >> gsh) & 0xff
                out[i * 3 + 2] = (v >> bsh) & 0xff
        else:
            raise RuntimeError("unsupported bpp %d" % bpp)
        return bytes(out)

    fb = bytearray(w * h * (bpp // 8))  # persistent framebuffer
    saved = 0

    def composite():
        rgb = decode(fb)
        nonlocal saved
        saved += 1
        path = os.path.join(OUT, "vnc_%02d.png" % saved)
        save_png(path, w, h, rgb)
        print("[%s] saved %s" % (time.strftime("%H:%M:%S"), path))

    for i in range(1, frames + 1):
        wr(bytes([3]) + bytes([0]) + struct.pack(">HH", 0, 0) + struct.pack(">HH", w, h))
        try:
            mtype = rd(1)[0]
        except socket.timeout:
            print("[%s] frame %d: recv timeout, saving last" % (time.strftime("%H:%M:%S"), i))
            if saved == 0:
                composite()
            break
        if mtype == 0:
            padding, nrect = struct.unpack(">BH", rd(3))
            for _ in range(nrect):
                rx, ry, rw, rh = struct.unpack(">HHHH", rd(8))
                enc = struct.unpack(">I", rd(4))[0]
                if enc == 0:
                    size = rw * rh * (bpp // 8)
                    data = rd(size)
                    rowbytes = rw * (bpp // 8)
                    for yy in range(rh):
                        src = yy * rowbytes
                        dst = ((ry + yy) * w + rx) * (bpp // 8)
                        fb[dst:dst + rowbytes] = data[src:src + rowbytes]
                elif enc == 1:
                    srcx, srcy = struct.unpack(">HH", rd(4))
                    rowbytes = rw * (bpp // 8)
                    for yy in range(rh):
                        src = ((srcy + yy) * w + srcx) * (bpp // 8)
                        dst = ((ry + yy) * w + rx) * (bpp // 8)
                        fb[dst:dst + rowbytes] = fb[src:src + rowbytes]
                else:
                    print("warn unexpected encoding %d" % enc)
                    break
            composite()
        else:
            print("[%s] frame %d: msgtype %d" % (time.strftime("%H:%M:%S"), i, mtype))
        if i < frames:
            time.sleep(interval)
    s.close()


if __name__ == "__main__":
    main()
