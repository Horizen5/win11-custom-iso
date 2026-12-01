import socket, struct, zlib, sys, time, os

PORT = 5901
OUT = r"D:\iso_build\shots\vnc_out"
HOST = "127.0.0.1"

def _init_from_argv():
    """Only interpret argv when this file is run directly."""
    global PORT, OUT
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        PORT = int(sys.argv[1])
    if len(sys.argv) > 2 and not sys.argv[2].endswith('.txt') and not sys.argv[2].endswith('.ps1'):
        OUT = sys.argv[2]

if __name__ == "__main__":
    _init_from_argv()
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
        def chunk(t, d):
            c = struct.pack(">I", len(d)) + t + d
            c += struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
            f.write(c)
        chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        chunk(b"IDAT", comp)
        chunk(b"IEND", b"")


class Vnc:
    def __init__(self, port):
        self.s = socket.create_connection((HOST, port), timeout=10)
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

    def read_update(self, timeout=3.0):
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
                data = self.rd(rw * rh * (self.bpp // 8))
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

    def refresh(self, secs=1.5):
        end = time.time() + secs
        while time.time() < end:
            self.read_update(timeout=0.5)

    def save(self, name, outdir=None):
        out = bytearray(self.w * self.h * 3)
        for i in range(self.w * self.h):
            v = int.from_bytes(self.fb[i * 4:i * 4 + 4], "big" if self.be else "little")
            out[i * 3] = (v >> self.rsh) & 0xff
            out[i * 3 + 1] = (v >> self.gsh) & 0xff
            out[i * 3 + 2] = (v >> self.bsh) & 0xff
        d = outdir or OUT
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, name)
        save_png(path, self.w, self.h, bytes(out))
        print("saved", path)

    # ---- input ----
    def key(self, keysym, down):
        self.wr(bytes([4]) + bytes([1 if down else 0]) + b"\x00\x00" + struct.pack(">I", keysym))

    def tap(self, keysym):
        self.key(keysym, True); time.sleep(0.04); self.key(keysym, False)

    def combo(self, *ks):
        for k in ks: self.key(k, True)
        time.sleep(0.06)
        for k in reversed(ks): self.key(k, False)

    def move(self, x, y):
        self.wr(bytes([5]) + bytes([0]) + struct.pack(">HH", x, y))

    def click(self, x, y):
        self.move(x, y); time.sleep(0.1)
        self.wr(bytes([5]) + bytes([1]) + struct.pack(">HH", x, y)); time.sleep(0.1)
        self.wr(bytes([5]) + bytes([0]) + struct.pack(">HH", x, y)); time.sleep(0.1)

    # printable ASCII via keysym
    def charks(self, ch):
        o = ord(ch)
        if 0x20 <= o <= 0x7e:
            return o
        return None

    def type_ascii(self, s):
        need_shift = {
            '!': 0x21, '@': 0x40, '#': 0x23, '$': 0x24, '%': 0x25,
            '^': 0x5e, '&': 0x26, '*': 0x2a, '(': 0x28, ')': 0x29,
            '_': 0x5f, '+': 0x2b, '{': 0x7b, '}': 0x7d, '|': 0x7c,
            ':': 0x3a, '"': 0x22, '<': 0x3c, '>': 0x3e, '?': 0x3f,
            '~': 0x7e, 'A': 0x41
        }
        shift_vks = set('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
        for ch in s:
            ks = self.charks(ch)
            if ks is None:
                continue
            if ch in shift_vks or ch in need_shift:
                self.key(0xFFE1, True); time.sleep(0.03); self.tap(ks); self.key(0xFFE1, False)
            else:
                self.tap(ks)
            time.sleep(0.05)

    # ---- clipboard (ClientCutText) ----
    def set_clipboard(self, text):
        """Send text to the guest clipboard via ClientCutText (msg type 6)."""
        data = text.encode('latin-1', errors='replace')
        while len(data) > 0:
            chunk = data[:65535]
            data = data[65535:]
            self.wr(bytes([6]) + b"\x00\x00\x00" + struct.pack(">I", len(chunk)) + chunk)

    def paste(self, text, settle=0.5):
        """Put text in guest clipboard then press Ctrl+V."""
        self.set_clipboard(text)
        time.sleep(settle)
        self.combo(0xFFE3, 0x0076)   # Ctrl + v
        time.sleep(settle)

    def paste_enter(self, text, settle=0.6):
        self.paste(text, settle)
        time.sleep(0.3)
        self.tap(0xFF0D)
        time.sleep(settle)
