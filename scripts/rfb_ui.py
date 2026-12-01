import socket, struct, zlib, sys, time, os

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5903
OUT = sys.argv[2] if len(sys.argv) > 2 else r"D:\iso_build\shots\ub"
SCRIPT = sys.argv[3] if len(sys.argv) > 3 else "s"
HOST = "127.0.0.1"
os.makedirs(OUT, exist_ok=True)


def save_png(path, w, h, rgb):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])
    comp = zlib.compress(bytes(raw), 6)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")

        def chunk(typ, data):
            c = struct.pack(">I", len(data)) + typ + data
            c += struct.pack(">I", zlib.crc32(typ + data) & 0xffffffff)
            f.write(c)

        chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        chunk(b"IDAT", comp)
        chunk(b"IEND", b"")


class VNC:
    def __init__(self, host, port):
        self.s = socket.create_connection((host, port), timeout=20)
        self.s.settimeout(20)
        ver = self.rd(12)
        self.wr(ver)
        nsec = self.rd(1)[0]
        secs = self.rd(nsec)
        chosen = 1 if 1 in secs else (secs[0] if secs else 1)
        self.wr(bytes([chosen]))
        res = struct.unpack(">I", self.rd(4))[0]
        if res != 0:
            raise RuntimeError("auth failed %d" % res)
        self.wr(bytes([1]))
        w, h = struct.unpack(">HH", self.rd(4))
        pf = self.rd(16)
        self.bpp = pf[0]
        self.be = pf[2]
        self.rsh, self.gsh, self.bsh = pf[10], pf[11], pf[12]
        nlen = struct.unpack(">I", self.rd(4))[0]
        self.rd(nlen)
        self.w, self.h = w, h
        self.wr(bytes([2]) + bytes([0]) + struct.pack(">H", 1) + struct.pack(">I", 0))
        self.fb = bytearray(w * h * (self.bpp // 8))
        self.n = 0
        self.shift = {'!': '1', '@': '2', '#': '3', '$': '4', '%': '5', '^': '6',
                      '&': '7', '*': '8', '(': '9', ')': '0', '_': '-', '+': '=',
                      '{': '[', '}': ']', '|': '\\', ':': ';', '"': "'", '<': ',',
                      '>': '.', '?': '/', '~': '`'}

    def rd(self, n):
        buf = b""
        while len(buf) < n:
            d = self.s.recv(n - len(buf))
            if not d:
                raise EOFError("closed")
            buf += d
        return buf

    def wr(self, b):
        self.s.sendall(b)

    def decode(self):
        w, h, bpp, be = self.w, self.h, self.bpp, self.be
        px = self.fb
        out = bytearray(w * h * 3)
        step = bpp // 8
        for i in range(w * h):
            v = int.from_bytes(px[i * step:(i + 1) * step], "big" if be else "little")
            out[i * 3] = (v >> self.rsh) & 0xff
            out[i * 3 + 1] = (v >> self.gsh) & 0xff
            out[i * 3 + 2] = (v >> self.bsh) & 0xff
        return bytes(out)

    def grab(self):
        last = None
        for _try in range(4):
            try:
                return self._grab()
            except (socket.timeout, TimeoutError, EOFError) as e:
                last = e
                print("  grab retry %d (%s)" % (_try + 1, e))
                time.sleep(1.0)
        raise last

    def _grab(self):
        w, h, bpp = self.w, self.h, self.bpp
        self.wr(bytes([3]) + bytes([0]) + struct.pack(">HH", 0, 0) + struct.pack(">HH", w, h))
        for _ in range(60):
            mtype = self.rd(1)[0]
            if mtype == 0:
                _, nrect = struct.unpack(">BH", self.rd(3))
                for _ in range(nrect):
                    rx, ry, rw, rh = struct.unpack(">HHHH", self.rd(8))
                    enc = struct.unpack(">I", self.rd(4))[0]
                    if enc == 0:
                        data = self.rd(rw * rh * (bpp // 8))
                        rb = rw * (bpp // 8)
                        for yy in range(rh):
                            dst = ((ry + yy) * w + rx) * (bpp // 8)
                            self.fb[dst:dst + rb] = data[yy * rb:(yy + 1) * rb]
                    elif enc == 1:
                        sx, sy = struct.unpack(">HH", self.rd(4))
                        rb = rw * (bpp // 8)
                        for yy in range(rh):
                            s0 = ((sy + yy) * w + sx) * (bpp // 8)
                            d0 = ((ry + yy) * w + rx) * (bpp // 8)
                            self.fb[d0:d0 + rb] = self.fb[s0:s0 + rb]
                    else:
                        raise RuntimeError("enc %d" % enc)
                return
            elif mtype == 3:
                self.rd(3)
                ln = struct.unpack(">I", self.rd(4))[0]
                self.rd(ln)
            else:
                raise RuntimeError("mtype %d" % mtype)
        raise RuntimeError("no framebuffer update")

    def save(self, tag="ui"):
        self.n += 1
        p = os.path.join(OUT, "%s_%02d.png" % (tag, self.n))
        save_png(p, self.w, self.h, self.decode())
        print("[%s] %s" % (time.strftime("%H:%M:%S"), p))

    def ptr(self, x, y, mask):
        self.wr(bytes([5, mask]) + struct.pack(">HH", x, y))

    def move(self, x, y):
        self.ptr(x, y, 0)
        time.sleep(0.15)

    def click(self, x, y, btn=1):
        self.move(x, y)
        self.ptr(x, y, btn)
        time.sleep(0.09)
        self.ptr(x, y, 0)
        time.sleep(0.35)

    def dbl(self, x, y):
        self.move(x, y)
        for _ in range(2):
            self.ptr(x, y, 1)
            time.sleep(0.05)
            self.ptr(x, y, 0)
            time.sleep(0.09)

    def scroll(self, x, y, up=True, times=3):
        self.move(x, y)
        m = 8 if up else 16
        for _ in range(times):
            self.ptr(x, y, m)
            time.sleep(0.06)
            self.ptr(x, y, 0)
            time.sleep(0.06)

    def key(self, ks, down):
        self.wr(bytes([4, 1 if down else 0, 0, 0]) + struct.pack(">I", ks))

    def tap(self, ks):
        self.key(ks, True)
        time.sleep(0.04)
        self.key(ks, False)
        time.sleep(0.07)

    def typ(self, text):
        for ch in text:
            if ch == "\n":
                self.tap(0xFF0D)
            elif ch == "\t":
                self.tap(0xFF09)
            elif ch in self.shift:
                self.key(0xFFE1, True)
                self.tap(ord(self.shift[ch]))
                self.key(0xFFE1, False)
            elif ch.isupper():
                self.key(0xFFE1, True)
                self.tap(ord(ch.lower()))
                self.key(0xFFE1, False)
            else:
                self.tap(ord(ch))


v = VNC(HOST, PORT)
print("screen %dx%d bpp=%d" % (v.w, v.h, v.bpp))

for token in SCRIPT.split(";"):
    token = token.strip()
    if not token:
        continue
    parts = token.split()
    op = parts[0].lower()
    if op == "s":
        v.grab()
        v.save("s")
    elif op == "click":
        v.grab()
        v.click(int(parts[1]), int(parts[2]))
        time.sleep(0.6)
        v.grab()
        v.save("c")
    elif op == "dbl":
        v.grab()
        v.dbl(int(parts[1]), int(parts[2]))
        time.sleep(0.6)
        v.grab()
        v.save("d")
    elif op == "move":
        v.ptr(int(parts[1]), int(parts[2]), 0)
    elif op == "scroll":
        v.grab()
        v.scroll(int(parts[1]), int(parts[2]), up=(parts[3].lower() == "up"),
                 times=int(parts[4]) if len(parts) > 4 else 3)
        time.sleep(0.5)
        v.grab()
        v.save("w")
    elif op == "key":
        v.tap(int(parts[1], 0))
        time.sleep(0.4)
        v.grab()
        v.save("k")
    elif op == "type":
        v.grab()
        v.typ(token[len("type"):].lstrip())
        time.sleep(0.5)
        v.grab()
        v.save("t")
    elif op == "sleep":
        time.sleep(float(parts[1]))
        v.grab()
        v.save("z")
    else:
        print("unknown op: %s" % op)

print("done")
