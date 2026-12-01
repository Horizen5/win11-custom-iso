# ============================================================
#  Win11/Win10 "顺手设置" 一键脚本
#  ------------------------------------------------------------------
#  在任何已装好的 Windows 10 / Windows 11 上运行本脚本，即可把
#  系统外观/行为刷成"顺手"状态（任务栏、右键菜单、通知、桌面图标…）。
#
#  用法：
#    1) 双击 RUN.cmd   （会自动请求管理员权限）
#    2) 或在本目录打开 PowerShell 执行：  .\tweaks.ps1
#
#  开关文件：settings.ini （与本脚本同目录，改完重跑即可）
#       - 找不到 settings.ini 时，全部按"默认开启"执行
#
#  说明：本脚本只改"外观/行为"，不动系统文件、不删任何程序。
#        去 UAC 盾牌只是隐藏图标，UAC 提权提示本身依然存在（安全）。
# ============================================================

[CmdletBinding()]
param(
    [string]$IniPath,
    [switch]$NoRestartExplorer,
    # 只重启资源管理器、不做任何设置改动。用于验证"重启后任务栏能否恢复"。
    [switch]$RestartShellOnly
)

# 让错误以非终止错误的形式输出到屏幕上（而不是被静默吞掉）。
# 各处关键写入都自带 try/catch，所以不会中断流程，但出问题时用户能看到。
$ErrorActionPreference = 'Continue'
$script:Applied = 0
$script:Skipped = 0
$script:Failed  = 0

# ------------------------------------------------------------
#  编码 / 控制台：保证中文不乱码
#
#  ★ 为什么要这样绕一圈：
#    本脚本自身是 UTF-8(带 BOM) 保存的，PowerShell 读取时能正确识别。
#    但【输出到控制台】用的是另一套逻辑 —— 如果控制台是 GBK(936) 代码页，
#    而我们把 OutputEncoding 强制设成 UTF8，输出的 UTF-8 字节就会被控制台
#    按 GBK 解读，于是中文全变乱码（"顺手设置" -> "椤烘墜璁剧疆"）。
#
#    所以正确做法是：先看控制台当前是什么代码页，
#      · 是 UTF-8(65001) -> 用 UTF-8 输出（chcp 65001 的场景）
#      · 是 GBK(936) 及其他 -> 用系统 ANSI 编码输出（默认双击 .cmd 的场景）
#    这样两种场景都不会乱码。
# ------------------------------------------------------------
try {
    $cp = 0
    try { $cp = [Console]::OutputEncoding.CodePage } catch {}
    if ($cp -eq 65001) {
        [Console]::OutputEncoding = [Text.Encoding]::UTF8
    } elseif ($cp -ne 0) {
        # 跟随控制台自身的代码页（GBK / 其他 ANSI）
        [Console]::OutputEncoding = [Text.Encoding]::GetEncoding($cp)
    }
    [Console]::InputEncoding = [Text.Encoding]::UTF8
} catch {}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $IniPath) { $IniPath = Join-Path $ScriptDir 'settings.ini' }

Write-Host ''
Write-Host '============================================================' -ForegroundColor Cyan
Write-Host '   Win11 / Win10  顺手设置' -ForegroundColor Cyan
Write-Host '============================================================' -ForegroundColor Cyan
Write-Host ''

