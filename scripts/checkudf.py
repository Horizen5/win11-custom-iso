import sys, os

def dump(path):
    print("="*72)
    print(path, os.path.getsize(path), "bytes")
    f = open(path, 'rb')
    for sec in range(16, 40):
        f.seek(sec*2048)
        d = f.read(6)
        if len(d) < 6: break
        ident = d[1:6]
        print("  sector %2d : byte0=0x%02X ident=%r" % (sec, d[0], ident))
    f.close()

for p in sys.argv[1:]:
    dump(p)
