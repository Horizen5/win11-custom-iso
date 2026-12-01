"""Write a Windows .lnk (Shell Link) file WITHOUT the Shell COM API.

Why: this environment blocks COM instantiation (WScript.Shell), so the
usual "create a shortcut" route is unavailable.  The .lnk binary format
is public (MS-SHLLINK), so we emit it directly.

Layout produced:
    ShellLinkHeader        (76 bytes)
    LinkInfo               (VolumeID + LocalBasePath + CommonPathSuffix)
    StringData             (WORKING_DIR, COMMAND_LINE_ARGUMENTS, ICON_LOCATION)
    ExtraData terminator

LinkTargetIDList is deliberately omitted; the shell resolves the target
through LinkInfo, which is what most minimal generators rely on.
"""

import os
import struct
import sys

CLSID_SHELL_LINK = bytes([
    0x01, 0x02, 0x14, 0x00, 0x00, 0x00, 0x00, 0x00,
    0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x46,
])

# LinkFlags
HAS_LINK_INFO = 0x00000002
HAS_WORKING_DIR = 0x00000010
HAS_ARGUMENTS = 0x00000020
HAS_ICON_LOCATION = 0x00000040
IS_UNICODE = 0x00000080

DRIVE_FIXED = 3
SW_SHOWNORMAL = 1


def _ansi(text: str) -> bytes:
    """ANSI string, NUL terminated (system codepage)."""
    return text.encode("mbcs", errors="replace") + b"\x00"


def _uni(text: str) -> bytes:
    """StringData entry when IsUnicode is set: count + UTF-16LE + NUL."""
    return struct.pack("<H", len(text) + 1) + text.encode("utf-16-le") + b"\x00\x00"


def build_lnk(target, arguments="", workdir="", icon="", icon_index=0,
              description="", show_command=SW_SHOWNORMAL) -> bytes:
    flags = HAS_LINK_INFO | IS_UNICODE
    if workdir:
        flags |= HAS_WORKING_DIR
    if arguments:
        flags |= HAS_ARGUMENTS
    if icon:
        flags |= HAS_ICON_LOCATION

    header = struct.pack("<I", 0x4C) + CLSID_SHELL_LINK
    header += struct.pack("<I", flags)              # LinkFlags
    header += struct.pack("<I", 0x00000020)         # FileAttributes (ARCHIVE)
    header += struct.pack("<Q", 0)                  # CreationTime
    header += struct.pack("<Q", 0)                  # AccessTime
    header += struct.pack("<Q", 0)                  # WriteTime
    header += struct.pack("<I", 0)                  # FileSize
    header += struct.pack("<I", icon_index)         # IconIndex
    header += struct.pack("<I", show_command)       # ShowCommand
    header += struct.pack("<H", 0)                  # HotKey
    header += b"\x00" * 10                          # Reserved x3
    assert len(header) == 76, len(header)

    # ---- LinkInfo ----
    vol = struct.pack("<IIII", 17, DRIVE_FIXED, 0, 0x10) + b"\x00"
    base = _ansi(target)
    suffix = b"\x00"
    li_header_size = 0x1C
    vol_off = li_header_size
    base_off = vol_off + len(vol)
    suffix_off = base_off + len(base)
    li_size = li_header_size + len(vol) + len(base) + len(suffix)
    link_info = struct.pack("<IIIIIII", li_size, li_header_size, 1,
                            vol_off, base_off, 0, suffix_off)
    link_info += vol + base + suffix

    # ---- StringData (order is fixed by the spec!) ----
    data = b""
    if workdir:
        data += _uni(workdir)
    if arguments:
        data += _uni(arguments)
    if icon:
        data += _uni(icon)

    return header + link_info + data + struct.pack("<I", 0)


def parse_lnk(path):
    """Minimal self-check: read the header back and pull out the strings."""
    raw = open(path, "rb").read()
    assert raw[:4] == struct.pack("<I", 0x4C), "bad header size"
    assert raw[4:20] == CLSID_SHELL_LINK, "bad CLSID"
    flags = struct.unpack("<I", raw[20:24])[0]
    pos = 76
    info = {}
    if flags & HAS_LINK_INFO:
        li_size, li_hdr, li_flags = struct.unpack("<III", raw[pos:pos + 12])
        base_off = struct.unpack("<I", raw[pos + 16:pos + 20])[0]
        end = raw.index(b"\x00", pos + base_off)
        info["target"] = raw[pos + base_off:end].decode("mbcs")
        pos += li_size
    order = [
        (HAS_WORKING_DIR, "workdir"),
        (HAS_ARGUMENTS, "arguments"),
        (HAS_ICON_LOCATION, "icon"),
    ]
    for flag, name in order:
        if flags & flag:
            n = struct.unpack("<H", raw[pos:pos + 2])[0]
            info[name] = raw[pos + 2:pos + 2 + (n - 1) * 2].decode("utf-16-le")
            pos += 2 + n * 2
    info["flags"] = flags
    info["size"] = len(raw)
    return info


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--args", default="")
    ap.add_argument("--workdir", default="")
    ap.add_argument("--icon", default="")
    ap.add_argument("--icon-index", type=int, default=0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    blob = build_lnk(a.target, a.args, a.workdir, a.icon, a.icon_index)
    with open(a.out, "wb") as fh:
        fh.write(blob)
    print("wrote", a.out, len(blob), "bytes")
    for k, v in parse_lnk(a.out).items():
        print(f"  {k}: {v}")
