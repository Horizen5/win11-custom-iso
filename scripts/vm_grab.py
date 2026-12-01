import ctypes, ctypes.wintypes as wt, sys, zlib, struct

sys.stdout.reconfigure(encoding='utf-8')

user32  = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
gdi32   = ctypes.WinDLL('gdi32', use_last_error=True)

try:    ctypes.WinDLL('shcore').SetProcessDpiAwareness(2)
except Exception: user32.SetProcessDPIAware()

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
EnumWindowsProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

def pid_of(hwnd):
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value

def exe_of(pid):
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h: return ''
    buf, size = ctypes.create_unicode_buffer(1024), wt.DWORD(1024)
    ok = kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
    kernel32.CloseHandle(h)
    return buf.value if ok else ''

def title_of(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    b = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, b, n + 1)
    return b.value

def rect_of(hwnd):
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom

def is_visible(hwnd):
    return bool(user32.IsWindowVisible(hwnd))

wins = []
def cb(hwnd, lparam):
    if is_visible(hwnd):
        t = title_of(hwnd)
        pid = pid_of(hwnd)
        exe = exe_of(pid)
        if t:
            l, tp, r, b = rect_of(hwnd)
            wins.append((hwnd, pid, exe, t, l, tp, r, b, (r-l)*(b-tp)))
    return True
user32.EnumWindows(EnumWindowsProc(cb), 0)

print("=== ALL VISIBLE TOPLEVEL WINDOWS ===")
for w in sorted(wins, key=lambda x: -x[8]):
    hwnd, pid, exe, t, l, tp, r, b, area = w
    print(f"pid={pid:6d} area={area:9d} rect=({l},{tp},{r},{b}) exe={exe}")
    print(f"        title={t!r}")
