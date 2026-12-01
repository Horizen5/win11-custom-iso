import ctypes, ctypes.wintypes as wt, sys, time

sys.stdout.reconfigure(encoding='utf-8')

user32 = ctypes.WinDLL('user32', use_last_error=True)
try:    ctypes.WinDLL('shcore').SetProcessDpiAwareness(2)
except Exception: user32.SetProcessDPIAware()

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

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004

def send(*inputs):
    arr = (INPUT * len(inputs))(*inputs)
    user32.SendInput(len(inputs), arr, ctypes.sizeof(INPUT))

def key(vk, up=False):
    return INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(wVk=vk, wScan=0,
                 dwFlags=KEYEVENTF_KEYUP if up else 0, time=0, dwExtraInfo=0))

def tap(vk):
    send(key(vk), key(vk, True))

def type_unicode(s):
    for ch in s:
        code = ord(ch)
        send(INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE, time=0, dwExtraInfo=0)),
             INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)))
        time.sleep(0.012)

def find_vmware():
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
    return found[0]

hwnd = find_vmware()
if user32.IsIconic(hwnd): user32.ShowWindow(hwnd, 9)
user32.SetForegroundWindow(hwnd)
time.sleep(0.3)

# usage: vm_type.py "text to type unicode"  [--enter]
text = sys.argv[1]
enter = '--enter' in sys.argv
# ensure focus on VM text area
type_unicode(text)
time.sleep(0.3)
if enter:
    tap(0x0D)
    time.sleep(0.3)
print("typed:", text[:120], "...enter=", enter)