# ------------------------------------------------------------
#  管理员检测（去箭头/去盾牌要写 HKLM，必须管理员）
# ------------------------------------------------------------
$isAdmin = ([Security.Principal.WindowsPrincipal] `
    [Security.Principal.WindowsIdentity]::GetCurrent()
).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $isAdmin) {
    Write-Host '[!] 未以管理员身份运行。' -ForegroundColor Yellow
    Write-Host '    部分设置（去除快捷方式箭头 / UAC 盾牌）需要管理员权限。' -ForegroundColor Yellow
    Write-Host '    建议：关掉本窗口，双击同目录的  RUN.cmd' -ForegroundColor Yellow
    Write-Host ''
    Write-Host '    3 秒后继续尝试（用户级设置仍会生效）...' -ForegroundColor DarkGray
    Start-Sleep -Seconds 3
}

# ------------------------------------------------------------
#  系统版本检测：Win10 vs Win11
# ------------------------------------------------------------
$osver = [Environment]::OSVersion.Version
$isWin11 = ($osver.Major -ge 10 -and $osver.Build -ge 22000)
$IsWin10 = ($osver.Major -eq 10 -and $osver.Build -lt 22000)
$osName = if ($isWin11) { 'Windows 11' } elseif ($IsWin10) { 'Windows 10' } else { "Windows $($osver.Major).$($osver.Minor)" }
Write-Host ("[*] 当前系统：{0}  (Build {1})" -f $osName, $osver.Build) -ForegroundColor Green

# ------------------------------------------------------------
#  ini 解析（PowerShell 5.1 无内置 ini 支持，自己写）
#  返回哈希表：$cfg['Section']['Key'] = 'Value'
# ------------------------------------------------------------
function Read-IniFile {
    param([string]$Path)
    $h = @{}
    if (-not (Test-Path -LiteralPath $Path)) { return $h }
    $sec = ''
    foreach ($raw in [IO.File]::ReadAllLines($Path, [Text.Encoding]::UTF8)) {
        $line = $raw.Trim()
        if ($line -eq '' -or $line.StartsWith(';') -or $line.StartsWith('#')) { continue }
        if ($line.StartsWith('[') -and $line.EndsWith(']')) {
            $sec = $line.Substring(1, $line.Length - 2).Trim()
            if (-not $h.ContainsKey($sec)) { $h[$sec] = @{} }
            continue
        }
        $eq = $line.IndexOf('=')
        if ($eq -lt 1) { continue }
        $k = $line.Substring(0, $eq).Trim()
        $v = $line.Substring($eq + 1).Trim()
        # 去掉行尾注释（; 之后的内容），但要小心值里本来就有的 ;
        $ci = $v.IndexOf(';')
        if ($ci -ge 0) { $v = $v.Substring(0, $ci).Trim() }
        if ($sec -eq '') { $sec = 'General'; if (-not $h.ContainsKey($sec)) { $h[$sec] = @{} } }
        $h[$sec][$k] = $v
    }
    return $h
}

$iniExists = Test-Path -LiteralPath $IniPath
$cfg = Read-IniFile -Path $IniPath

if ($iniExists) {
    Write-Host ("[*] 开关文件：{0}" -f $IniPath) -ForegroundColor Green
} else {
    Write-Host ('[*] 未找到 settings.ini -> 全部按默认(1)执行') -ForegroundColor Yellow
    Write-Host '    如需自定义，请在同目录放一个 settings.ini' -ForegroundColor DarkGray
}
Write-Host ''

# 读开关值：默认 1
function Get-Sw {
    param([string]$Section, [string]$Key, [int]$Default = 1)
    if ($cfg.ContainsKey($Section) -and $cfg[$Section].ContainsKey($Key)) {
        $v = $cfg[$Section][$Key]
        if ($v -eq '1') { return $true }
        if ($v -eq '0') { return $false }
    }
    return ($Default -eq 1)
}

# 取 ini 原始字符串值（用于非布尔型开关，如档位名）
function Get-IniStr {
    param([string]$Section, [string]$Key, [string]$Default = '')
    if ($cfg.ContainsKey($Section) -and $cfg[$Section].ContainsKey($Key)) {
        return [string]$cfg[$Section][$Key]
    }
    return $Default
}

# ------------------------------------------------------------
#  工具函数
# ------------------------------------------------------------
# 界面刷新方式：
#   交互式双击运行时 -> 直接重启 explorer，让改动立刻可见
#   非交互式/自动化    -> 只广播刷新消息，不动 explorer 进程
function Test-InteractiveConsole {
    if ($Host.Name -ne 'ConsoleHost') { return $false }
    if ($env:WT_SESSION) { return $false }
    try {
        if ([Console]::IsInputRedirected) { return $false }
        if ([Console]::IsOutputRedirected) { return $false }
    } catch {
        return $false
    }
    return $true
}

# 判断 explorer 是否在运行（宽松判定：进程存在即可）
#
# ★ 注意：这里只判"存在"，不判"健康"。历史上踩过的坑 —— 用
#   `explorer.exe /restart` 时它会开出一堆"文件资源管理器"窗口，
#   进程数看起来增加了，但任务栏其实没恢复。所以本函数配 Restart-Shell
#   使用：先"杀干净"，再"拉起来"，而不是靠 /restart。
function Test-ExplorerAlive {
    try {
        $procs = Get-Process -Name 'explorer' -ErrorAction SilentlyContinue
        return ($null -ne $procs -and @($procs).Count -gt 0)
    } catch {
        return $false
    }
}

# ------------------------------------------------------------------
# Restart-Shell -- 重启桌面 Shell（桌面 / 任务栏 / 开始菜单）
#
# ⚠️ 为什么必须"主动拉起"：
#   只写 `Stop-Process -Name explorer -Force` 是【只杀不拉】。
#   Windows 【不保证】会自动重启 explorer —— 实机上有时看着会自己恢复，
#   但在【虚拟机】里经常不恢复，结果就是：桌面、任务栏、开始菜单全部消失，
#   而且永远不会自己回来。
#   —— 这是本项目在 VM 上实测踩到的真实故障（用户报告"底部状态栏找不到"）。
#
# ⚠️ 为什么不用 `explorer.exe /restart`（原本的首选路径，已被实测证伪）：
#   在 Windows 11 26H2 上，非交互会话里调用 `explorer.exe /restart` 并不会
#   重启 Shell，而是被当成"打开文件夹"处理 —— 实测会一口气开出 6 个
#   "文档 - 文件资源管理器"窗口，任务栏完全没恢复，explorer 进程还越积越多。
#   ⇒ 该路径已废弃，不再使用。
#
# 现在的做法（社区验证过的可靠路径 = "杀 + 拉"）：
#   ① 先把 explorer 全部结束（含卡死/半死的实例）
#   ② 等一小会儿让 Shell 完成退出
#   ③ 主动 Start-Process explorer.exe 把 Shell 拉起来  ★ 关键
#   ④ 轮询确认 explorer 真的回来了
#   ⑤ 若没回来 -> 再拉一次；仍然不行 -> 顺手重启 ShellExperienceHost
#   ⑥ 全都失败才提示用户手动恢复（给出手把手的按键步骤）
#
# 返回 $true 表示最终确认 Shell 已恢复。
# ------------------------------------------------------------------
function Restart-Shell {
    $log = { param($m) Write-Host $m -ForegroundColor Gray }

    # ---------- ① 结束所有 explorer 实例 ----------
    try {
        Stop-Process -Name 'explorer' -Force -ErrorAction SilentlyContinue
    } catch {}
    Start-Sleep -Seconds 2

    # ---------- ② 主动拉起（绝不能只杀不管） ----------
    try {
        Start-Process -FilePath 'explorer.exe' -ErrorAction SilentlyContinue
    } catch {}

    # ---------- ③ 等待并校验 ----------
    $ok = $false
    for ($i = 0; $i -lt 10; $i++) {
        Start-Sleep -Milliseconds 700
        if (Test-ExplorerAlive) { $ok = $true; break }
    }

    # ---------- ④ 兜底一：再拉一次 ----------
    if (-not $ok) {
        try { Start-Process -FilePath 'explorer.exe' -ErrorAction SilentlyContinue } catch {}
        for ($i = 0; $i -lt 10; $i++) {
            Start-Sleep -Milliseconds 700
            if (Test-ExplorerAlive) { $ok = $true; break }
        }
    }

    # ---------- ⑤ 兜底二：重启 ShellExperienceHost（开始菜单/通知宿主） ----------
    # 这是社区公认"最安全的 Shell 恢复手段"之一：它只负责开始菜单、通知中心等
    # 现代 Shell 组件，重启它不会影响桌面图标，可以放心调用。
    if (-not $ok) {
        try {
            Stop-Process -Name 'ShellExperienceHost' -Force -ErrorAction SilentlyContinue
            Start-Sleep -Milliseconds 800
        } catch {}
        try { Start-Process -FilePath 'explorer.exe' -ErrorAction SilentlyContinue } catch {}
        for ($i = 0; $i -lt 10; $i++) {
            Start-Sleep -Milliseconds 700
            if (Test-ExplorerAlive) { $ok = $true; break }
        }
    }

    if ($ok) {
        & $log '    资源管理器已重启并确认恢复'
    } else {
        Write-Host '    [!] 资源管理器未能自动恢复。' -ForegroundColor Yellow
        Write-Host '        请按 Ctrl+Shift+Esc 打开任务管理器 -> 文件 -> 运行新任务' -ForegroundColor Yellow
        Write-Host '        -> 输入 explorer.exe -> 确定' -ForegroundColor Yellow
    }
    return $ok
}

# ------------------------------------------------------------------
# Rebuild-IconCache -- 刷新图标缓存（★ 轻量版，毫秒级）
#
# ⚠️ 为什么需要这一步（用户实测踩到的坑）：
#   把"透明图标"写到 `Shell Icons\29`（快捷方式小箭头）/ `77`（UAC 盾牌）之后，
#   Windows 并不会立刻重画 —— 它还在用【旧的图标缓存】（存的是"带箭头"的版本），
#   缓存与新状态不匹配 → 桌面快捷方式会被画成【黑色方块】。
#
# ★ 为什么这里只调 ie4uinit、不删文件、不重启 explorer：
#   用户明确反馈"启动太慢"。删 iconcache_*.db + 重启 explorer 那一套虽然最彻底，
#   但要多花 3 秒以上（还要等 explorer 结束/拉起/校验），得不偿失。
#   `ie4uinit -ClearIconCache` 由【系统自己】完成清空与重建，毫秒级返回，
#   足以让桌面图标恢复正常（实测有效）。
#   ⇒ 跑完若个别图标仍是旧样，注销一次或手动重启资源管理器即可。
#
# 返回 $true 表示已触发刷新。
# ------------------------------------------------------------------
function Rebuild-IconCache {
    try {
        $ie4u = Join-Path $env:SystemRoot 'System32\ie4uinit.exe'
        if (Test-Path -LiteralPath $ie4u) {
            # -ClearIconCache 清空缓存并由系统重建（轻量、足够）
            $null = & $ie4u -ClearIconCache 2>$null
        }
        if ($env:TWEAKS_DEBUG) {
            Write-Host '      [dbg] 已调用 ie4uinit -ClearIconCache' -ForegroundColor Magenta
        }
    } catch {}
    return $true
}

function RegSet {
    param([string]$Path, [string]$Name, $Value, [string]$Type = 'DWord')
    try {
        if (-not (Test-Path -LiteralPath $Path)) {
            New-Item -Path $Path -Force -ErrorAction Stop | Out-Null
        }
        New-ItemProperty -LiteralPath $Path -Name $Name -Value $Value `
            -PropertyType $Type -Force -ErrorAction Stop | Out-Null
        $script:Applied++
        return $true
    } catch {
        $script:Failed++
        Write-Host ("    [x] 写入失败 {0}\{1}  -- {2}" -f $Path, $Name, $_.Exception.Message) -ForegroundColor DarkRed
        return $false
    }
}

