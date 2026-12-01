import ctypes, ctypes.wintypes as wt, sys, os, zlib, struct, re

sys.stdout.reconfigure(encoding='utf-8')
OUTDIR = sys.argv[1] if len(sys.argv) > 1 else r'D:\iso_build\shots'
os.makedirs(OUTDIR, exist_ok=True)

user32 = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
gdi32 = ctypes.WinDLL('gdi32', use_last_error=True)
try:
    ctypes.WinDLL('shcore').SetProcessDpiAwareness(2)
except Exception:
    user32.SetProcessDPIAware()

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PW_RENDERFULLCONTENT = 0x00000002
EnumWindowsProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [('biSize', wt.DWORD), ('biWidth', ctypes.c_int), ('biHeight', ctypes.c_int),
                ('biPlanes', wt.WORD), ('biBitCount', wt.WORD), ('biCompression', wt.DWORD),
                ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', ctypes.c_int),
                ('biYPelsPerMeter', ctypes.c_int), ('biClrUsed', wt.DWORD),
                ('biClrImportant', wt.DWORD)]


def pid_of(hwnd):
    p = wt.DWORD(); user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p)); return p.value


def exe_of(pid):
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h: return ''
    b = ctypes.create_unicode_buffer(1024); s = wt.DWORD(1024)
    ok = kernel32.QueryFullProcessImageNameW(h, 0, b, ctypes.byref(s))
    kernel32.CloseHandle(h)
    return b.value if ok else ''


def title_of(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    b = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, b, n + 1)
    return b.value


def write_png(path, w, h, rgb_rows):
    raw = b''.join(b'\x00' + r for r in rgb_rows)
    def chunk(tag, payload):
        return (struct.pack('>I', len(payload)) + tag + payload
                + struct.pack('>I', zlib.crc32(tag + payload) & 0xffffffff))
    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(raw, 6))
    png += chunk(b'IEND', b'')
    open(path, 'wb').write(png)


wins = []


def cb(hwnd, lparam):
    if not user32.IsWindowVisible(hwnd):
        return True
    if 'vmware' not in exe_of(pid_of(hwnd)).lower():
        return True
    t = title_of(hwnd)
    r = wt.RECT(); user32.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    if w > 300 and h > 200 and t:
        wins.append((hwnd, w, h, t))
    return True


user32.EnumWindows(EnumWindowsProc(cb), 0)
print('找到 %d 个 VMware 窗口' % len(wins))
for hwnd, W, H, title in wins:
    hdc = user32.GetWindowDC(hwnd)
    memdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, W, H)
    gdi32.SelectObject(memdc, bmp)
    ok = user32.PrintWindow(hwnd, memdc, PW_RENDERFULLCONTENT)
    bi = BITMAPINFOHEADER()
    bi.biSize = ctypes.sizeof(bi); bi.biWidth = W; bi.biHeight = -H
    bi.biPlanes = 1; bi.biBitCount = 32; bi.biCompression = 0
    buf = ctypes.create_string_buffer(W * H * 4)
    gdi32.GetDIBits(memdc, bmp, 0, H, buf, ctypes.byref(bi), 0)
    raw = buf.raw
    stride = W * 4
    rows = []
    for y in range(H):
        line = raw[y * stride:(y + 1) * stride]
        out = bytearray(W * 3)
        for x in range(W):
            out[x * 3] = line[x * 4 + 2]
            out[x * 3 + 1] = line[x * 4 + 1]
            out[x * 3 + 2] = line[x * 4]
        rows.append(bytes(out))
    safe = re.sub(r'[^0-9A-Za-z_.-]', '_', title)[:60]
    path = os.path.join(OUTDIR, safe + '.png')
    write_png(path, W, H, rows)
    print('  %-45s %dx%d PrintWindow=%d -> %s' % (title, W, H, ok, path))
    gdi32.DeleteObject(bmp); gdi32.DeleteDC(memdc); user32.ReleaseDC(hwnd, hdc)
