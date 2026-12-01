import ctypes, ctypes.wintypes as wt, sys, time
sys.stdout.reconfigure(encoding='utf-8')
user32 = ctypes.WinDLL('user32', use_last_error=True)
try:    ctypes.WinDLL('shcore').SetProcessDpiAwareness(2)
except Exception: user32.SetProcessDPIAware()

def title_of(hwnd):
    n=user32.GetWindowTextLengthW(hwnd); b=ctypes.create_unicode_buffer(n+1)
    user32.GetWindowTextW(hwnd,b,n+1); return b.value
def pid_of(hwnd):
    p=wt.DWORD(); user32.GetWindowThreadProcessId(hwnd,ctypes.byref(p)); return p.value

EnumWindowsProc=ctypes.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
found=[]
def cb(hwnd,lparam):
    if user32.IsWindowVisible(hwnd) and 'VMware Workstation' in title_of(hwnd): found.append(hwnd)
    return True
user32.EnumWindows(EnumWindowsProc(cb),0)
hwnd=found[0]
print("vmware hwnd:",hwnd,"pid:",pid_of(hwnd))

# current foreground
fg=user32.GetForegroundWindow()
print("BEFORE: fg hwnd=%d pid=%d title=%r"%(fg,pid_of(fg),title_of(fg)))

# try SetForegroundWindow
r=user32.SetForegroundWindow(hwnd)
print("SetForegroundWindow returned:",r)
time.sleep(0.5)
fg=user32.GetForegroundWindow()
print("AFTER : fg hwnd=%d pid=%d title=%r"%(fg,pid_of(fg),title_of(fg)))
print("is vmware foreground?", fg==hwnd)
