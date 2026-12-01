import socket, struct, zlib, sys, time, os

HOST, PORT = "127.0.0.1", 5902
OUT = r"D:\iso_build\shots\b2vnc"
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

        def chunk(t, d):
            c = struct.pack(">I", len(d)) + t + d
            c += struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
            f.write(c)

        chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        chunk(b"IDAT", comp)
        chunk(b"IEND", b"")


class Vnc:
    def __init__(self):
        self.s = socket.create_connection((HOST, PORT), timeout=10)
        ver = self.rd(12)
        self.wr(ver)
        nsec = self.rd(1)[0]
        secs = self.rd(nsec)
        self.wr(bytes([1 if 1 in secs else (secs[0] if secs else 1)]))
        res = struct.unpack(">I", self.rd(4))[0]
        if res != 0:
            raise RuntimeError("auth failed %d" % res)
        self.wr(bytes([1]))
        self.w, self.h = struct.unpack(">HH", self.rd(4))
        pf = self.rd(16)
        self.bpp, self.be = pf[0], pf[2]
        self.rsh, self.gsh, self.bsh = pf[10], pf[11], pf[12]
        nlen = struct.unpack(">I", self.rd(4))[0]
        self.rd(nlen)
        self.wr(bytes([2]) + bytes([0]) + struct.pack(">H", 1) + struct.pack(">I", 0))
        self.fb = bytearray(self.w * self.h * (self.bpp // 8))
        self.n = 0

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

    def request(self):
        self.wr(bytes([3]) + bytes([0]) + struct.pack(">HH", 0, 0) + struct.pack(">HH", self.w, self.h))

    def read_update(self, timeout=4.0):
        self.request()
        old = self.s.gettimeout()
        self.s.settimeout(timeout)
        try:
            mtype = self.rd(1)[0]
        except (socket.timeout, TimeoutError):
            self.s.settimeout(old)
            return False
        self.s.settimeout(old)
        if mtype != 0:
            return False
        pad, nrect = struct.unpack(">BH", self.rd(3))
        for _ in range(nrect):
            rx, ry, rw, rh = struct.unpack(">HHHH", self.rd(8))
            enc = struct.unpack(">I", self.rd(4))[0]
            if enc == 0:
                size = rw * rh * (self.bpp // 8)
                data = self.rd(size)
                row = rw * (self.bpp // 8)
                for yy in range(rh):
                    s0 = yy * row
                    d0 = ((ry + yy) * self.w + rx) * (self.bpp // 8)
                    self.fb[d0:d0 + row] = data[s0:s0 + row]
            elif enc == 1:
                sx, sy = struct.unpack(">HH", self.rd(4))
                row = rw * (self.bpp // 8)
                for yy in range(rh):
                    s0 = ((sy + yy) * self.w + sx) * (self.bpp // 8)
                    d0 = ((ry + yy) * self.w + rx) * (self.bpp // 8)
                    self.fb[d0:d0 + row] = self.fb[s0:s0 + row]
        return nrect > 0

    def save(self, name):
        out = bytearray(self.w * self.h * 3)
        for i in range(self.w * self.h):
            v = int.from_bytes(self.fb[i * 4:i * 4 + 4], "big" if self.be else "little")
            out[i * 3] = (v >> self.rsh) & 0xff
            out[i * 3 + 1] = (v >> self.gsh) & 0xff
            out[i * 3 + 2] = (v >> self.bsh) & 0xff
        path = os.path.join(OUT, name)
        save_png(path, self.w, self.h, bytes(out))
        print("saved", path)

    def key(self, ks, down):
        self.wr(bytes([4]) + bytes([1 if down else 0]) + b"\x00\x00" + struct.pack(">I", ks))

    def tap(self, ks):
        self.key(ks, True)
        time.sleep(0.03)
        self.key(ks, False)
        time.sleep(0.03)

    def type(self, text):
        shift_map = {'!': '1', '@': '2', '#': '3', '$': '4', '%': '5', '^': '6',
                     '&': '7', '*': '8', '(': '9', ')': '0', '_': '-', '+': '=',
                     '{': '[', '}': ']', '|': '\\', ':': ';', '"': "'", '<': ',',
                     '>': '.', '?': '/', '~': '`'}
        for ch in text:
            if ch == "\n":
                self.tap(0xFF0D)
            elif ch in shift_map:
                self.key(0xFFE1, True)
                self.tap(ord(shift_map[ch]))
                self.key(0xFFE1, False)
                time.sleep(0.05)
            else:
                self.tap(ord(ch))
            time.sleep(0.05)


def main():
    v = Vnc()
    print("screen %dx%d bpp=%d" % (v.w, v.h, v.bpp))
    v.read_update(5)
    v.save("s1_initial.png")

    if "noshift" not in sys.argv:
        print("-> Shift+F10")
        v.key(0xFFE1, True)
        v.tap(0xFFC7)
        v.key(0xFFE1, False)
        time.sleep(2.5)
        for _ in range(3):
            v.read_update(3)
            time.sleep(0.6)
        v.save("s2_cmd.png")

    cmd = sys.argv[1] if len(sys.argv) > 1 else "notepad x:\\windows\\panther\\setuperr.log"
    print("-> type:", repr(cmd))
    v.type(cmd)
    time.sleep(1)
    v.tap(0xFF0D)
    time.sleep(4)
    for _ in range(5):
        v.read_update(3)
        time.sleep(0.8)
    v.save("s3_log.png")

    print("done")


if __name__ == "__main__":
    main()
