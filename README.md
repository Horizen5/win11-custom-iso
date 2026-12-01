# Win11 26H2 精简镜像工坊

一套把微软原版 Windows 11 26H2（Build 26300）改成**精简、零交互安装、装完即用**的自制 ISO 工程。
全部工作 2026-10 完成，产出两个成品镜像（v10 / v11），本仓库保存的是**脚本、配置、部署载荷和决策文档**，不含镜像本体与微软任何文件。

---

## 这套东西做了什么

分两层，互不越界：

**第一层 —— ISO 层（改 `install.esd` + `boot.wim`，只在装机时跑一次）**

| 类别 | 内容 |
| --- | --- |
| 删应用 | 39 个预装 UWP/appx：Xbox 全家、Teams、Bing、Copilot、OneDrive 推广、GetHelp、反馈中心等 |
| 删功能 | Windows Media Player、Math Recognizer、Hello Face、Steps Recorder |
| 删素材 | 示例图片/音乐/视频、6 组多余壁纸主题（主壁纸 `img0.jpg` 保留） |
| 删 Edge | 浏览器 payload 移除（**保留 WebView2**，否则一堆系统组件会坏）；公共桌面留一个 Edge 安装器 |
| 关 Defender | 策略关闭 + 服务禁用 + 去托盘图标 |
| 服务瘦身 | `SvcHostSplitThresholdInKB` 合并 svchost + 禁用 40 余个服务 |
| 击杀组件 | `CrossDeviceResume`（每次登录 3 秒后按 PID 杀掉） |
| 安装体验 | 跳过 OOBE / 联网检查 / 动态更新；零交互；空密码自动登录；**手动分区**（不碰你的盘） |
| 语言区域 | zh-CN 全套 + 中国时区 + 计算机名 `WIN11` |

**第二层 —— 运行期设置（`tweaks/`，任意已装好的 Win10/Win11 都能跑）**

39 个开关，覆盖任务栏、右键菜单、桌面图标与排列、去快捷方式箭头、去 UAC 盾牌、主题深浅色、通知与建议、开始菜单"推荐"三开关、开始菜单文件夹。
双击 `RUN.cmd`，实测 **0.7 秒**改完，**不重启资源管理器**，开着的文件夹窗口不受影响。

> 两层之间的接缝是 `settings.ini`：ISO 只管"哪些东西根本不该存在"，个人偏好全部剥离到运行期，改 ini 重跑即可，不用重装系统。

---

## 仓库结构

```
.
├── docs/                    # 决策文档（最重要，含全部取舍理由）
│   ├── V10_合并方案与默认设置清单.md    # 两棵维护树合并为一棵的完整方案
│   ├── V10_设置清单_保留与恢复默认.md   # v10：Win10 风格版（13 保留 / 13 恢复默认）
│   ├── V11_设置清单_保留与恢复默认.md   # v11：Win11 原生风格版（11 保留 / 15 恢复默认）+ 成品校验数据
│   └── archive-manifest.md             # 清理前的完整目录清单：25 GB / 3238 文件都去哪了
├── dist/
│   └── Win11_顺手设置_通用版.zip        # tweaks/ 的分发包（内含 4 文件，与源逐字节一致）
│                                      # ⚠️ zip 内中文目录用 GBK 编码，非中文系统解压会乱码，优先用 tweaks/ 散装文件
├── iso/
│   ├── autounattend.xml     # 无人值守应答文件（最终版）：分区、账户、跳过 OOBE、DynamicUpdate 关闭
│   └── variants/            # 分区方案变体：GPT 自动分区版 / MBR 原版（差异在磁盘布局段）
├── oem/                     # $OEM$\$$\Setup\Scripts\ 载荷，装机时由 setup.exe 拉起
│   ├── SetupComplete.cmd    # 进桌面前的入口（SYSTEM 上下文）
│   ├── SetupExtras.ps1      # 516 行主力脚本：删 appx、关服务、清素材、打策略
│   ├── UserTweaks.cmd       # Active Setup，每个新用户首次登录时执行一次
│   └── backup/              # v5 版 SetupExtras.ps1 备份（对照用）
├── inventory/               # 精简前的基线快照（DISM 导出，映像版本 10.0.26300.9457）
│   ├── a_pkg.txt / bw_pkg.txt         # 已安装 + 预置包清单
│   ├── a_feat.txt / bw_feat.txt       # 可选功能清单
│   └── a_sysapps.txt / bw_sysapps.txt # 系统应用清单
│                                      # （a_ = 目标映像，bw_ = boot.wim）
├── tweaks/                  # 「顺手设置」通用包（可独立分发，已打包为 Win11_顺手设置_通用版.zip）
│   ├── RUN.cmd              # 双击入口，负责提权
│   ├── tweaks.ps1           # 873 行，真正写注册表的地方
│   ├── settings.ini         # 39 个开关，1 = 开启 / 0 = 不动
│   └── 说明.md              # 面向普通用户的使用说明与 FAQ
├── http/                    # 客户机内通过宿主 HTTP 服务拉取的应急脚本（诊断 / 修复 / 安全体检）
├── scripts/                 # 构建、自动化、诊断脚本（共 123 个，见下方分类）
├── samples/                 # 三份进程内存采样（同机不同版本的 explorer/StartMenu 占用对比）
├── logs/                    # 构建与精简日志
├── assets/                  # 图标制作脚本与预览（make_ico.py / make_lnk.py / read_lnk.py）
└── shots/                   # 成品桌面与启动画面截图
```

