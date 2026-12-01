import csv, io, collections

def load(p):
    rows = []
    with open(p, 'r', encoding='utf-8-sig') as f:
        r = csv.DictReader(f)
        for x in r:
            try:
                rows.append((x['ProcessName'].strip(), float(x['Memory(MB)'])))
            except Exception:
                pass
    return rows

A = load(r'C:\Users\Administrator\Desktop\all_processes.csv')   # ours 26H2
B = load(r'C:\Users\Administrator\Desktop\不忘初心.csv')          # buwangchuxin 25H2

def agg(rows):
    d = collections.defaultdict(lambda: [0, 0.0])
    for n, m in rows:
        d[n][0] += 1
        d[n][1] += m
    return d

da, db = agg(A), agg(B)

ta = sum(m for _, m in A)
tb = sum(m for _, m in B)
print('=== TOTALS ===')
print(f'A(ours 26H2) rows={len(A)} sum={ta:.1f} MB')
print(f'B(buwang)     rows={len(B)} sum={tb:.1f} MB')
print(f'delta={ta-tb:.1f} MB')

print()
print('=== BY PROCESS (sorted by |delta|) ===')
names = sorted(set(list(da.keys()) + list(db.keys())),
               key=lambda n: -(abs(da[n][1] - db[n][1])))
print(f'{"name":28s} {"A_cnt":>5s} {"A_MB":>9s} {"B_cnt":>5s} {"B_MB":>9s} {"delta":>9s}')
for n in names:
    a, b = da[n], db[n]
    d = a[1] - b[1]
    if abs(d) < 1.0 and a[0] == b[0]:
        continue
    print(f'{n:28s} {a[0]:5d} {a[1]:9.1f} {b[0]:5d} {b[1]:9.1f} {d:9.1f}')

print()
print('=== BUCKETS ===')
def s(d, n):
    return d.get(n, [0, 0.0])[1]

buckets = {
    'Defender family': ['MsMpEng', 'MpDefenderCoreService', 'NisSrv', 'smartscreen', 'DefenderSessionHelper', 'SecurityHealthService', 'SecurityHealthSystray'],
    'svchost': ['svchost'],
    'Edge/WebView2': ['msedgewebview2', 'msedge', 'MicrosoftEdgeUpdate'],
    'Terminal': ['WindowsTerminal', 'OpenConsole', 'conhost', 'powershell', 'cmd'],
    'CrossDevice/Modern': ['CrossDeviceResume', 'backgroundTaskHost', 'AggregatorHost', 'msdtc', 'VSSVC', 'vssvc'],
    'Input': ['TextInputHost', 'ChsIME', 'ctfmon'],
    'Search/Shell': ['SearchHost', 'StartMenuExperienceHost', 'ShellHost', 'sihost', 'RuntimeBroker', 'explorer', 'dwm'],
    'WMI': ['WmiPrvSE', 'WmiApSrv'],
    'VMware': ['vmtoolsd', 'VGAuthService', 'vm3dservice'],
    'OtherApps(3rd)': ['TranslucentTB'],
}
for k, v in buckets.items():
    sa = sum(s(da, n) for n in v)
    sb = sum(s(db, n) for n in v)
    print(f'{k:20s} A={sa:8.1f}  B={sb:8.1f}  d={sa-sb:+8.1f}')
