import os

base = r'D:\iso_build\iso_root_v6\sources\$OEM$\$$\Setup\Scripts'
files = ['SetupExtras.ps1', 'UserTweaks.cmd', 'SetupComplete.cmd', 'blank.ico']

for f in files:
    p = os.path.join(base, f)
    if not os.path.exists(p):
        print('%-22s MISSING' % f)
        continue
    d = open(p, 'rb').read()
    bad = sum(1 for b in d if b > 127)
    status = 'OK' if bad == 0 else 'FAIL(non-ASCII=%d)' % bad
    if f.endswith('.ico'):
        status = 'binary (skip ascii check)'
    print('%-22s %8d bytes  %s' % (f, len(d), status))
