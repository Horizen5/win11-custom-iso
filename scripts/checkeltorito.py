import sys, struct, os

def parse(path):
    print("="*70)
    print("ISO:", path, os.path.getsize(path), "bytes")
    f = open(path, 'rb')
    # 系统区 16 扇区，之后是卷描述符
    sec = 16
    found_boot = None
    while True:
        f.seek(sec*2048)
        d = f.read(2048)
        if len(d) < 2048:
            print("  !! 文件在卷描述符区结束")
            break
        dtype = d[0]
        std_id = d[1:6]
        if std_id[:5] != b'CD001':
            print("  扇区%d: 非CD001标识 %r (type=%d)" % (sec, d[1:6], dtype))
            break
        if dtype == 0:
            boot_sys = d[7:39].decode('ascii', 'replace').rstrip('\x00 ')
            cat_lba = struct.unpack('<I', d[71:75])[0]
            print("  扇区%d: [引导记录] 系统标识=%r  引导目录LBA=%d" % (sec, boot_sys, cat_lba))
            found_boot = cat_lba
        elif dtype == 1:
            vol = d[40:72].decode('ascii', 'replace').rstrip()
            fc = struct.unpack('<I', d[80:84])[0]
            imp = d[574:702].decode('ascii', 'replace').rstrip('\x00 ')
            print("  扇区%d: [主卷描述符] 卷标=%r 标识=%r 路径表=%d" % (sec, vol, imp, fc))
        elif dtype == 2:
            vol = d[40:72].decode('ascii', 'replace').rstrip()
            print("  扇区%d: [补充卷描述符/UDF桥] 卷标=%r" % (sec, vol))
        elif dtype == 255:
            print("  扇区%d: [终止描述符]" % sec)
            break
        else:
            print("  扇区%d: type=%d" % (sec, dtype))
        sec += 1
        if sec > 80:
            break

    if found_boot:
        f.seek(found_boot*2048)
        cat = f.read(2048)
        print("  --- 引导目录 (LBA %d) ---" % found_boot)
        hdr_id = cat[0]
        platform = cat[1]
        idstr = cat[4:28].decode('ascii','replace').rstrip('\x00 ')
        key = struct.unpack('<H', cat[28:30])[0]
        plat_name = {0:'x86 BIOS', 0xEF:'EFI/UEFI', 1:'PowerPC', 2:'Mac'}.get(platform, str(platform))
        print("  校验项: head=%d 平台=0x%02X(%s) ID=%r 0x55AA=%04X" % (hdr_id, platform, plat_name, idstr, key))
        # 引导条目
        for i in range(1, 16):
            e = cat[i*32:(i+1)*32]
            if len(e) < 32: break
            boot_ind = e[0]
            if boot_ind == 0x88:
                media = e[1]
                lba = struct.unpack('<I', e[8:12])[0]
                seclen = struct.unpack('<H', e[12:14])[0]
                print("    条目%d: 可引导 media=0x%02X 加载段=LBA(%d) 扇区数=%d" % (i, media, lba, seclen))
            elif boot_ind == 0x00:
                break
            else:
                break
    else:
        print("  !!!!!! 没有找到 El Torito 引导记录 -> 该 ISO 不可引导 !!!!!!")
    f.close()

for p in sys.argv[1:]:
    parse(p)
