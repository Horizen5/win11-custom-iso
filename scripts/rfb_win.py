import socket, struct, zlib, sys, time, os

# 用法: python rfb_win.py <port> <outdir> <cmdline(可用\n分隔多条)> [ctrland]
PORT = int(sys.argv[1])
OUT = sys.argv[2]
CMDLINE = sys.argv[3].replace("\\n", "\n") if len(sys.argv) > 3 else ""
CTRLEND = len(sys.argv) > 4 and sys.argv[4] == "ctrland"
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

    # 唤醒：点一下/按 Esc
    v.tap(0xFF1B)
    time.sleep(1)
    v.read_update(3)

    if "keep" not in sys.argv:
        # Win+R 打开"运行"
        print("-> Win+R")
        v.key(0xFFEB, True)
        v.tap(ord('r'))
        v.key(0xFFEB, False)
        time.sleep(2.5)
        v.read_update(3)
        v.save("w1_run.png")

        # 打开 cmd
        v.type("cmd")
        time.sleep(0.8)
        v.tap(0xFF0D)
        time.sleep(3.5)
        for _ in range(3):
            v.read_update(3)
            time.sleep(0.5)
        v.save("w2_cmd.png")

    # 输入命令
    if CMDLINE:
        print("-> type cmd")
        v.tap(0xFF1B)
        time.sleep(0.5)
        # 敲一下 Shift，把输入法从"中"切到"英"（noshift 时跳过）
        if "noshift" not in sys.argv:
            v.key(0xFFE1, True)
            time.sleep(0.05)
            v.key(0xFFE1, False)
            time.sleep(1.2)
        v.save("w2b_ime.png")
        v.type(CMDLINE)
        time.sleep(0.8)
        v.tap(0xFF0D)
        time.sleep(4)
        for _ in range(4):
            v.read_update(3)
            time.sleep(0.7)
        v.save("w3_out.png")

    if CTRLEND:
        # Ctrl+End 滚到底
        v.key(0xFFE3, True)
        v.tap(0xFF57)
        v.key(0xFFE3, False)
        time.sleep(2)
        for _ in range(3):
            v.read_update(3)
            time.sleep(0.6)
        v.save("w4_end.png")

    print("done")


if __name__ == "__main__":
    main()
