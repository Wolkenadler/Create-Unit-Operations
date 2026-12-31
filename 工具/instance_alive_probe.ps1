# =============================================================================
# 目标实例存活探针 —— 判据依据 memory/mc-jar-hotswap-hazard.md
# -----------------------------------------------------------------------------
# 🔴 为什么「有没有 java.exe」不能当判据（2026-10-04 本工程实测）
#   · 旧写法 `tasklist | grep java` 把 **Gradle 守护进程**报成了
#     「可能是你在玩的游戏」⇒ 【假警报】；
#   · 反过来更险：PCL 起的客户端进程 CommandLine 只有 **56 字符、--gameDir 为空**
#     ⇒ 「搜不到匹配」会被误读成「没在跑」⇒ 【漏判】。
#   ⇒ 三条判据【不是同一类，别混用】：
#       ① 按【已加载原生库】找  = 唯一能【判存活】的（命中即停手）
#          实例的 <实例名>-natives\*.dll 被哪个进程加载了 ⇒ 那个进程就是它
#       ② latest.log 首行的 --gameDir = 只做【会话识别】（这是哪个实例）
#          退出后该行依然存在 ⇒ 不能用来判存活
#       ③ latest.log 的 mtime = 活动旁证
#
# 退出码： 0 = 未发现存活证据（可以部署）
#          1 = 🔴 命中（目标实例正在运行，停手）
#          2 = 证据不足（有进程的模块表读不到 ⇒ 不许当成 0）
# =============================================================================
[Console]::OutputEncoding = [Text.Encoding]::UTF8

$root         = Split-Path -Parent $PSScriptRoot
$instanceName = '机械动力：工法'
$instance     = Join-Path $root (Join-Path 'versions' $instanceName)
$natives      = Join-Path $instance ($instanceName + '-natives')
$latest       = Join-Path $instance 'logs\latest.log'

Write-Output '=== ① 判存活：按【已加载原生库】找（不是按进程名）==='
Write-Output "   实例    : $instance"
Write-Output "   natives : $natives"

$nativesUsable = Test-Path $natives
if (-not $nativesUsable) {
    Write-Output '   ⚠️ 找不到 natives 目录 ⇒ 判据① 这一轮不可用（只能靠 ③ 旁证）'
}

$hitPids = @()
$unreadable = @()
$seen = 0
foreach ($p in @(Get-Process -Name java,javaw -ErrorAction SilentlyContinue)) {
    $seen++
    $hit = $null
    $bad = $false
    if ($nativesUsable) {
        try {
            $hit = @($p.Modules | Where-Object {
                $_.FileName -and $_.FileName.StartsWith($natives, [StringComparison]::OrdinalIgnoreCase)
            })
        } catch { $bad = $true }
    }
    if ($bad) {
        $unreadable += $p.Id
        Write-Output ("   PID {0,-7} 模块表读不到（权限不足）⇒ 对它【证据不足】" -f $p.Id)
    } elseif ($hit -and $hit.Count -gt 0) {
        $hitPids += $p.Id
        Write-Output ("   PID {0,-7} 🔴 命中 {1} 个原生库 ⇒ 目标实例正在运行" -f $p.Id, $hit.Count)
        $hit | Select-Object -First 3 | ForEach-Object { Write-Output ("               " + $_.FileName) }
    } else {
        Write-Output ("   PID {0,-7} 未命中（不是本实例的进程）" -f $p.Id)
    }
}
if ($seen -eq 0) { Write-Output '   （机器上没有任何 java/javaw 进程）' }

Write-Output ''
Write-Output '=== ② 会话识别：latest.log 首行的 --gameDir（只回答"这是哪个实例"）==='
if (Test-Path $latest) {
    $first = Get-Content -LiteralPath $latest -TotalCount 1 -Encoding UTF8
    if ($first -match '--gameDir[,\s]+([^,\]]+)') {
        $gd = $matches[1]
        $same = $gd.TrimEnd('\') -ieq $instance.TrimEnd('\')
        Write-Output "   日志里的 gameDir : $gd"
        Write-Output ("   是否本实例       : " + $(if ($same) { '是' } else { '否 —— ⚠️ 这个日志不是本实例的！' }))
    } else {
        Write-Output '   首行里没找到 --gameDir（格式变了？）'
    }
} else {
    Write-Output '   （还没有 latest.log）'
}

Write-Output ''
Write-Output '=== ③ 活动旁证：latest.log 的 mtime ==='
if (Test-Path $latest) {
    $age = [int]((Get-Date) - (Get-Item -LiteralPath $latest).LastWriteTime).TotalSeconds
    Write-Output ("   latest.log 距今 {0} 秒" -f $age)
    if ($age -lt 60) { Write-Output '   ⚠️ 一分钟内还在写 ⇒ 大概率正在玩（但也有可能是刚退出）' }
} else {
    Write-Output '   （还没有 latest.log）'
}

Write-Output ''
if ($hitPids.Count -gt 0) {
    Write-Output ("🔴 结论：目标实例正在运行（PID " + ($hitPids -join ', ') + '）—— 【不要覆盖 jar】')
    exit 1
}
if ($unreadable.Count -gt 0) {
    Write-Output ("⚠️ 结论：证据不足 —— PID " + ($unreadable -join ', ') + ' 的原生库表读不到，')
    Write-Output '   无法排除「正在玩的就是它」。⇒ 不许当成"没在跑"，要人工确认。'
    exit 2
}
Write-Output '✅ 结论：未发现目标实例存活的证据（机器上的 java 进程都不是本实例）'
exit 0
