# -*- coding: utf-8 -*-
# 更新 v5 测试 VM 的光驱指向新 ISO（保持 CRLF）
import re

p = r"D:\Users\Administrator\Documents\Virtual Machines\Win11_26H2_v5_Test\Win11_26H2_v5_Test.vmx"
NEW_ISO = r"D:\iso_build\Win11_26H2_顺手版_v5_20261006.iso"

with open(p, "rb") as f:
    d = f.read()

print("before: CRLF=%d bareLF=%d" % (d.count(b"\r\n"), d.count(b"\n") - d.count(b"\r\n")))

# 用正则匹配整行 sata0:1.fileName = "..."
pat = re.compile(rb'sata0:1\.fileName = "[^"]*"')
m = pat.search(d)
print("found:", m.group().decode("utf-8", "replace") if m else None)

new_line = ('sata0:1.fileName = "%s"' % NEW_ISO).encode("utf-8")
d2 = pat.sub(lambda _m: new_line, d)

with open(p, "wb") as f:
    f.write(d2)

d3 = open(p, "rb").read()
print("after : CRLF=%d bareLF=%d" % (d3.count(b"\r\n"), d3.count(b"\n") - d3.count(b"\r\n")))
for mm in re.finditer(rb".*iso.*", d3):
    print("now:", mm.group().decode("utf-8", "replace"))
