import ctypes, ctypes.wintypes as wt, sys, time
sys.stdout.reconfigure(encoding='utf-8')
user32 = ctypes.WinDLL('user32', use_last_error=True)
try:    ctypes.WinDLL('shcore').SetProcessDpiAwareness(2)
except Exception: user32.SetProcessDPIAware()
ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_ulong
class MOUSEINPUT(ctypes.Structure):
    _fields_=[('dx',wt.LONG),('dy',wt.LONG),('mouseData',wt.DWORD),('dwFlags',wt.DWORD),('time',wt.DWORD),('dwExtraInfo',ULONG_PTR)]
class KEYBDINPUT(ctypes.Structure):
    _fields_=[('wVk',wt.WORD),('wScan',wt.WORD),('dwFlags',wt.DWORD),('time',wt.DWORD),('dwExtraInfo',ULONG_PTR)]
class HARDWAREINPUT(ctypes.Structure):
    _fields_=[('uMsg',wt.DWORD),('wParamL',wt.WORD),('wParamH',wt.WORD)]
class INPUT(ctypes.Structure):
    class _I(ctypes.Union):
        _fields_=[('mi',MOUSEINPUT),('ki',KEYBDINPUT),('hi',HARDWAREINPUT)]
    _anonymous_=('i',)
    _fields_=[('type',wt.DWORD),('i',_I)]
INPUT_KEYBOARD=1; INPUT_MOUSE=0
KEYEVENTF_KEYUP=0x0002; KEYEVENTF_UNICODE=0x0004
MOUSEEVENTF_LEFTDOWN,MOUSEEVENTF_LEFTUP=0x0002,0x0004
MOUSEEVENTF_ABSOLUTE,MOUSEEVENTF_MOVE=0x8000,0x0001

def send(*inputs):
    arr=(INPUT*len(inputs))(*inputs); user32.SendInput(len(inputs),arr,ctypes.sizeof(INPUT))
def key(vk,up=False):
    return INPUT(type=INPUT_KEYBOARD,ki=KEYBDINPUT(wVk=vk,wScan=0,dwFlags=KEYEVENTF_KEYUP if up else 0,time=0,dwExtraInfo=0))
def tap(vk): send(key(vk),key(vk,True))
def combo(*vks):
    for v in vks: send(key(v))
    time.sleep(0.05)
    for v in reversed(vks): send(key(v,True))
def type_unicode(s,delay=0.012):
    for ch in s:
        c=ord(ch)
        send(INPUT(type=INPUT_KEYBOARD,ki=KEYBDINPUT(wVk=0,wScan=c,dwFlags=KEYEVENTF_UNICODE,time=0,dwExtraInfo=0)),
             INPUT(type=INPUT_KEYBOARD,ki=KEYBDINPUT(wVk=0,wScan=c,dwFlags=KEYEVENTF_UNICODE|KEYEVENTF_KEYUP,time=0,dwExtraInfo=0)))
        time.sleep(delay)
def move_abs(x,y,sw,sh):
    ax,ay=int(x*65535/(sw-1)),int(y*65535/(sh-1))
    return INPUT(type=INPUT_MOUSE,mi=MOUSEINPUT(dx=ax,dy=ay,mouseData=0,dwFlags=MOUSEEVENTF_MOVE|MOUSEEVENTF_ABSOLUTE,time=0,dwExtraInfo=0))
def click_abs(x,y,sw,sh):
    send(move_abs(x,y,sw,sh), INPUT(type=INPUT_MOUSE,mi=MOUSEINPUT(dx=0,dy=0,mouseData=0,dwFlags=MOUSEEVENTF_LEFTDOWN,time=0,dwExtraInfo=0)),
         INPUT(type=INPUT_MOUSE,mi=MOUSEINPUT(dx=0,dy=0,mouseData=0,dwFlags=MOUSEEVENTF_LEFTUP,time=0,dwExtraInfo=0)))
def find_vmware():
    def title_of(hwnd):
        n=user32.GetWindowTextLengthW(hwnd); b=ctypes.create_unicode_buffer(n+1)
        user32.GetWindowTextW(hwnd,b,n+1); return b.value
    EnumWindowsProc=ctypes.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM); found=[]
    def cb(hwnd,lparam):
        if user32.IsWindowVisible(hwnd) and 'VMware Workstation' in title_of(hwnd): found.append(hwnd)
        return True
    user32.EnumWindows(EnumWindowsProc(cb),0); return found[0]

hwnd=find_vmware()
if user32.IsIconic(hwnd): user32.ShowWindow(hwnd,9)
user32.SetForegroundWindow(hwnd); time.sleep(0.4)
r=wt.RECT(); user32.GetWindowRect(hwnd,ctypes.byref(r))
sw=user32.GetSystemMetrics(0); sh=user32.GetSystemMetrics(1)
cx=(r.left+r.right)//2; cy=(r.top+r.bottom)//2
print("vmware hwnd=%d rect=(%d,%d,%d,%d) click=(%d,%d)"%(hwnd,r.left,r.top,r.right,r.bottom,cx,cy))

mode=sys.argv[1] if len(sys.argv)>1 else 'probe'

if mode=='grab':
    # click inside guest to grab input, then Ctrl+G
    click_abs(cx,cy,sw,sh); time.sleep(0.4)
    user32.SetForegroundWindow(hwnd); time.sleep(0.3)
    combo(0x11,0x47); time.sleep(0.8)
    print("grab done")
elif mode=='run':
    cmd=sys.argv[2]
    click_abs(cx,cy,sw,sh); time.sleep(0.4)
    user32.SetForegroundWindow(hwnd); time.sleep(0.4)
    combo(0x11,0x47); time.sleep(0.7)          # Ctrl+G grab
    combo(0x5B,0x52); time.sleep(1.2)          # Win+R
    type_unicode(cmd); time.sleep(0.6)
    tap(0x0D); time.sleep(1.2)
    print("run:",cmd)
elif mode=='type':
    f=sys.argv[2]
    txt=open(f,encoding='utf-8').read().strip('\n').rstrip('\r')
    click_abs(cx,cy,sw,sh); time.sleep(0.3)
    user32.SetForegroundWindow(hwnd); time.sleep(0.3)
    combo(0x11,0x47); time.sleep(0.6)
    type_unicode(txt); time.sleep(0.4)
    if '--enter' in sys.argv: tap(0x0D)
    print("typed:",txt[:80])
