import ctypes, ctypes.wintypes as wt, sys, zlib, struct

sys.stdout.reconfigure(encoding='utf-8')

OUT = sys.argv[1] if len(sys.argv) > 1 else r'D:\iso_build\shots\vm.png'
TARGET_EXE = sys.argv[2].lower() if len(sys.argv) > 2 else 'vmware.exe'

user32 = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
gdi32 = ctypes.WinDLL('gdi32', use_last_error=True)
try:
    ctypes.WinDLL('shcore').SetProcessDpiAwareness(2)
except Exception:
    user32.SetProcessDPIAware()

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
EnumWindowsProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
PW_RENDERFULLCONTENT = 0x00000002


def pid_of(hwnd):
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def exe_of(pid):
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ''
    buf = ctypes.create_unicode_buffer(1024)
    size = wt.DWORD(1024)
    ok = kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
    kernel32.CloseHandle(h)
    return buf.value if ok else ''


def title_of(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    b = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, b, n + 1)
    return b.value


wins = []


def cb(hwnd, lparam):
    if not user32.IsWindowVisible(hwnd):
        return True
    pid = pid_of(hwnd)
    ex = exe_of(pid).lower()
    if TARGET_EXE in ex:
        r = wt.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(r))
        w = r.right - r.left
        h = r.bottom - r.top
        if w > 300 and h > 200:
            wins.append((w * h, hwnd, pid, w, h, title_of(hwnd)))
    return True


user32.EnumWindows(EnumWindowsProc(cb), 0)

if not wins:
    print('NO_WINDOW_FOUND for', TARGET_EXE)
    sys.exit(2)

wins.sort(reverse=True)
area, hwnd, pid, W, H, title = wins[0]
print('HWND=%d PID=%d %dx%d TITLE=%s' % (hwnd, pid, W, H, title))

hdc = user32.GetWindowDC(hwnd)
memdc = gdi32.CreateCompatibleDC(hdc)
bmp = gdi32.CreateCompatibleBitmap(hdc, W, H)
gdi32.SelectObject(memdc, bmp)
ok = user32.PrintWindow(hwnd, memdc, PW_RENDERFULLCONTENT)
print('PrintWindow ret =', ok)


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [('biSize', wt.DWORD), ('biWidth', ctypes.c_int), ('biHeight', ctypes.c_int),
                ('biPlanes', wt.WORD), ('biBitCount', wt.WORD), ('biCompression', wt.DWORD),
                ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', ctypes.c_int),
                ('biYPelsPerMeter', ctypes.c_int), ('biClrUsed', wt.DWORD),
                ('biClrImportant', wt.DWORD)]


bi = BITMAPINFOHEADER()
bi.biSize = ctypes.sizeof(bi)
bi.biWidth = W
bi.biHeight = -H
bi.biPlanes = 1
bi.biBitCount = 32
bi.biCompression = 0
buf = ctypes.create_string_buffer(W * H * 4)
gdi32.GetDIBits(memdc, bmp, 0, H, buf, ctypes.byref(bi), 0)

raw = buf.raw
rows = []
stride = W * 4
for y in range(H):
    line = raw[y * stride:(y + 1) * stride]
    out = bytearray(W * 3)
    for x in range(W):
        b = line[x * 4]
        g = line[x * 4 + 1]
        r = line[x * 4 + 2]
        out[x * 3] = r
        out[x * 3 + 1] = g
        out[x * 3 + 2] = b
    rows.append(bytes(out))


def write_png(path, w, h, rgb_rows):
    rawd = b''.join(b'\x00' + r for r in rgb_rows)

    def chunk(tag, payload):
        return (struct.pack('>I', len(payload)) + tag + payload
                + struct.pack('>I', zlib.crc32(tag + payload) & 0xffffffff))

    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(rawd, 6))
    png += chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)


write_png(OUT, W, H, rows)
print('SAVED', OUT, W, 'x', H)

gdi32.DeleteObject(bmp)
gdi32.DeleteDC(memdc)
user32.ReleaseDC(hwnd, hdc)