### `scripts/` 分类

| 前缀 / 名称 | 用途 |
| --- | --- |
| `build_custom_iso.ps1`、`build2~5.ps1`、`build26_iso.ps1`、`build_b.sh`、`build_c.sh` | ISO 重封（挂载 → 改 wim → 注入载荷 → oscdimg/mkisofs 打包），按迭代顺序留存 |
| `trim.ps1`、`v5_trim*.ps1`、`v5_services.ps1`、`v5_defender*.ps1`、`v5_sechealth.ps1` | appx / 服务 / Defender 精简 |
| `stage1~4.ps1`、`auto_install.py`、`drive_install.py` | 装机阶段编排 |
| `vm_*.py`、`rfb_*.py`、`vnc_*.py`、`guest_*.py`、`sendcmd.py` | VMware + VNC 自动化：开虚拟机、按键、截屏、审计、批量执行 |
| `bootimg_*.py`、`eltorito*.py`、`checkudf.py`、`checkeltorito.py` | ISO 引导结构分析（El Torito / UDF 桥） |
| `char_test*.py`、`im2~4.py`、`ime_click.py`、`switch_im.py` | 中文输入法自动化（VNC 里点击与输入） |
| 其余 `*2/*3/*4` 后缀脚本 | 迭代过程中的一次性诊断脚本，保留是为了还原试错路径 |

---

## 构建流程

```powershell
# 1. 挂载微软原版 ISO（需自备，本仓库不含）
#    实测基线：Windows 11 26H2 zh-cn 26300.9457

# 2. 解压全树到工作目录
#    iso_root/  ←  ISO 全部内容

# 3. 注入无人值守与载荷
#    autounattend.xml            → ISO 根
#    SetupComplete.cmd           → sources\$OEM$\$$\Setup\Scripts\
#    SetupExtras.ps1             → 同上
#    UserTweaks.cmd              → 同上
#    MicrosoftEdgeSetup.exe      → 同上（Edge 安装器，自备）

# 4. 精简 install.esd（删 appx / 功能 / 素材）
#    见 scripts/trim.ps1、v5_trim2.ps1

# 5. 重封双启 ISO
#    oscdimg -m -o -u2 -udfver102 -bootdata:2#p0,e,betfsboot.com#pEF,e,befisys.bin ...
#    （BIOS + UEFI 双启；只有 BIOS 的早期版本见 build26_iso.ps1）
```

> `install.esd` 超过 4 GB，ISO 必须用 UDF 桥写，否则单文件被截断。这是微软自己打包大 ISO 的同款做法。

---

## 三个版本的关系

| 版本 | 风格 | 差异 |
| --- | --- | --- |
| v9 及以前 | 「顺手版」 | 个人设置直接写死在 ISO 里，装完就是顺手状态 |
| **v10** | Win10 风格 | 个人设置剥离到 `settings.ini`；保留 Win10 完整右键菜单 + 任务栏居左 |
| **v11**（最终） | Win11 原生 | 撤回上一条的两项 Win10 特征，改回 Win11 新式菜单 + 图标居中；其余保持精简 |

成品校验（v11）：