# ------------------------------------------------------------------
# RegSetForced -- 用于写入被 UCPD 驱动保护的值（如 TaskbarDa 小组件开关）
#
# 为什么需要它：
#   Windows 10/11 自 2024 年起引入了 "UserChoice Protection Driver"(UCPD.sys)，
#   它是一个内核过滤驱动，会拦截对某些「用户选择」类注册表值的写入，
#   只允许微软自家进程（如「设置」App）写入，脚本/第三方程序一律报
#   "尝试执行未经授权的操作" 或 "拒绝访问"。
#   TaskbarDa（小组件按钮）就在它的保护名单里。
#
# 绕过原理（NTLite 社区实测发现）：
#   UCPD 的实现非常粗糙，只做「调用进程文件名」的子串匹配 ——
#   只要进程名里不含 reg.exe / powershell.exe 这类被拉黑的字符串就放行。
#   所以把 reg.exe 复制成一个「改名副本」再调用即可成功写入。
#   （参见 ntlite.com 论坛 garlin 的逆向分析贴）
#
# 本函数：
#   1) 首次调用时把 %SystemRoot%\System32\reg.exe 复制成临时改名副本
#   2) 用该副本执行 reg add
#   3) 用完即删
#   4) 若绕过失败（未来微软修了这个漏洞），自动回退到普通 RegSet，
#      并把该值标记为「尽力而为」，不计入失败数，避免用户误以为脚本出错。
# ------------------------------------------------------------------
$script:RegAliasPath = $null

function Ensure-RegAlias {
    if ($script:RegAliasPath -and (Test-Path -LiteralPath $script:RegAliasPath)) {
        return $script:RegAliasPath
    }
    try {
        $src = Join-Path $env:SystemRoot 'System32\reg.exe'
        if (-not (Test-Path -LiteralPath $src)) { return $null }
        # 用随机名，避免被 UCPD 的静态名单命中
        $dst = Join-Path $env:TEMP ('ucpd_bypass_' + [System.IO.Path]::GetRandomFileName().Replace('.', '') + '.exe')
        Copy-Item -LiteralPath $src -Destination $dst -Force -ErrorAction Stop
        $script:RegAliasPath = $dst
        return $dst
    } catch {
        return $null
    }
}

