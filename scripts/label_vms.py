# -*- coding: utf-8 -*-
"""Label the two bench VMs with their measured install times."""
import io, os

jobs = [
    (r"D:\Users\Administrator\Documents\Virtual Machines\Bench_26H2_Shunshou\Bench_26H2_Shunshou.vmx",
     "Bench_26H2_Shunshou [26H2顺手版 安装10.6min]"),
    (r"D:\Users\Administrator\Documents\Virtual Machines\Bench_25H2_Buwangchuxin\Bench_25H2_Buwangchuxin.vmx",
     "Bench_25H2_Buwangchuxin [25H2不忘初心 安装6.6min]"),
]

for path, newname in jobs:
    with io.open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    out = []
    for ln in lines:
        if ln.strip().startswith("displayName"):
            out.append('displayName = "%s"\r\n' % newname)
        else:
            out.append(ln)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.writelines(out)
    print("updated:", path)
    print("   ->", newname)
