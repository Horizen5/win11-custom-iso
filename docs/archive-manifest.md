# 原工作目录归档清单

> 记录时间：2026-12-01 23:00
> 原路径：`D:\iso_build`　总计 **25 GB / 3,238 个文件**
> 本目录已于归档后清空。此文件是"曾经存在什么"的唯一记录，供日后追溯。

---

## 一、顶层文件

| 文件 | 大小 | 说明 | 是否入库 |
| --- | --- | --- | --- |
| `Win11_26H2_v11_20261006.iso` | 6,107,396,096 B | **成品 v11**（Win11 原生风格），sha256 `045cbe2d963a7da05f036d09f19f5df47a6943a58c666c2662e6d14bbefb4a2b` | ❌ 体积 + 微软版权 |
| `Win11_26H2_顺手版_v6_20261006.iso` | 6,107,389,952 B | 早期 v6 顺手版成品，sha256 `E2FF32CC…` | ❌ 同上 |
| `V10_合并方案与默认设置清单.md` | 11,512 B | 两棵维护树合并方案 | ✅ `docs/` |
| `V10_设置清单_保留与恢复默认.md` | 6,113 B | v10 口径（13 保留 / 13 恢复） | ✅ `docs/` |
| `V11_设置清单_保留与恢复默认.md` | 8,477 B | v11 口径（11 保留 / 15 恢复）+ 成品校验 | ✅ `docs/` |
| `Win11_顺手设置_通用版.zip` | 23,828 B | 通用设置包分发包（内含 4 文件，与 `tweaks/` 逐字节一致） | ✅ `dist/` |
| `12.csv` / `5.csv` / `6.csv` | 2,070 / 2,874 / 3,115 B | 进程内存采样 | ✅ `samples/` |
| `_t.log` | 3,016 B | 构建过程日志 | ✅ `logs/` |
| `blank.ico` | 286,790 B | 早期用于替换快捷方式箭头的空白图标，**v11 已废弃**（改用 `imageres.dll,197`） | ❌ 已废弃 |
| `efisys.bin` | 1,474,560 B | UEFI El Torito 引导镜像，**微软原版文件** | ❌ 微软版权 |
| `etfsboot.com` | 4,096 B | BIOS El Torito 引导扇区，**微软原版文件** | ❌ 微软版权 |

---

## 二、目录汇总

| 目录 | 大小 | 文件数 | 说明 | 处理 |
| --- | --- | --- | --- | --- |
| `iso_root_v6/` | 5,822 MB | 1,048 | 顺手版解压全树（含 `sources/$OEM$/$$/Setup/Scripts/` 载荷与 `autounattend.xml`） | ❌ 微软版权，载荷已单独抽取 |
| `iso_root26_v5/` | 5,821 MB | 1,062 | 旧版（纯净版）解压全树 | ❌ 同上 |
| `temp/` | 1,289 MB | 60 | 中间产物：`boot_slim.wim`（666 MB）、`backup_20261003/`、DISM 清单导出 | ⚠️ 清单已入 `inventory/`，其余弃 |
| `shots/` | 160 MB | 760 | 760 张调试截图（VNC 抓图、审计、启动对比） | ⚠️ 仅留 3 张代表性截图 |
| `tools/` | 261 MB | 142 | 第三方软件安装包：Clash Verge、Everything、WinRAR、WiseCare、WizTree、HiBit Uninstaller、ADK、ImgBurn、NirCmd、oscdimg | ❌ 商业软件版权 |
| `scripts/` | 7 MB | 123 | 构建 / 精简 / 自动化 / 诊断脚本 | ✅ 全量入 `scripts/` |
| `tweaks/` | 1 MB | 6 | 通用设置包源文件 | ✅ 全量入 `tweaks/` |
| `http/` | 1 MB | 6 | 客户机应急脚本 | ✅ 全量入 `http/` |
| `icon/` | 1 MB | 17 | 图标制作脚本与预览 | ✅ 脚本与预览入 `assets/` |
| `work/` | 1 MB | 1 | `v5_trim.log` | ✅ 入 `logs/` |
| `mount/` `mountchk/` `mountpro/` | 0 | 0 | DISM 挂载点，已卸载 | — 空目录 |

---

## 三、从 `iso_root_v6` 抽出的自定义资产

这两个位置是**唯一存有工程成品的副本**，已完整抽到本仓库：

```
iso_root_v6/autounattend.xml
  → iso/autounattend.xml

iso_root_v6/sources/$OEM$/$$/Setup/Scripts/
  ├── SetupComplete.cmd  (5,272 B,  75 行)
  ├── SetupExtras.ps1    (25,931 B, 516 行)
  ├── UserTweaks.cmd     (7,755 B, 138 行)
  └── MicrosoftEdgeSetup.exe  (2,002,160 B, 微软官方安装器，未入库)
  → oem/
```

---

## 四、删除后如何重建

| 缺什么 | 怎么补 |
| --- | --- |
| 微软基础 ISO | 从微软官网下载 Windows 11 26H2 zh-cn（实测基线 Build **26300.9457**） |
| 无人值守 + 载荷 | 本仓库 `iso/` + `oem/` |
| 精简逻辑 | 本仓库 `scripts/trim.ps1`、`v5_trim2.ps1`、`inventory/` 下的基线清单用来核对删了哪些 |
| 重封工具 | `oscdimg.exe`（Windows ADK 自带，免费）或 `mkisofs`（VMware 自带） |
| Edge 安装器 | 微软官网 `MicrosoftEdgeSetup.exe` |
| 第三方工具（WinRAR 等） | 各自官网，本仓库不转载 |

**成品 ISO 的 sha256 已记录在上表**，日后重新构建可用它判断是否得到同样的产物（注意：oscdimg 输出受时间戳影响，哈希不保证可复现）。

---

## 五、清空原因

原目录占用 25 GB，其中约 24 GB 是两份成品镜像、两份解压全树和中间 WIM。
工程的可复用部分（脚本、配置、文档、清单）合计不到 6 MB，已全部入本仓库。
镜像本体属于一次性产物，需要时可依上表重建，故不再本地保留。
