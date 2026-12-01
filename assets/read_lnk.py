import struct, sys

ANSI_TAIL = [b'\x00', b'']

def cstr(buf, i):
    e = buf.index(b'\x00', i)
    return buf[i:e].decode('mbcs', 'replace')

def parse(p):
    raw = open(p, 'rb').read()
    flags = struct.unpack('<I', raw[20:24])[0]
    out = {'size': len(raw), 'flags': '0x%08X' % flags}
    pos = 76
    if flags & 1:
        cb = struct.unpack('<H', raw[pos:pos + 2])[0]
        pos += 2 + cb
    if flags & 2:
        li_size = struct.unpack('<I', raw[pos:pos + 4])[0]
        lp = pos
        _sz, hdr_size, li_flags = struct.unpack('<III', raw[lp:lp + 12])
        vol_off, base_off = struct.unpack('<II', raw[lp + 12:lp + 20])
        base = cstr(raw, lp + base_off) if base_off else ''
        out['target'] = base
        out['drivetype'] = struct.unpack('<I', raw[lp + vol_off + 4:lp + vol_off + 8])[0]
        if hdr_size >= 0x24:
            uni_off = struct.unpack('<I', raw[lp + 28:lp + 32])[0]
            if uni_off:
                end = raw.index(b'\x00\x00', lp + uni_off)
                out['target_uni'] = raw[lp + uni_off:end].decode('utf-16-le', 'replace')
        pos += li_size

    def rstr(buf, i, uni):
        n = struct.unpack('<H', buf[i:i + 2])[0]
        i += 2
        if uni:
            v = buf[i:i + n * 2].decode('utf-16-le', 'replace')
            i += n * 2
        else:
            v = buf[i:i + n].decode('mbcs', 'replace')
            i += n
        return v.rstrip('\x00'), i

    uni = bool(flags & 0x80)
    for bit, nm in zip([2, 3, 4, 5, 6], ['name', 'relative', 'workdir', 'args', 'icon']):
        if flags & (1 << bit):
            v, pos = rstr(raw, pos, uni)
            out[nm] = v
    return out

for path in sys.argv[1:]:
    print('== ' + path)
    try:
        for k, v in parse(path).items():
            print('   %-11s: %s' % (k, v))
    except Exception as e:
        print('   ERROR: %r' % e)