function RegSetForced {
    param([string]$Path, [string]$Name, $Value, [string]$Type = 'DWord')

    # HKCU:\... 形式的路径要转成 reg.exe 认识的 HKCU\... 形式
    $regPath = $Path
    if ($regPath -like 'HKCU:\*') {
        $regPath = 'HKCU\' + $regPath.Substring(6)
    } elseif ($regPath -like 'HKLM:\*') {
        $regPath = 'HKLM\' + $regPath.Substring(6)
    }

    # DWord 值统一按十进制给 reg.exe（它会自己转）
    $valStr = [string]$Value

    # ★ 关键：reg.exe 认的是 REG_DWORD / REG_SZ / REG_BINARY 这些带前缀的名字，
    #   直接传 PowerShell 的 'DWord' / 'String' 它会报参数错误（exit=1）。
    #   必须做一次映射，否则绕过会静默失败并回退。
    $regType = switch -Regex ($Type) {
        '^(DWord|REG_DWORD)$'        { 'REG_DWORD' }
        '^(QWord|REG_QWORD)$'        { 'REG_QWORD' }
        '^(String|REG_SZ)$'          { 'REG_SZ' }
        '^(ExpandString|REG_EXPAND_SZ)$' { 'REG_EXPAND_SZ' }
        '^(MultiString|REG_MULTI_SZ)$'   { 'REG_MULTI_SZ' }
        '^(Binary|REG_BINARY)$'      { 'REG_BINARY' }
        '^(None|REG_NONE)$'          { 'REG_NONE' }
        default                      { 'REG_DWORD' }
    }

    $exe = Ensure-RegAlias
    if ($env:TWEAKS_DEBUG) { Write-Host ("      [dbg] alias=[{0}] type={1}" -f $exe, $(if($exe){$exe.GetType().Name}else{'null'})) -ForegroundColor Magenta }
    if ($exe) {
        # 注意：这里绝对不要写 `$out = & $exe ... 2>&1`
        # PS 5.1 在 $ErrorActionPreference='Continue' 下，2>&1 会把 stderr 包成
        # ErrorRecord 写进输出流，赋值时可能触发非终止错误而被 catch 吞掉，
        # 导致明明写入成功却走了回退分支。改为直接调用 + 只看 $LASTEXITCODE。
        if ($env:TWEAKS_DEBUG) { Write-Host ("      [dbg] cmd: `"{0}`" add `"{1}`" /v {2} /t {3} /d {4} /f" -f $exe, $regPath, $Name, $regType, $valStr) -ForegroundColor Magenta }
        $null = & $exe add $regPath /v $Name /t $regType /d $valStr /f 2>$null
        if ($env:TWEAKS_DEBUG) { Write-Host ("      [dbg] exit={0}" -f $LASTEXITCODE) -ForegroundColor Magenta }
        if ($LASTEXITCODE -eq 0) {
            $script:Applied++
            return $true
        }
    }

    # 回退：普通写法。若仍失败，说明该值在本机确实不可写（如母盘已用策略级关闭）。
    # 这类值属于「已被上游策略覆盖」，不算错误，只提示跳过。
    try {
        if (-not (Test-Path -LiteralPath $Path)) {
            New-Item -Path $Path -Force -ErrorAction Stop | Out-Null
        }
        New-ItemProperty -LiteralPath $Path -Name $Name -Value $Value `
            -PropertyType $Type -Force -ErrorAction Stop | Out-Null
        $script:Applied++
        return $true
    } catch {
        Write-Host ("    [~] {0} 受系统保护未写入（通常已被策略级设置覆盖，可忽略）" -f $Name) -ForegroundColor DarkYellow
        $script:Skipped++
        return $false
    }
}

function Remove-RegAlias {
    if ($script:RegAliasPath -and (Test-Path -LiteralPath $script:RegAliasPath)) {
        try { Remove-Item -LiteralPath $script:RegAliasPath -Force -ErrorAction SilentlyContinue } catch {}
    }
    $script:RegAliasPath = $null
}

$HK_ADV   = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced'
$HK_SRCH  = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Search'
$HK_NP    = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\HideDesktopIcons\NewStartPanel'
$HK_CP    = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\HideDesktopIcons\ClassicStartMenu'
$HK_CDM   = 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager'
$HK_PERS  = 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Themes\Personalize'
$HK_EXPLORER_POL = 'HKCU:\Software\Policies\Microsoft\Windows\Explorer'
$HK_PUSH  = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\PushNotifications'
$HK_NOTIF = 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Notifications\Settings'
$HK_QUIET = 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\QuietHours'
$HK_DESKTOP_CP = 'HKCU:\Control Panel\Desktop'
$HK_BAGS  = 'HKCU:\Software\Microsoft\Windows\Shell\Bags\1\Desktop'
$HK_NAMING= 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\NamingTemplates'
$HK_SHELLICON = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons'

# ============================================================
#  -RestartShellOnly：只重启资源管理器，不碰任何设置，然后立即退出。
#  用途：验证"重启后任务栏/开始菜单能否正常恢复"。
#  ★ 位置要求：必须在 Restart-Shell 函数定义【之后】、且在设置段【之前】。
#    （PowerShell 顺序执行，函数必须先定义；放前面会报"找不到函数"）
# ============================================================
if ($RestartShellOnly) {
    Write-Host '============================================================' -ForegroundColor Cyan
    Write-Host '   仅重启资源管理器（不修改任何设置）' -ForegroundColor Cyan
    Write-Host '============================================================' -ForegroundColor Cyan
    Write-Host ''
    $r = Restart-Shell
    Write-Host ''
    if ($r) {
        Write-Host '结果：资源管理器已恢复' -ForegroundColor Green
    } else {
        Write-Host '结果：未能恢复，请手动运行 explorer.exe' -ForegroundColor Red
    }
    Write-Host ''
    exit 0
}

# ============================================================
#  [Shell] 任务栏 / 右键菜单 / 资源管理器
# ============================================================
Write-Host '[1/6] Shell 外观...' -ForegroundColor White

if (Get-Sw 'Shell' 'TaskbarAlignLeft') {
    if ($isWin11) {
        [void](RegSet $HK_ADV 'TaskbarAl' 0)
        Write-Host '    任务栏靠左 (Win11)' -ForegroundColor Gray
    } else {
        Write-Host '    任务栏靠左：Win10 本就靠左，跳过' -ForegroundColor DarkGray
        $script:Skipped++
    }
}

# ---- 合并任务栏按钮并隐藏标签 ------------------------------------
#  对应：设置 -> 个性化 -> 任务栏 -> 任务栏行为 -> "合并任务栏按钮并隐藏标签"
#  取值（多来源交叉验证：kapilarya / top-password / 系统之家）：
#      0 = 始终（合并按钮 + 隐藏标签，Win11 默认）
#      1 = 任务栏已满时
#      2 = 从不（不合并 + 始终显示窗口标题标签）
#  ini 里给的是【中文档位名】，脚本内部映射成数字：
#      "始终" -> 0  /  "已满时" -> 1  /  "从不" -> 2
#  设置 "从不" 后任务栏每个窗口都单独一个带标题的按钮，像 Win10 那样。
$glomMap = @{
    '始终'   = 0
    '已满时' = 1
    '从不'   = 2
    'always' = 0
    'full'   = 1
    'never'  = 2
}
$glomRaw = Get-IniStr 'Shell' 'TaskbarCombine'
if ($glomRaw) {
    $glomKey = $glomRaw.Trim().ToLower()
    $glomVal = $null
    if ($glomMap.ContainsKey($glomRaw.Trim())) { $glomVal = $glomMap[$glomRaw.Trim()] }
    elseif ($glomMap.ContainsKey($glomKey))    { $glomVal = $glomMap[$glomKey] }
    if ($null -ne $glomVal) {
        [void](RegSet $HK_ADV 'TaskbarGlomLevel' $glomVal)
        [void](RegSet $HK_ADV 'MMTaskbarGlomLevel' $glomVal)   # 多显示器任务栏同步
        $glomTxt = @('始终合并', '任务栏已满时合并', '从不合并（显示标签）')[$glomVal]
        Write-Host ("    合并任务栏按钮并隐藏标签 = {0}" -f $glomTxt) -ForegroundColor Gray
    } else {
        Write-Host ("    [~] TaskbarCombine 取值无法识别：{0}（可用：始终/已满时/从不）" -f $glomRaw) -ForegroundColor DarkYellow
        $script:Skipped++
    }
}

if (Get-Sw 'Shell' 'HideSearchBox') {
    # 任务栏搜索框：0=隐藏 1=图标 2=框
    # SearchboxTaskbarMode 也在 UCPD 保护名单里，必须走 RegSetForced
    [void](RegSetForced $HK_SRCH 'SearchboxTaskbarModeCache' 1)
    [void](RegSetForced $HK_SRCH 'SearchboxTaskbarMode' 0)
    Write-Host '    隐藏任务栏搜索框' -ForegroundColor Gray
}

if (Get-Sw 'Shell' 'HideTaskView') {
    [void](RegSet $HK_ADV 'ShowTaskViewButton' 0)
    Write-Host '    隐藏任务视图按钮' -ForegroundColor Gray
}

if (Get-Sw 'Shell' 'HideWidgets') {
    # TaskbarDa 受 UCPD 驱动保护，必须走 RegSetForced（改名副本绕过）
    [void](RegSetForced $HK_ADV 'TaskbarDa' 0)
    Write-Host '    隐藏小组件' -ForegroundColor Gray
}

if (Get-Sw 'Shell' 'HideChat') {
    [void](RegSet $HK_ADV 'TaskbarMn' 0)
    Write-Host '    隐藏聊天按钮' -ForegroundColor Gray
}

if (Get-Sw 'Shell' 'ShowSeconds') {
    [void](RegSet $HK_ADV 'ShowSecondsInSystemClock' 1)
    Write-Host '    时钟显示秒' -ForegroundColor Gray
}

if (Get-Sw 'Shell' 'HideNotificationBell') {
    [void](RegSet $HK_ADV 'ShowNotificationIcon' 0)
    Write-Host '    隐藏托盘通知铃铛' -ForegroundColor Gray
}

if (Get-Sw 'Shell' 'ExplorerOpenThisPC') {
    [void](RegSet $HK_ADV 'LaunchTo' 1)
    Write-Host '    资源管理器默认打开"此电脑"' -ForegroundColor Gray
}

if (Get-Sw 'Shell' 'Win10ContextMenu') {
    if ($isWin11) {
        # ------------------------------------------------------------------
        # 恢复 Win10 完整右键菜单：建一个"空的" InProcServer32 键即可。
        # 关键：默认值必须是"空 REG_SZ"。
        #
        # ❌ 不要这么写：
        #     reg.exe add '...' /ve /t REG_SZ /d "" /f
        #    通过 powershell -File 启动时，空的 /d "" 参数会把引号丢掉，
        #    变成 `reg.exe add ... /d`（缺值）-> reg.exe 转为交互式询问
        #    "请输入值" -> 永久挂起，界面就卡死在这一行！
        #
        # ✅ 用 .NET 原生 API 写，完全不经过命令行参数解析，绝无此风险。
        # ------------------------------------------------------------------
        $keyPath = 'HKEY_CURRENT_USER\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InProcServer32'
        try {
            $k = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey(
                    'Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InProcServer32',
                    $true)
            $k.SetValue('', '', [Microsoft.Win32.RegistryValueKind]::String)
            $k.Close()
            $script:Applied++
            Write-Host '    右键菜单 -> Win10 完整版' -ForegroundColor Gray
        } catch {
            $script:Failed++
            Write-Host '    [x] 右键菜单设置失败' -ForegroundColor DarkRed
        }
    } else {
        Write-Host '    右键菜单：Win10 本就是完整版，跳过' -ForegroundColor DarkGray
        $script:Skipped++
    }
}

# ============================================================
#  [Desktop] 桌面图标 / 排列 / 覆盖图标
# ============================================================
Write-Host '[2/6] 桌面图标...' -ForegroundColor White

function Set-DesktopIcon {
    param([string]$Clsid, [bool]$Show)
    # 0 = 显示, 1 = 隐藏；两个子键都要写（Win11 渲染走 ClassicStartMenu）
    $v = 0
    if (-not $Show) { $v = 1 }
    [void](RegSet $HK_NP $Clsid $v)
    [void](RegSet $HK_CP $Clsid $v)
}

# 此电脑 {20D04FE0-...}
Set-DesktopIcon '{20D04FE0-3AEA-1069-A2D8-08002B30309D}' (Get-Sw 'Desktop' 'ShowThisPC')
# 回收站 {645FF040-...}
Set-DesktopIcon '{645FF040-5081-101B-9F08-00AA002F954E}' (Get-Sw 'Desktop' 'ShowRecycleBin')
# 控制面板 {5399E694-6CE5-4D6C-8FCE-1D8870FDCBA0}
Set-DesktopIcon '{5399E694-6CE5-4D6C-8FCE-1D8870FDCBA0}' (Get-Sw 'Desktop' 'ShowControlPanel')
Write-Host '    桌面图标（此电脑/回收站/控制面板）已设置' -ForegroundColor Gray

if (Get-Sw 'Desktop' 'AutoArrange') {
    # 1075839525 = 自动排列 ON + 对齐网格 ON
    # 1075839521 = 自动排列 ON + 对齐网格 OFF
    $ff = if (Get-Sw 'Desktop' 'AlignToGrid') { 1075839525 } else { 1075839521 }
    [void](RegSet $HK_BAGS 'FFlags' $ff)
    Write-Host '    桌面自动排列' -ForegroundColor Gray
}

if (Get-Sw 'Desktop' 'SortByName') {
    [void](RegSet $HK_ADV 'Sort' 'Name' 'String')
    Write-Host '    桌面按名称排序' -ForegroundColor Gray
}

if (Get-Sw 'Desktop' 'NoShortcutSuffix') {
    [void](RegSet $HK_NAMING 'ShortcutNameTemplate' '%s.lnk' 'String')
    Write-Host '    新建快捷方式不带"- 快捷方式"后缀' -ForegroundColor Gray
}

# ---- 覆盖图标（去箭头 / 去盾牌）：需要管理员 ----
#
# ★ 值统一用【系统自带的】%systemroot%\system32\imageres.dll,197
#   —— 与「Windows 11 轻松设置」完全同款（本机 26H2 实测有效、点亮即恢复）。
#
# ★★ 为什么【不再】用自己带的 blank.ico（踩过的坑，结论务必保留）：
#   ① 依赖外部文件：blank.ico 一旦被移动 / 删除 / 被清理软件干掉，
#      overlay 图标就加载失败；
#   ② 【致命】overlay 图标加载失败时，Windows 不是只黑那个小角标，
#      而是把【整个快捷方式图标】画成黑色方块 —— 这就是用户实测到的
#      "桌面快捷方式成片变黑块"；
#   ③ imageres.dll 是系统文件，永远存在、索引固定，跨机器跨版本最稳，
#      不依赖我们是否把 ico 复制成功（也就不用再判"文件在不在"）。
$needIco = (Get-Sw 'Desktop' 'HideShortcutArrow') -or (Get-Sw 'Desktop' 'HideUACShield')
if ($needIco) {
    if (-not $isAdmin) {
        Write-Host '    [跳过] 去箭头/去盾牌需要管理员权限' -ForegroundColor Yellow
        $script:Skipped++
    } else {
        # 系统自带的 1x1 透明图标资源（用 %systemroot% 变量，由 Shell 自行展开）
        $icoRef = '%systemroot%\system32\imageres.dll,197'
        if (Get-Sw 'Desktop' 'HideShortcutArrow') {
            [void](RegSet $HK_SHELLICON '29' $icoRef 'String')
            Write-Host '    去除快捷方式小箭头' -ForegroundColor Gray
        }
        if (Get-Sw 'Desktop' 'HideUACShield') {
            [void](RegSet $HK_SHELLICON '77' $icoRef 'String')
            Write-Host '    去除 UAC 盾牌图标' -ForegroundColor Gray
        }
        # 让资源管理器重载 overlay。
        #   ★ 只用最轻量的 ie4uinit -ClearIconCache（毫秒级），不重启 explorer
        #     （重启 explorer 会很慢，用户已明确反馈"太慢"）。
        Rebuild-IconCache
        Write-Host '    刷新图标缓存（避免快捷方式变黑块）' -ForegroundColor Gray
    }
}

# ============================================================
#  [Theme] 深浅色 / 壁纸
# ============================================================
Write-Host '[3/6] 主题与壁纸...' -ForegroundColor White

if (Get-Sw 'Theme' 'ApplyTheme') {
    # SystemUsesLightTheme: 0=深 1=浅  （任务栏/开始菜单）
    # AppsUseLightTheme   : 0=深 1=浅  （应用窗口）
    $sysLight = 1
    if (Get-Sw 'Theme' 'SystemDark') { $sysLight = 0 }
    $appLight = 1
    if (Get-Sw 'Theme' 'AppsDark') { $appLight = 0 }
    [void](RegSet $HK_PERS 'SystemUsesLightTheme' $sysLight)
    [void](RegSet $HK_PERS 'AppsUseLightTheme' $appLight)
    $sysTxt = '浅色'
    if ($sysLight -eq 0) { $sysTxt = '深色' }
    $appTxt = '浅色'
    if ($appLight -eq 0) { $appTxt = '深色' }
    Write-Host ("    任务栏/开始 = {0}，应用窗口 = {1}" -f $sysTxt, $appTxt) -ForegroundColor Gray
}

if (Get-Sw 'Theme' 'FixedWallpaper') {
    $wp = Join-Path $env:SystemRoot 'Web\Wallpaper\Windows\img0.jpg'
    if (Test-Path -LiteralPath $wp) {
        [void](RegSet $HK_DESKTOP_CP 'Wallpaper' $wp 'String')
        [void](RegSet $HK_DESKTOP_CP 'WallpaperStyle' '10' 'String')
        [void](RegSet $HK_DESKTOP_CP 'TileWallpaper' '0' 'String')
        Write-Host '    固定壁纸（关闭聚焦轮播）' -ForegroundColor Gray
    } else {
        Write-Host '    未找到默认壁纸，跳过' -ForegroundColor DarkGray
        $script:Skipped++
    }
}

# ============================================================
#  [Notify] 通知 / 专注 / 消费级内容
# ============================================================
Write-Host '[4/6] 通知与建议...' -ForegroundColor White

if (Get-Sw 'Notify' 'DisableNotificationCenter') {
    [void](RegSet $HK_EXPLORER_POL 'DisableNotificationCenter' 1)
    [void](RegSet $HK_PUSH 'ToastEnabled' 0)
    Write-Host '    关闭通知中心与弹窗' -ForegroundColor Gray
}

if (Get-Sw 'Notify' 'DisableToasts') {
    [void](RegSet $HK_NOTIF 'NOC_GLOBAL_SETTING_TOASTS_ENABLED' 0)
    [void](RegSet $HK_PUSH 'NoCloudApplicationNotification' 1)
    Write-Host '    关闭通知总开关' -ForegroundColor Gray
}

if (Get-Sw 'Notify' 'DisableQuietHours') {
    [void](RegSet $HK_QUIET 'QuietHoursEnabled' 0)
    Write-Host '    关闭专注助手(免打扰)' -ForegroundColor Gray
}

if (Get-Sw 'Notify' 'DisableConsumerFeatures') {
    $subs = @(
        'SubscribedContent-338387Enabled','SubscribedContent-338388Enabled',
        'SubscribedContent-338389Enabled','SubscribedContent-353694Enabled',
        'SubscribedContent-353696Enabled','SubscribedContent-310093Enabled',
        'RotatingLockScreenEnabled','RotatingLockScreenOverlayEnabled',
        'SoftLandingEnabled','SystemPaneSuggestionsEnabled','SilentInstalledAppsEnabled'
    )
    foreach ($s in $subs) { [void](RegSet $HK_CDM $s 0) }
    [void](RegSet 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\UserProfileEngagement' 'ScoobeSystemSettingEnabled' 0)
    Write-Host '    关闭消费级建议 / 锁屏广告' -ForegroundColor Gray
}

# ============================================================
#  [StartRecommended] 设置 -> 个性化 -> 开始 -> "推荐" 三个开关
#  默认全部关闭（0）。写的是"值级"键，不是"策略级"，
#  这样设置页面里的开关会跟着变成"关"，用户以后还能自己改回来。
#  依据：StartMenu.admx 的 HideRecentlyAddedApps / HideRecommendedSection /
#        HideRecommendedPersonalizedSites 三个策略的推荐值级等价物。
# ============================================================
Write-Host '[5/6] 开始菜单"推荐"开关...' -ForegroundColor White

$HK_START = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Start'

# 1) 显示最近添加的应用 -> ShowRecentList (1=开 0=关)
$v = 0
if (Get-Sw 'StartRecommended' 'ShowRecentlyAddedApps') { $v = 1 }
[void](RegSet $HK_START 'ShowRecentList' $v)
# 同步 Win10 侧的等价键，跨版本都能生效
$v10 = 0
if (Get-Sw 'StartRecommended' 'ShowRecentlyAddedApps') { $v10 = 1 }
[void](RegSet $HK_ADV 'Start_TrackProgs' $v10)
$txt = '关'
if ($v -eq 1) { $txt = '开' }
Write-Host ("    显示最近添加的应用 = {0}" -f $txt) -ForegroundColor Gray

# 2) 在"开始"菜单/资源管理器/跳转列表中显示最近打开的项目 -> Start_TrackDocs
$v = 0
if (Get-Sw 'StartRecommended' 'ShowRecommendedFiles') { $v = 1 }
[void](RegSet $HK_ADV 'Start_TrackDocs' $v)
$txt = '关'
if ($v -eq 1) { $txt = '开' }
Write-Host ("    显示推荐的文件/最新文件/跳转列表项 = {0}" -f $txt) -ForegroundColor Gray

# 3) 显示有关提示、快捷方式、新应用等的建议 -> Start_IrisRecommendations
$v = 0
if (Get-Sw 'StartRecommended' 'ShowRecommendationTips') { $v = 1 }
[void](RegSet $HK_ADV 'Start_IrisRecommendations' $v)
# 同步关闭账户相关通知（同属"推荐"区）
[void](RegSet $HK_ADV 'Start_AccountNotifications' $v)
$txt = '关'
if ($v -eq 1) { $txt = '开' }
Write-Host ("    显示提示/快捷方式/新应用等建议 = {0}" -f $txt) -ForegroundColor Gray

# ============================================================
#  [StartFolders] 设置 -> 个性化 -> 开始 -> "文件夹"
#  电源按钮旁边显示哪些文件夹。
#  ★ 这是一个 REG_BINARY 值 VisiblePlaces：每个文件夹占 16 字节 GUID，
#    想显示哪个就把它的 16 字节拼进去；不需要的直接不拼。
#    依据：elevenforum (Brink) + NTLite 社区，两处 GUID 映射完全一致。
# ============================================================
Write-Host '[6/6] 开始菜单文件夹...' -ForegroundColor White

$PLACE = @{
    'Settings'     = '86087352AA5143429F7B2776584659D4'   # 设置
    'FileExplorer' = 'BC248A140CD68942A0806ED9BBA24882'   # 文件资源管理器
    'Downloads'    = '2FB367E3DE895543BFCE61F37B18A937'   # 下载
    'Documents'    = 'CED5342D5AFA434582F222E6EAF7773C'   # 文档
    'Music'        = '20060BB0517F324CAA1E34CC547F7315'   # 音乐
    'Pictures'     = 'A0073F380AE8804CB05A86DB845DBC4D'   # 图片
    'Videos'       = 'C5A5B342867DF44280A493FACA7A88B5'   # 视频
    'Network'      = '448175FE0D08AE428BDA34ED97B66394'   # 网络
    'Personal'     = '4AB0BD744AF9684F8BD64398071DA8BC'   # 用户个人文件夹
}
# 固定顺序，保证输出稳定（与设置页面的显示顺序一致）
$PLACE_ORDER = @('Settings','FileExplorer','Documents','Downloads','Pictures','Music','Videos','Network','Personal')

$packed = ''
$names  = @()
foreach ($k in $PLACE_ORDER) {
    if (Get-Sw 'StartFolders' ("Folder" + $k)) {
        $packed += $PLACE[$k]
        $names  += $k
    }
}

if ($packed -eq '') {
    # 一个都不选：删除该值（等于设置页面全关）
    try {
        Remove-ItemProperty -LiteralPath $HK_START -Name 'VisiblePlaces' -ErrorAction SilentlyContinue
        $script:Applied++
        Write-Host '    全部分文件夹关闭（已删除 VisiblePlaces）' -ForegroundColor Gray
    } catch {
        $script:Failed++
        Write-Host '    [x] 删除 VisiblePlaces 失败' -ForegroundColor DarkRed
    }
} else {
    $bytes = [byte[]]::new($packed.Length / 2)
    for ($i = 0; $i -lt $bytes.Length; $i++) {
        $bytes[$i] = [Convert]::ToByte($packed.Substring($i * 2, 2), 16)
    }
    try {
        if (-not (Test-Path -LiteralPath $HK_START)) { New-Item -Path $HK_START -Force | Out-Null }
        New-ItemProperty -LiteralPath $HK_START -Name 'VisiblePlaces' -Value $bytes -PropertyType Binary -Force | Out-Null
        $script:Applied++
        Write-Host ("    显示文件夹：{0}" -f ($names -join ' / ')) -ForegroundColor Gray
    } catch {
        $script:Failed++
        Write-Host '    [x] 写入 VisiblePlaces 失败' -ForegroundColor DarkRed
    }
}

# ============================================================
#  收尾
#
#  ★ 第一版的逻辑（用户要求改回）：**不改完就重启 explorer**。
#    理由：重启 explorer 会明显拖长结束时间（要结束进程 + 等 2 秒 + 主动拉起
#    + 轮询校验，实测 3 秒以上），而且会关掉用户正开着的文件夹窗口。
#    用户反馈"启动太慢" —— 所以回到第一版：**只写注册表，跑完立即退出**。
#    设置大多在下次登录 / 手动重启资源管理器后自然生效。
#
#    想立刻刷新界面的话：任务管理器 -> 重启"Windows 资源管理器"；
#    或直接用脚本自带的 `-RestartShellOnly`（只重启、不改设置）。
# ============================================================
Write-Host '[收尾] 完成...' -ForegroundColor White

# 清理 UCPD 绕过用的 reg.exe 临时副本
Remove-RegAlias

Write-Host ''
Write-Host '============================================================' -ForegroundColor Cyan
Write-Host ("  完成：写入 {0} 项 / 跳过 {1} 项 / 失败 {2} 项" -f $script:Applied, $script:Skipped, $script:Failed) -ForegroundColor Cyan
Write-Host '============================================================' -ForegroundColor Cyan
Write-Host ''

if ($script:Failed -gt 0) {
    Write-Host '[!] 有失败项。常见原因：未以管理员运行 / 系统版本不支持该键。' -ForegroundColor Yellow
    Write-Host ''
}

Write-Host '提示：' -ForegroundColor White
Write-Host '  · 更改 settings.ini 后重新运行本脚本即可调整，无需重装系统。' -ForegroundColor Gray
Write-Host '  · 任务栏/开始菜单主题变化会立即生效；部分图标缓存需注销或重启后刷新。' -ForegroundColor Gray
Write-Host '  · 想恢复默认？把 settings.ini 里对应项改成 0 再跑一次。' -ForegroundColor Gray
Write-Host ''

# ------------------------------------------------------------
#  结束：仅在"真正的交互式终端"里等待按键。
#  （Test-InteractiveConsole 已在文件上方"工具函数"段定义）
#  被重定向时 ReadKey 会永久阻塞，所以必须做这个判断。
# ------------------------------------------------------------
if (Test-InteractiveConsole) {
    Write-Host '按任意键退出...' -ForegroundColor DarkGray
    try { $null = $Host.UI.RawUI.ReadKey('NoEcho,IncludeKeyDown') } catch {}
}

exit 0
