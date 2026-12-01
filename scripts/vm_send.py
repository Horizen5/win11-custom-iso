import ctypes, ctypes.wintypes as wt, sys, time

sys.stdout.reconfigure(encoding='utf-8')

user32 = ctypes.WinDLL('user32', use_last_error=True)
try:    ctypes.WinDLL('shcore').SetProcessDpiAwareness(2)
except Exception: user32.SetProcessDPIAware()

# ---------- SendInput structures ----------
ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_ulong

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [('dx', wt.LONG), ('dy', wt.LONG), ('mouseData', wt.DWORD),
                ('dwFlags', wt.DWORD), ('time', wt.DWORD), ('dwExtraInfo', ULONG_PTR)]

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wt.WORD), ('wScan', wt.WORD), ('dwFlags', wt.DWORD),
                ('time', wt.DWORD), ('dwExtraInfo', ULONG_PTR)]

class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [('uMsg', wt.DWORD), ('wParamL', wt.WORD), ('wParamH', wt.WORD)]

class INPUT(ctypes.Structure):
    class _I(ctypes.Union):
        _fields_ = [('mi', MOUSEINPUT), ('ki', KEYBDINPUT), ('hi', HARDWAREINPUT)]
    _anonymous_ = ('i',)
    _fields_ = [('type', wt.DWORD), ('i', _I)]

INPUT_MOUSE, INPUT_KEYBOARD = 0, 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0002, 0x0004
MOUSEEVENTF_ABSOLUTE, MOUSEEVENTF_MOVE = 0x8000, 0x0001

VK_LWIN, VK_RWIN, VK_RETURN, VK_ESCAPE = 0x5B, 0x5C, 0x0D, 0x1B
VK_CONTROL, VK_G = 0x11, 0x47

def send(*inputs):
    arr = (INPUT * len(inputs))(*inputs)
    user32.SendInput(len(inputs), arr, ctypes.sizeof(INPUT))

def key(vk, up=False):
    return INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(wVk=vk, wScan=0,
                 dwFlags=KEYEVENTF_KEYUP if up else 0, time=0, dwExtraInfo=0))

def tap(vk):
    send(key(vk), key(vk, True))

def win_tap(vk):
    send(key(VK_LWIN), key(vk), key(vk, True), key(VK_LWIN, True))

def move_abs(x, y, sw, sh):
    ax, ay = int(x * 65535 / (sw - 1)), int(y * 65535 / (sh - 1))
    return INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dx=ax, dy=ay, mouseData=0,
                 dwFlags=MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE, time=0, dwExtraInfo=0))

def click_abs(x, y, sw, sh):
    send(move_abs(x, y, sw, sh),
         INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=MOUSEEVENTF_LEFTDOWN, time=0, dwExtraInfo=0)),
         INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=MOUSEEVENTF_LEFTUP, time=0, dwExtraInfo=0)))

def type_unicode(s):
    for ch in s:
        code = ord(ch)
        send(INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE, time=0, dwExtraInfo=0)),
             INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)))
        time.sleep(0.02)

def type_ascii(s):
    # map char -> vk + shift
    for ch in s:
        vk, shift = char_vk(ch)
        if vk is None: continue
        if shift:
            send(key(0xA0), key(vk), key(vk, True), key(0xA0, True))
        else:
            tap(vk)
        time.sleep(0.03)

def char_vk(ch):
    if 'a' <= ch <= 'z': return ord(ch.upper()), False
    if 'A' <= ch <= 'Z': return ord(ch), True
    if '0' <= ch <= '9': return ord(ch), False
    m = {'.': 0xBE, '-': 0xBD, '_': 0xBD, ':': 0xBA, '\\': 0xDC, '/': 0xBF,
         ' ': 0x20, '=': 0xBB, ',': 0xBC, ';': 0xBA, "'": 0xDE}
    if ch in m:
        return m[ch], (ch in '_:')
    return None, False

# ---------- find vmware window ----------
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
hwnd = found[0]

r = wt.RECT(); user32.GetWindowRect(hwnd, ctypes.byref(r))
l, t, rr, b = r.left, r.top, r.right, r.bottom
print("vmware rect:", l, t, rr, b)

sw = user32.GetSystemMetrics(0); sh = user32.GetSystemMetrics(1)
print("screen:", sw, sh)

# bring to front
if user32.IsIconic(hwnd): user32.ShowWindow(hwnd, 9)
user32.SetForegroundWindow(hwnd)
time.sleep(0.4)

mode = sys.argv[1] if len(sys.argv) > 1 else 'probe'

if mode == 'probe':
    # click inside VM area to give it focus, then just screenshot marker
    cx, cy = (l + rr) // 2, (t + b) // 2
    print("clicking at", cx, cy)
    click_abs(cx, cy, sw, sh)
    time.sleep(0.5)
    print("clicked")

elif mode == 'wake':
    cx, cy = (l + rr) // 2, (t + b) // 2
    click_abs(cx, cy, sw, sh)
    time.sleep(0.3)

elif mode == 'run':
    # Win+R then type command then Enter
    cmd = sys.argv[2]
    win_tap(0x52)  # R
    time.sleep(0.9)
    type_ascii(cmd)
    time.sleep(0.5)
    tap(VK_RETURN)
    time.sleep(1.0)
    print("typed run cmd:", cmd)
