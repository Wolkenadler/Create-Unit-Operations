#!/bin/bash
# =============================================================================
# 构建并自证 —— 「默认 build 是假绿」的解药
# -----------------------------------------------------------------------------
# 🔴 它治的是什么病
#   本工程有两套"看起来在验证、其实什么都没验证"的坑：
#     1) `./gradlew --offline build` 单独跑 —— 只要 build/ 里有上一次的产物，
#        `:compileJava` / `:processResources` / `:jar` 全是 **UP-TO-DATE**，
#        javac 一次都没跑。旧 class 兜底 ⇒ 源码就算编不过，自测照样"全通过"。
#     2) `clean build` —— 看似干净，但 Gradle 的 **build cache** 会让它们
#        变成 **FROM-CACHE**，javac 依旧没跑。
#   ⇒ 唯一能让三条任务真执行（EXECUTED）的跑法是：
#        ./gradlew --offline clean build --no-build-cache
#      而 build.gradle 顶部那句"真检查是跑一次 --offline build，并确认三条任务
#      真的执行了"在默认跑法下**恒为 UP-TO-DATE ⇒ 等于没说**。
#
# 🔴 本脚本做的事（按顺序，任一不满足即非零退出并打印原始证据）
#   ① `./gradlew --offline clean build --no-build-cache --console=plain`
#      并**逐条断言** `> Task :compileJava` / `:processResources` / `:jar`
#      那三行存在，且**不含** UP-TO-DATE / FROM-CACHE / SKIPPED / NO-SOURCE。
#      （缺行也算红 —— 任务不在构建图里同样等于没编。）
#   ② `./gradlew --offline unitOperationsSelfTest` 并断言退出码 0 且输出含
#      "0 处失败"。
#
# 用法
#   bash 工具/构建并自证.sh                 # 完整跑（会真编一次，可能几分钟）
#   bash 工具/构建并自证.sh --selftest      # 🔴 注入自证：用合成日志证明断言能红
#   bash 工具/构建并自证.sh --assert-only <gradle日志>
#                                          # 只对一份已有日志跑三条断言（用于
#                                          # 「连续跑两次 build，第二次必 UP-TO-DATE」
#                                          # 这类真实注入）
# 退出码：0 = 三条任务真执行 + 自测 0 失败；1 = 任一条不满足；2 = 用法错。
#
# ⚠️ gradle 并发：同工程目录可能有别的 agent 在跑 gradle。遇锁**等它**，
#    不要手动清锁、不要删 build/ 之外的东西。
# =============================================================================
set -u
cd "$(dirname "$0")/.." || exit 2

GRADLE="./gradlew"
TASKS_REQUIRED=":compileJava :processResources :jar"
NON_EXEC_RE='UP-TO-DATE|FROM-CACHE|SKIPPED|NO-SOURCE'
RC=0

say()  { printf '%s\n' "$*"; }
red()  { printf '🔴 %s\n' "$*"; RC=1; }
ok()   { printf '✅ %s\n' "$*"; }

# --- 断言：某条任务是否"真执行了" ------------------------------------------
# 判据（缺一不可）：
#   · 日志里存在 `> Task <path>` 那一行（没出现 = 没进构建图 = 红）；
#   · 那一行不含任何"没真跑"的后缀。
check_task_executed() {
    local log="$1" task="$2" line
    line="$(grep -E "^> Task ${task}( |\$)" "$log" | head -n 1 | tr -d '\r')"
    if [ -z "$line" ]; then
        red "找不到 '> Task ${task}' 那一行 —— 这一步没出现在构建输出里（等于没执行）"
        return 1
    fi
    if printf '%s' "$line" | grep -Eq "$NON_EXEC_RE"; then
        red "${task} 没真执行：原始行 [${line}]"
        return 1
    fi
    ok "${task} 真执行：原始行 [${line}]"
    return 0
}

# 三条都要真执行；返回 0 = 全绿，1 = 至少一条红。
assert_all_tasks() {
    local log="$1" t bad=0
    [ -f "$log" ] || { red "日志不存在：$log"; return 1; }
    for t in $TASKS_REQUIRED; do
        check_task_executed "$log" "$t" || bad=1
    done
    return $bad
}

