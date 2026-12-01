import ctypes, ctypes.wintypes as wt, sys, time

sys.stdout.reconfigure(encoding='utf-8')

user32 = ctypes.WinDLL('user32', use_last_error=True)
try:    ctypes.WinDLL('shcore').SetProcessDpiAwareness(2)
except Exception: user32.SetProcessDPIAware()

SW_RESTORE = 9

def title_of(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    b = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, b, n + 1); return b.value

EnumWindowsProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
found = []
def cb(hwnd, lparam):
    if user32.IsWindowVisible(hwnd) and 'VMware Workstation' in title_of(hwnd):
        found.append(hwnd)
    return True
user32.EnumWindows(EnumWindowsProc(cb), 0)
print("vmware hwnd:", found)
if not found: sys.exit(1)
hwnd = found[0]

if user32.IsIconic(hwnd):
    user32.ShowWindow(hwnd, SW_RESTORE)
time.sleep(0.5)
# SetForegroundWindow may fail if our process is not foreground; use a trick
user32.SetForegroundWindow(hwnd)
time.sleep(0.5)
fg = user32.GetForegroundWindow()
print("foreground now:", fg, "==", hwnd, "->", fg == hwnd)
print("fg title:", title_of(fg))
