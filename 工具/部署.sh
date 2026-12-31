#!/bin/bash
# =============================================================================
# 部署 —— 把编出来的 jar 复制进【测试实例的 mods/】
# -----------------------------------------------------------------------------
# 🔴 用户 2026-10-03 的原话：「我的那个**部署指的是 jar 文件**，
#    而且**要往 mods 里整**」。
#
# 所以"部署"在本工程只有一个含义：
#     build/libs/unit_operations-1.0.0.jar  →  <测试实例>/mods/unit_operations-1.0.0.jar
#
# ⚠️ 纪律（都有事故背书）：
#   1. 🔴 **换 jar 前必须先退游戏** —— 运行时覆盖 jar **会崩游戏**。
#   2. ⚠️ 本机**同时可能开着别的 java 进程**（Gradle 守护、用户别的客户端…），
#      ⇒ 看到 java.exe **不能直接杀**，只能**停下来问**。
#   3. ⚠️ **两个同 modId 的 jar 同时在场会让游戏起不来** ⇒
#      这个脚本会先清掉 mods/ 里其它 unit_operations-*.jar。
#
# 🔴 判据升级（2026-10-04）—— 第 ① 步不再问「有没有 java.exe」
#   旧写法 `tasklist | grep java` **两个方向都会错**（memory/mc-jar-hotswap-hazard.md）：
#     · 假警报：把 **Gradle 守护进程**报成「可能是你在玩的游戏」（当天实测）；
#     · 漏判更险：PCL 起的客户端 **CommandLine 只有 56 字符、--gameDir 为空**
#       ⇒ 「搜不到匹配」会被误读成「没在跑」。
#   ⇒ 现改为调用 `instance_alive_probe.ps1`：按【目标实例已加载的原生库】判存活，
#     并已做过**阳性对照**（2026-10-04：游戏在跑时命中 7 个原生库、
#     Gradle 守护进程未命中）。
#   探针退出码： 0=未发现存活证据 · 1=🔴 命中(在跑) · 2=⚠️ 证据不足(不许当成 0)
#
# 用法：
#   bash 工具/部署.sh          # 看它要做什么，然后问你
#   bash 工具/部署.sh --yes    # 你已经退游戏了，直接部署
# =============================================================================
set -u
cd "$(dirname "$0")/.." || exit 1
SCRIPTDIR="$(cd "$(dirname "$0")" && pwd)"

JAR="build/libs/unit_operations-1.0.0.jar"
INSTANCE="versions/机械动力：工法"
MODS="$INSTANCE/mods"

[ -f "$JAR" ] || { echo "❌ 先构建：bash 工具/构建并自证.sh"; exit 1; }
[ -d "$MODS" ] || { echo "❌ 找不到测试实例的 mods 目录：$MODS"; exit 1; }

echo "=== 部署目标 ==="
echo "  源    : $JAR"
echo "  实例  : $INSTANCE"
echo "  mods  : $MODS"
echo

echo "=== ① 目标实例在跑吗（判据 = 已加载原生库，不是进程名）==="
probe_out="$(cd "$SCRIPTDIR" && powershell -NoProfile -File instance_alive_probe.ps1 2>&1)"
probe_rc=$?
printf '%s\n' "$probe_out" | sed 's/^/  /'
echo

NEED_MANUAL=0
case "$probe_rc" in
    0) ;;
    1) echo "🔴 目标实例【正在运行】—— 停手。"; echo "   覆盖运行中的 jar 会让该会话读坏资源，或直接崩游戏。"
       echo "   退了游戏再跑一次。"
       exit 1 ;;
    2) echo "⚠️ 证据不足（有进程的原生库表读不到）—— **不许**当成「没在跑」。"
       NEED_MANUAL=1 ;;
    *) echo "⚠️ 探针没能正常运行（退出码 $probe_rc）—— 这一次没有可靠的存活判据。"
       NEED_MANUAL=1 ;;
esac

echo "=== ② 现在 mods/ 里有什么 ==="
ls -1 "$MODS" | sed 's/^/  /'
echo

if [ "${1:-}" != "--yes" ] || [ "$NEED_MANUAL" = "1" ]; then
    if [ "$NEED_MANUAL" = "1" ]; then
        echo "🔴 上面判据不足 ⇒ **即使带了 --yes 也要你亲口确认**。"
        echo "   请自己看一眼游戏是不是真的退了（任务管理器 / 游戏窗口）。"
    fi
    echo "要执行的动作："
    echo "  · 删掉 mods/ 里其它 unit_operations-*.jar（防止两个同 modId 的 jar 同时在场）"
    echo "  · 复制 $JAR 过去"
    echo
    read -r -p "确认游戏已退、现在部署？(yes/其他=取消) " ans
    [ "$ans" = "yes" ] || { echo "已取消。"; exit 0; }
fi

# 清掉旧的同 modId jar
# ⚠️ 用 glob 而不是 `find -exec`：MSYS 上没有真 fork，逐文件 fork 代价极高
#    （见 memory/win-toolchain-pitfalls.md 坑 3）；这里本来就只匹配几个文件。
rm -f "$MODS"/unit_operations-*.jar
cp "$JAR" "$MODS/"
echo
echo "=== ③ 部署完成 ==="
md5sum "$JAR" "$MODS/unit_operations-1.0.0.jar" | sed 's/^/  /'
echo
echo "  两份 md5 必须相同 —— 那是「部署的就是刚编的那份」的唯一证据。"
echo
echo "🔴 换 jar 对已运行的进程不生效 ⇒ 【重启游戏才看得见】。"