# --- 模式 1：注入自证（合成日志，不落盘到工程树） --------------------------
selftest() {
    local dir good bad_up bad_cache bad_skip bad_nosrc bad_missing
    dir="$(mktemp -d)"
    good="$dir/good.log"; bad_up="$dir/up.log"; bad_cache="$dir/cache.log"
    bad_skip="$dir/skip.log"; bad_nosrc="$dir/nosrc.log"; bad_missing="$dir/missing.log"

    # 三条都真执行（规范跑法的样子）
    printf '> Task :processResources\n> Task :compileJava\n> Task :jar\n' > "$good"
    # 三种"没真跑"的后缀 + 一条缺任务
    printf '> Task :compileJava UP-TO-DATE\n> Task :processResources\n> Task :jar\n' > "$bad_up"
    printf '> Task :compileJava FROM-CACHE\n> Task :processResources\n> Task :jar\n' > "$bad_cache"
    printf '> Task :compileJava SKIPPED\n> Task :processResources\n> Task :jar\n' > "$bad_skip"
    printf '> Task :compileJava NO-SOURCE\n> Task :processResources\n> Task :jar\n' > "$bad_nosrc"
    printf '> Task :compileJava\n> Task :processResources\n' > "$bad_missing"

    local failed=0
    say "=== 注入自证：合成日志喂给同一套断言 ==="

    say "--- [期望绿] 三条真执行 ---"
    if assert_all_tasks "$good"; then ok "规范日志判定为绿 ✓"; else red "规范日志竟被判红 ✗"; failed=1; fi

    local label log
    for label in "UP-TO-DATE" "FROM-CACHE" "SKIPPED" "NO-SOURCE" "缺 :jar 行"; do
        case "$label" in
            "UP-TO-DATE") log="$bad_up" ;;
            "FROM-CACHE") log="$bad_cache" ;;
            "SKIPPED")    log="$bad_skip" ;;
            "NO-SOURCE")  log="$bad_nosrc" ;;
            *)            log="$bad_missing" ;;
        esac
        say "--- [期望红] $label ---"
        if assert_all_tasks "$log"; then
            red "注入 $label 后断言竟仍为绿 ✗（自证是假绿）"; failed=1
        else
            ok "注入 $label ⇒ 断言正确报红 ✓"
        fi
    done

    rm -rf "$dir"
    if [ "$failed" -ne 0 ]; then
        say ""; red "注入自证不达标：断言不是真的能红"
        return 1
    fi
    say ""; ok "注入自证 6/6：规范日志绿、五种坏日志全红"
    return 0
}

usage() {
    say "用法：bash 工具/构建并自证.sh [--selftest | --assert-only <gradle日志>]"
}

# --- 模式分派 ---------------------------------------------------------------
if [ "${1:-}" = "--selftest" ]; then
    selftest
    exit $?
fi

if [ "${1:-}" = "--assert-only" ]; then
    [ $# -ge 2 ] || { usage; exit 2; }
    say "=== 只对已有日志跑三条断言：$2 ==="
    assert_all_tasks "$2"
    if [ "$RC" -eq 0 ]; then say ""; ok "三条任务都真执行"; else say ""; red "存在未真执行的任务"; fi
    exit "$RC"
fi

if [ $# -gt 0 ]; then usage; exit 2; fi

[ -x "$GRADLE" ] || { red "找不到可执行文件 $GRADLE"; exit 2; }

BUILD_LOG="$(mktemp)"
SELF_LOG="$(mktemp)"
trap 'rm -f "$BUILD_LOG" "$SELF_LOG"' EXIT

# --- ① 真编译 ---------------------------------------------------------------
say "=== ① ./gradlew --offline clean build --no-build-cache ==="
say "（--console=plain 去掉 ANSI/进度条，保证 '> Task' 行可逐行解析）"
say ""
"$GRADLE" --offline clean build --no-build-cache --console=plain 2>&1 | tee "$BUILD_LOG"
build_rc="${PIPESTATUS[0]}"
say ""
if [ "$build_rc" -ne 0 ]; then
    red "build 本身退出码 $build_rc（构建失败，先看上面输出）"
else
    ok "build 退出码 0"
fi
say "--- 逐条断言三条任务真的执行了 ---"
assert_all_tasks "$BUILD_LOG" || true

# --- ② 离线自测 -------------------------------------------------------------
say ""
say "=== ② ./gradlew --offline unitOperationsSelfTest ==="
say ""
"$GRADLE" --offline unitOperationsSelfTest --console=plain 2>&1 | tee "$SELF_LOG"
self_rc="${PIPESTATUS[0]}"
say ""
if [ "$self_rc" -ne 0 ]; then
    red "unitOperationsSelfTest 退出码 $self_rc"
else
    ok "unitOperationsSelfTest 退出码 0"
fi
if grep -q "0 处失败" "$SELF_LOG"; then
    ok "自测汇总行出现 '0 处失败'"
else
    red "自测输出里没有 '0 处失败'（自测没真跑 / 有失败）"
fi

# --- 结论 -------------------------------------------------------------------
say ""
if [ "$RC" -eq 0 ]; then
    ok "自证通过：三条任务真执行 + 自测 0 失败"
else
    red "自证未通过（上面每条 🔴 都是原因）"
fi
exit "$RC"