| 项 | 值 |
| --- | --- |
| 体积 | 6,107,396,096 B（5.69 GB） |
| sha256 | `045cbe2d963a7da05f036d09f19f5df47a6943a58c666c2662e6d14bbefb4a2b` |
| 引导 | BIOS（`etfsboot.com`）+ UEFI（`efisys.bin`）双启 |
| `install.esd` | 5,158,205,786 B，sha256 与源**逐字节一致** |
| `boot.wim` | 666,604,679 B，sha256 与源**逐字节一致** |

---

## 值得记下来的几个坑

**1. ISO 打包会"假成功"。** 本机有 Kernel-Power Event 41 硬复位病史（电源/内存超频层面的瞬时掉电）。第一次打 v10 时文件大小完全正常，但**前 16 MB 全是 0**，写进 U 盘直接不引导。
所以每次打完 6 GB 镜像必须做**全文件 sha256 + 头部非零字节检查**，只看体积会被骗过去。

**2. 用 `btoa/atob` 处理中文会炸。** 全程走 `TextEncoder`/`TextDecoder` + `Uint8Array`。

**3. `SetupComplete.cmd` 用 `>> setupcomplete.log` 拉起 PS1 时，cmd 一直持有该文件句柄**，PS1 里每次 `Add-Content` 都会 sharing violation，而 `ErrorActionPreference = SilentlyContinue` 让它静默失败——表现就是"日志里一条 [Extras] 都没有"。解法：PS1 自己另开一个日志文件。

**4. `SetupComplete.cmd` 跑在 SYSTEM 上下文**，往 `HKCU\...\ContentDeliveryManager` 写值写的是 SYSTEM 的 hive，用户桌面根本看不到。这类"写了但无效"的项后来都清掉了。

**5. appx 只在"已安装"里删是不够的**，还要删 provisioned 包，否则新用户首次登录会被重新装上。

**6. `.ps1` 无 BOM 时 PowerShell 5.1 按 ANSI 解码**，一个中文字符就能让整个脚本语法错乱。所有装机载荷强制 **ASCII only**，注释也写英文。

**7. UCPD 拦截用户选择类注册表写入**（2024 年起）。`tweaks.ps1` 的做法：把系统 `reg.exe` 复制成改名副本再调用，UCPD 只按进程文件名做字符串匹配，改名即放行，用完立即删除副本。微软修了这个漏洞后脚本会自动降级为"跳过该项"，不会报错、不会卡住。

**8. 去快捷方式箭头不要指向自定义 `.ico`。** 文件被清理软件干掉后，Windows 会把**整个快捷方式图标**画成黑块，看起来像桌面全黑。正确做法是指向系统自带的 `%systemroot%\system32\imageres.dll,197`（1×1 全透明），文件永远在、索引固定。

**9. 禁用 `WSearch` 会让开始菜单和资源管理器搜索彻底失效；禁用 `VSS` 系列会让还原点与系统备份失效。** v11 沿用了 v9 的禁用清单（用户要求不动），文档里标注为已知取舍。

---

## 这个仓库不含什么

出于体积与版权考虑，以下内容**没有**入库，仅在本机保留过：

| 内容 | 原因 |
| --- | --- |
| `*.iso`（v10 / v11 各 6 GB） | 体积；且内含微软版权文件 |
| `iso_root_v6/`、`iso_root26_v5/`（解压的 ISO 全树，各 5.8 GB） | 同上 |
| `temp/boot_slim.wim`（666 MB）等中间产物 | 可由流程重建 |
| `tools/`（Clash Verge / WinRAR / WizTree / ADK / ImgBurn 安装包） | **第三方商业软件，不随本仓库分发** |
| `MicrosoftEdgeSetup.exe` | 微软官方安装器，请自行从官网获取 |
| 微软原版基础 ISO | 请从微软官方渠道下载 |

想复刻的话：微软原版 ISO + 本仓库的 `autounattend.xml` / `oem/` / `scripts/` + 自备的 oscdimg 即可完整走通。

---

## 实测数据

同机同任务下三版 explorer / StartMenuExperienceHost 内存占用（完整数据在 `samples/`）：

| 采样 | 进程数 | explorer |
| --- | --- | --- |
| 5.csv | 108 | 178.79 MB |
| 6.csv | 116 | 272.57 MB |
| 12.csv | 77 | 236.86 MB |

进程总数从 116 降到 77，主要来自禁用服务与移除联机组件。

---

## 许可

脚本与文档为个人作品，可自由参考。**不含任何微软文件**，使用自制镜像仍需遵守微软的授权条款。
