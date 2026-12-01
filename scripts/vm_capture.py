import ctypes, ctypes.wintypes as wt, sys, zlib, struct, time

sys.stdout.reconfigure(encoding='utf-8')

user32  = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
gdi32   = ctypes.WinDLL('gdi32', use_last_error=True)

try:    ctypes.WinDLL('shcore').SetProcessDpiAwareness(2)
except Exception: user32.SetProcessDPIAware()

HWND_VMWARE = 25572  # will find by title instead
PW_RENDERFULLCONTENT = 0x00000002

user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, ctypes.c_uint]
user32.SetWindowPos.restype  = ctypes.c_bool
SWP_NOSIZE, SWP_NOZORDER, SWP_NOACTIVATE = 0x0001, 0x0004, 0x0010
SW_RESTORE = 9

def pid_of(hwnd):
    pid = wt.DWORD(); user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid)); return pid.value

def title_of(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    b = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, b, n + 1); return b.value

def rect_of(hwnd):
    r = wt.RECT(); user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom

# find vmware main window
found = []
EnumWindowsProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
def cb(hwnd, lparam):
    if user32.IsWindowVisible(hwnd):
        t = title_of(hwnd)
        if 'VMware Workstation' in t:
            found.append((hwnd, t))
    return True
user32.EnumWindows(EnumWindowsProc(cb), 0)
print("vmware windows:", found)

if not found:
    sys.exit(1)
hwnd = found[0][0]

# restore + move on-screen + bring to top
if user32.IsIconic(hwnd) or user32.IsZoomed(hwnd):
    user32.ShowWindow(hwnd, SW_RESTORE)
time.sleep(0.3)
user32.ShowWindow(hwnd, SW_RESTORE)
user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE)
user32.SetForegroundWindow(hwnd)
time.sleep(1.2)
l, tp, r, b = rect_of(hwnd)
W, H = r - l, b - tp
print("rect after restore:", l, tp, r, b, "size", W, H)

def grab(hwnd, W, H):
    hdc   = user32.GetWindowDC(hwnd)
    memdc = gdi32.CreateCompatibleDC(hdc)
    bmp   = gdi32.CreateCompatibleBitmap(hdc, W, H)
    gdi32.SelectObject(memdc, bmp)
    ok = user32.PrintWindow(hwnd, memdc, PW_RENDERFULLCONTENT)
    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG),
                    ('biPlanes', wt.WORD), ('biBitCount', wt.WORD), ('biCompression', wt.DWORD),
                    ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', wt.LONG),
                    ('biYPelsPerMeter', wt.LONG), ('biClrUsed', wt.DWORD), ('biClrImportant', wt.DWORD)]
    bi = BITMAPINFOHEADER()
    bi.biSize = ctypes.sizeof(BITMAPINFOHEADER); bi.biWidth = W; bi.biHeight = -H
    bi.biPlanes = 1; bi.biBitCount = 32; bi.biCompression = 0
    buf = ctypes.create_string_buffer(W * H * 4)
    gdi32.GetDIBits(memdc, bmp, 0, H, buf, ctypes.byref(bi), 0)
    gdi32.DeleteObject(bmp); gdi32.DeleteDC(memdc); user32.ReleaseDC(hwnd, hdc)
    rows = []
    for y in range(H):
        row = buf.raw[y*W*4:(y+1)*W*4]
        rows.append(b''.join(bytes((row[x*4+2], row[x*4+1], row[x*4])) for x in range(W)))
    return ok, rows

def write_png(path, w, h, rgb_rows):
    raw = b''.join(b'\x00' + r for r in rgb_rows)
    def chunk(tag, payload):
        return (struct.pack('>I', len(payload)) + tag + payload
                + struct.pack('>I', zlib.crc32(tag + payload) & 0xffffffff))
    png  = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(raw, 6))
    png += chunk(b'IEND', b'')
    open(path, 'wb').write(png)

ok, rows = grab(hwnd, W, H)
print("PrintWindow ok =", ok)
out = r"D:\iso_build\shots\vm_now.png"
write_png(out, W, H, rows)
print("saved", out, W, "x", H)
