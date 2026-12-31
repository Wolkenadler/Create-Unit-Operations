#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_blueprint_computer.py —— 计算设备新架构 v6 省事版蓝图生成器（2026-12-28）

产物（gzip mtime=0 ⇒ 幂等）：
  · src/main/resources/assets/unit_operations/schematics/小型机房-最省蓝图.nbt
      T1 小型机终端 + 6 柜（计算 1 / 存储 1 / 电源 1 / 散热 2 / 读卡 1）= 7 格，3×1×3 紧贴邻接簇，无接线柱
  · src/main/resources/assets/unit_operations/schematics/晶体管机房-拉线分散蓝图.nbt
      T2 晶体管终端 + 53 柜（12/10/10/12/8 + 读卡 1）+ 18 个 unit_operations:data_connector
      （数据接线柱，facing=…）= 72 格，54×1×5；不含 Links（SavedData 带不走），
铺完玩家手持 data_cable_spool 按补线顺序补 17 根。
  · 工具/计算设备新蓝图补线说明.txt（17 对补线坐标）

真值读取：ResearchTuning.java（T2 上限）、ComputerTerminalTier.java（T1 上限）、
ComputerNetworkRules.java（PSU_W_PER_CABINET / TERMINAL_POWER_W）、ComputerCabinetRole.java（每柜功耗）。
生成时断言：6 邻接 BFS 覆盖全部机器格、柜机数量过最低门槛、rank6 散热、W 功耗 ≤ 供电、
无旧哨兵 id、接线器属性、计划链接表（17 条 ≤32 格 / 每柱 ≤6 / 全连通 / 1 终端 / 无冲突）。

跑法：python 工具/gen_blueprint_computer.py
"""
import gzip
import math
import os
import re
import sys
from collections import Counter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

import gen_blueprint_machines as BM  # noqa: E402
import gen_ponder_schematic as PS  # noqa: E402

JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")
RES = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "schematics")
NOTES = os.path.join(HERE, "计算设备新蓝图补线说明.txt")
NS = "unit_operations"
DATA_VERSION = 3955

# 符号 → 方块 id / 角色
SYM = {
    "Q": "minicomputer_terminal",       # 小蓝图终端（T1）
    "Q2": "transistor_computer_terminal",  # 大蓝图终端（T2）
    "A": "computer_cabinet_cpu",
    "S": "computer_cabinet_storage",
    "P": "computer_cabinet_psu",
    "F": "computer_cabinet_fan",
    "T": "computer_cabinet_tape",
    "R": "computer_card_reader",
    "X": "data_connector",
}
ROLE_OF = {"A": "cpu", "S": "storage", "P": "psu", "F": "fan", "T": "tape", "R": "reader"}
OLD_SENTINEL_IDS = {
    "transistor_computer_terminal", "minicomputer_terminal",  # 仅作终端合法；其余旧件禁入
}
# 旧版结构件 / 模块 id（新蓝图绝不能出现）
FORBIDDEN = {
    "transistor_cpu_cabinet", "transistor_storage_cabinet", "transistor_tape_drive",
    "transistor_psu_cabinet", "transistor_card_reader", "transistor_cooling_fan",
    "minicomputer_processor", "minicomputer_memory", "minicomputer_tape_drive",
    "minicomputer_psu", "minicomputer_fan", "minicomputer_card_reader",
    "v4_screen", "v4_cabinet_brick", "v4_grille", "item_input_port", "item_output_port",
    "machine_fe_port",
}


def read_java(name):
    return open(os.path.join(JAVA, name), encoding="utf-8").read()


def parse_tuning():
    s = read_java("research/ResearchTuning.java")
    out = {}
    for k in ("MAX_CPU", "MAX_STORAGE", "MAX_PSU", "MAX_FANS", "MAX_TAPE"):
        m = re.search(r"int %s = (\d+);" % k, s)
        out[k] = int(m.group(1))
    return out


def parse_minicomputer():
    # 2026-12-31 task-159：旧固定布局 MinicomputerLayout 已删除；T1（小型机）档位上限
    # 改从 ComputerTerminalTier.T1 构造参数读取（8/4/4/8/2/4）。
    s = read_java("research/ComputerTerminalTier.java")
    m = re.search(
        r'KIND_MINICOMPUTER,\s*"minicomputer_terminal",\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)',
        s)
    if not m:
        raise SystemExit("找不到 ComputerTerminalTier.T1 上限常量")
    cpu, storage, psu, fans, tape = (int(m.group(i)) for i in range(1, 6))
    return {"HOST_CPU": cpu, "HOST_STORAGE": storage, "HOST_PSU": psu,
            "HOST_FANS": fans, "HOST_TAPE": tape}


def parse_rules():
    s = read_java("research/ComputerNetworkRules.java")
    psu = int(re.search(r"int PSU_W_PER_CABINET = (\d+);", s).group(1))
    term = int(re.search(r"int TERMINAL_POWER_W = (\d+);", s).group(1))
    roles = read_java("research/ComputerCabinetRole.java")
    pw = {}
    for rid, val in re.findall(r'[A-Z_]+\("([a-z0-9_]+)", (\d+)\)', roles):
        pw[rid] = int(val)
    return psu, term, pw


def write_text(path, text):
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old == text:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


def nbrs(p):
    x, y, z = p
    return ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1))


def bfs(blocks, start, links=None):
    seen = {start}
    stack = [start]
    ladj = {}
    for a, b in (links or []):
        ladj.setdefault(a, []).append(b)
        ladj.setdefault(b, []).append(a)
    while stack:
        p = stack.pop()
        for n in nbrs(p):
            if n in blocks and n not in seen:
                seen.add(n)
                stack.append(n)
        for n in ladj.get(p, []):
            if n in blocks and n not in seen:
                seen.add(n)
                stack.append(n)
    return seen


def build_min_layout():
    """3×1×3：z=0 A F P / z=1 R Q F / z=2 . S . （Q 在 1,0,1）。"""
    rows = ["AFP", "RQF", ".S."]
    blocks = {}
    for z, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                blocks[(x, 0, z)] = ch
    return blocks, (1, 0, 1), []


def build_wired_layout():
    """邻接簇 + 拉线满配（预览布局原坐标，再平移到 min=0）：54×1×5。"""
    blocks = {}
    q = (2, 0, 2)
    blocks[q] = "Q"
    blocks[(1, 0, 2)] = "F"
    blocks[(2, 0, 1)] = "F"
    blocks[(2, 0, 3)] = "R"
    blocks[(3, 0, 2)] = "X"
    roles = ["A"] * 12 + ["S"] * 10 + ["P"] * 10 + ["F"] * 10 + ["T"] * 8
    prev = (3, 0, 2)
    links = []
    bx = 6
    while roles:
        hub = (bx, 0, 0)
        blocks[hub] = "X"
        for slot in ((bx - 1, 0, 0), (bx, 0, -1), (bx, 0, 1)):
            if roles:
                blocks[slot] = roles.pop(0)
        links.append((prev, hub))
        prev = hub
        bx += 3
    return blocks, q, links


def normalize(blocks, q):
    xs = [p[0] for p in blocks]
    zs = [p[2] for p in blocks]
    ox, oz = min(xs), min(zs)
    out = {(x - ox, y, z - oz): c for (x, y, z), c in blocks.items()}
    return out, (q[0] - ox, q[1], q[2] - oz), (ox, oz)


def count_cabs(blocks):
    cnt = Counter(ROLE_OF[c] for c in blocks.values() if c in ROLE_OF)
    return {k: cnt.get(k, 0) for k in ("cpu", "storage", "psu", "fan", "tape", "reader")}


def verify_and_stats(name, blocks, q, links, tier_caps, psu_w, term_w, pw, fans_needed):
    # 1) 只含合法符号 / 无旧哨兵件
    for p, ch in blocks.items():
        bid = SYM.get("Q2" if (ch == "Q" and tier_caps["terminal"] == "transistor_computer_terminal") else ch)
        if ch == "Q" and tier_caps["terminal"] == "transistor_computer_terminal":
            bid = SYM["Q2"]
        assert bid is not None, (name, p, ch)
        short = bid.split(":", 1)[-1]
        assert short not in FORBIDDEN, (name, p, short)
    qs = [p for p, c in blocks.items() if c == "Q"]
    assert qs == [q] and q in blocks
    # 2) 连通性：无接线柱 → 6 邻接 BFS 覆盖全部机器格；
    #    有接线柱 → 每个紧贴邻接簇必须含终端或接线柱，且 6 邻接+计划 Links 整图 BFS 覆盖全部格
    machines = {p: c for p, c in blocks.items() if c != "X"}
    if not links:
        seen = bfs(machines, q)
        assert seen == set(machines), (name, "未紧贴连通", sorted(set(machines) - seen)[:5])
    else:
        rest = set(blocks)
        while rest:
            seed = next(iter(rest))
            comp = bfs(blocks, seed)  # 纯 6 邻接簇
            assert any(blocks[c] in ("Q", "X") for c in comp), (name, "存在既无终端也无接线柱的悬空簇")
            rest -= comp
    # 3) 柜机计数 & 档位上限 & 最低门槛
    cnt = count_cabs(blocks)
    for k, cap in (("cpu", tier_caps["cpu"]), ("storage", tier_caps["storage"]),
                   ("psu", tier_caps["psu"]), ("fan", tier_caps["fan"]),
                   ("tape", tier_caps["tape"])):
        assert cnt[k] <= cap, (name, k, cnt[k], cap)
    assert cnt["cpu"] >= 1 and cnt["storage"] >= 1 and cnt["psu"] >= 1 and cnt["fan"] >= 1
    # 4) rank6 散热（目标温 = 40 + 6*6*(0.5+cpu/4) ≤ 55 + 10*fan）
    target = 40 + 36 * (0.5 + cnt["cpu"] / 4.0)
    heat = 55 + 10 * cnt["fan"]
    assert target <= heat, (name, "rank6 过热", target, heat)
    need_fans = fans_needed(cnt["cpu"])
    assert need_fans <= cnt["fan"], (name, "散热不足", need_fans, cnt["fan"])
    # 5) W 供电：功耗 ≤ 供电（PSU 只计已接电）
    draw = term_w + pw["computer_cabinet_cpu"] * cnt["cpu"] + pw["computer_cabinet_storage"] * cnt["storage"] \
        + pw["computer_cabinet_fan"] * cnt["fan"] + pw["computer_cabinet_tape"] * cnt["tape"] \
        + pw["computer_card_reader"] * cnt["reader"]
    supply = cnt["psu"] * psu_w
    assert draw <= supply, (name, "供电不足", draw, supply)
    # 6) 有接线柱的蓝图必须带计划链接表：校验 + 全图 BFS
    connectors = [p for p, c in blocks.items() if c == "X"]
    max_len = 0.0
    if connectors:
        assert links, (name, "有接线柱却无计划链接表")
        assert all(a in blocks and b in blocks and blocks[a] == "X" and blocks[b] == "X"
                   for a, b in links), (name, "链接端点非法")
        deg = Counter()
        pairs = set()
        for a, b in links:
            assert a != b
            key = tuple(sorted((a, b)))
            assert key not in pairs, (name, "重复链接", key)
            pairs.add(key)
            d = math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))
            assert d <= 32, (name, "链接超长", a, b, d)
            max_len = max(max_len, d)
            deg[a] += 1
            deg[b] += 1
        assert all(v <= 6 for v in deg.values()), (name, "接线柱连接数 >6", deg)
        full = bfs(blocks, q, links)
        assert full == set(blocks), (name, "有簇未连到终端", sorted(set(blocks) - full)[:5])
        assert sum(1 for c in blocks.values() if c == "Q") == 1
    else:
        assert not connectors
    xs = [p[0] for p in blocks]
    ys = [p[1] for p in blocks]
    zs = [p[2] for p in blocks]
    return {
        "blocks": len(blocks), "cabinets": cnt, "connectors": len(connectors),
        "links": len(links), "draw": draw, "supply": supply,
        "target6": target, "heat": heat, "fans_needed": need_fans,
        "size": (max(xs) - min(xs) + 1, max(ys) - min(ys) + 1, max(zs) - min(zs) + 1),
        "max_link": max_len,
    }


def props_for(ch, facings):
    """返回该格属性：我们的方块 facing（朝南）+ 计算柜 light=0；数据接线柱仅 facing。"""
    if ch == "X":
        return {"facing": facings.get("connector", "east")}
    if ch in ROLE_OF:
        p = {"facing": "south"}
        if ch == "A":
            p["light"] = "0"
        return p
    # 终端（Q / Q2）
    return {"facing": "south"}


def build_nbt(blocks, q, size, terminal_id, conn_facing):
    w, h, d = size
    palette = []
    pidx = {}

    def add_pal(bid, props):
        key = (bid, tuple(sorted(props.items())))
        if key not in pidx:
            pidx[key] = len(palette)
            entry = {"Name": bid}
            if props:
                entry["Properties"] = dict(sorted(props.items()))
            palette.append(entry)
        return pidx[key]

    # 先放支撑方块（机器），最后放接线器（保证 canSurvive 时支撑已存在）
    ordered = sorted(blocks.items(), key=lambda kv: (kv[1] == "X",
                                                      kv[0][1], kv[0][2], kv[0][0]))
    out_blocks = []
    for (x, y, z), ch in ordered:
        if ch == "Q":
            bid = terminal_id
            props = {"facing": "south"}
            # 终端 facing 可能只有 4 向水平；若蓝图为 T1 用 minicomputer_terminal
        elif ch == "X":
            bid = NS + ":data_connector"
            props = {"facing": conn_facing.get((x, y, z), "east")}
        else:
            bid = NS + ":" + SYM[ch]
            props = {"facing": "south"}
            if ch == "A":
                props["light"] = "0"
        st = add_pal(bid, props)
        out_blocks.append((x, y, z, st))

    pal_nbt = []
    for entry in palette:
        pairs = [("Name", (PS.T_STRING, entry["Name"]))]
        if entry.get("Properties"):
            pairs.append(("Properties", (PS.T_COMPOUND, {
                k: (PS.T_STRING, v) for k, v in entry["Properties"].items()})))
        pal_nbt.append(PS.comp(pairs))
    blocks_nbt = []
    for x, y, z, st in out_blocks:
        blocks_nbt.append(PS.comp([
            ("pos", (PS.T_LIST, (PS.T_INT, [x, y, z]))),
            ("state", (PS.T_INT, st)),
        ]))
    root = PS.comp([
        ("DataVersion", (PS.T_INT, DATA_VERSION)),
        ("size", (PS.T_LIST, (PS.T_INT, [w, h, d]))),
        ("entities", (PS.T_LIST, (PS.T_COMPOUND, []))),
        ("blocks", (PS.T_LIST, (PS.T_COMPOUND, blocks_nbt))),
        ("palette", (PS.T_LIST, (PS.T_COMPOUND, pal_nbt))),
    ])
    return PS.encode(root)


def verify_nbt_readback(path, blocks, size, terminal_id):
    with gzip.open(path, "rb") as f:
        doc = BM.decode_entry(PS.decode(f.read()))
    assert doc["size"] == list(size), (path, doc["size"], size)
    pal = doc["palette"]
    got = {}
    for b in doc["blocks"]:
        pos = tuple(b["pos"])
        assert pos not in got, ("重复格", pos)
        got[pos] = (pal[b["state"]]["Name"], pal[b["state"]].get("Properties", {}))
    assert len(got) == len(blocks), (path, len(got), len(blocks))
    for pos, ch in blocks.items():
        bid, props = got[pos]
        if ch == "Q":
            assert bid == terminal_id, (path, pos, bid)
        elif ch == "X":
            assert bid == NS + ":data_connector", (path, pos, bid)
            assert set(props.keys()) == {"facing"}, (path, pos, props)
            assert props.get("facing") in ("north", "south", "east", "west", "up", "down"), props
            fd = {"west": (-1, 0, 0), "east": (1, 0, 0),
                  "north": (0, 0, -1), "south": (0, 0, 1),
                  "down": (0, -1, 0), "up": (0, 1, 0)}[props["facing"]]
            host = (pos[0] + fd[0], pos[1] + fd[1], pos[2] + fd[2])
            assert host in blocks, ("蓝图接线柱 facing 未指向宿主", path, pos, props["facing"], host,
                                    blocks.get(host))
        else:
            assert bid == NS + ":" + SYM[ch], (path, pos, bid)
            if ch == "A":
                assert props.get("light") == "0", (path, pos, props)
            else:
                assert "light" not in props, (path, pos, props)
    # 蓝图不带任何链接 NBT（Create 结构模板本来也不写；确认块里无 nbt 字段）
    for b in doc["blocks"]:
        assert "nbt" not in b, "蓝图格不应携带 BE NBT"
    return len(got)


def main():
    tuning = parse_tuning()
    mini = parse_minicomputer()
    psu_w, term_w, pw = parse_rules()

    def fans_needed(cpu):
        return (3 + 9 * cpu + 9) // 10

    # ── 蓝图 1：小型机房-最省 ──
    b1, q1, links1 = build_min_layout()
    caps1 = {"cpu": mini["HOST_CPU"], "storage": mini["HOST_STORAGE"],
             "psu": mini["HOST_PSU"], "fan": mini["HOST_FANS"], "tape": mini["HOST_TAPE"],
             "terminal": "minicomputer_terminal"}
    st1 = verify_and_stats("小型机房-最省", b1, q1, links1, caps1, psu_w, term_w, pw, fans_needed)
    assert st1["blocks"] == 7 and st1["cabinets"] == {
        "cpu": 1, "storage": 1, "psu": 1, "fan": 2, "tape": 0, "reader": 1}, st1
    assert st1["draw"] == 310 and st1["supply"] == 600 and st1["size"] == (3, 1, 3), st1
    assert st1["connectors"] == 0

    # ── 蓝图 2：晶体管机房-拉线分散 ──
    b2raw, q2raw, links2raw = build_wired_layout()
    b2, q2, (ox, oz) = normalize(b2raw, q2raw)
    links2 = [((a[0] - ox, a[1], a[2] - oz), (b[0] - ox, b[1], b[2] - oz)) for a, b in links2raw]
    caps2 = {"cpu": tuning["MAX_CPU"], "storage": tuning["MAX_STORAGE"],
             "psu": tuning["MAX_PSU"], "fan": tuning["MAX_FANS"], "tape": tuning["MAX_TAPE"],
             "terminal": "transistor_computer_terminal"}
    st2 = verify_and_stats("晶体管机房-拉线分散", b2, q2, links2, caps2, psu_w, term_w, pw, fans_needed)
    assert st2["blocks"] == 72 and st2["connectors"] == 18 and st2["links"] == 17, st2
    assert st2["cabinets"] == {"cpu": 12, "storage": 10, "psu": 10, "fan": 12, "tape": 8, "reader": 1}, st2
    assert st2["draw"] == 2590 and st2["supply"] == 6000, st2
    assert st2["size"] == (54, 1, 5), st2

    # 接线柱朝向：facing = 宿主（支撑方块）所在方向（照 CA SmallConnectorBlock /
    # 我方 DataConnectorBlock：facing = 点击面反向 = pos.relative(facing) 是宿主）。
    # 🔴 2026-12-30 修正：旧版把 facing 写成支撑的反方向（支撑在西 → 写 east），
    # 结果蓝图铺下的接线柱 facing 指向空气，canSurvive=false（放置即掉 / 无法存活）。
    FACING_DELTA = {"west": (-1, 0, 0), "east": (1, 0, 0),
                    "north": (0, 0, -1), "south": (0, 0, 1),
                    "down": (0, -1, 0), "up": (0, 1, 0)}
    conn_facing2 = {}
    for p, ch in b2.items():
        if ch == "X":
            # 找相邻支撑（优先西侧柜机 / 终端；终端簇接线柱西侧是终端）
            if (p[0] - 1, p[1], p[2]) in b2:
                conn_facing2[p] = "west"
            elif (p[0], p[1], p[2] + 1) in b2:
                conn_facing2[p] = "south"
            elif (p[0], p[1], p[2] - 1) in b2:
                conn_facing2[p] = "north"
            elif (p[0] + 1, p[1], p[2]) in b2:
                conn_facing2[p] = "east"
            else:
                raise SystemExit("接线柱无支撑: %s" % (p,))
            dx, dy, dz = FACING_DELTA[conn_facing2[p]]
            host = (p[0] + dx, p[1] + dy, p[2] + dz)
            assert host in b2, ("接线柱 facing 未指向宿主", p, conn_facing2[p], host)

    os.makedirs(RES, exist_ok=True)
    out1 = os.path.join(RES, "小型机房-最省蓝图.nbt")
    out2 = os.path.join(RES, "晶体管机房-拉线分散蓝图.nbt")
    raw1 = build_nbt(b1, q1, (3, 1, 3), "unit_operations:minicomputer_terminal", {})
    raw2 = build_nbt(b2, q2, (54, 1, 5), "unit_operations:transistor_computer_terminal", conn_facing2)
    with open(out1, "wb") as f:
        f.write(gzip.compress(raw1, mtime=0))
    with open(out2, "wb") as f:
        f.write(gzip.compress(raw2, mtime=0))
    n1 = verify_nbt_readback(out1, b1, (3, 1, 3), "unit_operations:minicomputer_terminal")
    n2 = verify_nbt_readback(out2, b2, (54, 1, 5), "unit_operations:transistor_computer_terminal")
    assert n1 == 7 and n2 == 72

    # 补线顺序说明
    lines = [
        "计算设备新架构 v6 · 省事版新蓝图补线说明（自动生成：工具/gen_blueprint_computer.py）",
        "",
        "1) 小型机房-最省蓝图.nbt —— 3×1×3，7 格：T1 小型机终端 + 计算 1 / 存储 1 / 电源 1 / 散热 2 / 读卡 1。",
        "   全部 6 邻接紧贴成一簇，无接线柱、无需补线。功耗 310 W ≤ 1×600 W，rank6 目标 67 °C ≤ 75 °C。",
        "",
        "2) 晶体管机房-拉线分散蓝图.nbt —— 54×1×5，72 格：T2 晶体管终端 + 53 柜（12/10/10/12/8 + 读卡 1）",
        "   + 18 个 unit_operations:data_connector（数据接线柱，facing=东）。",
        "   终端紧贴簇 (1,0,3) 含 终端 + 散热(0,0,3) + 散热(1,0,2) + 读卡(1,0,4) + 接线柱(2,0,3)。",
        "   功耗 2590 W ≤ 10×600 = 6000 W；rank6 目标 166 °C ≤ 175 °C。",
        "   蓝图不含 Links（SavedData 带不走）：铺完后手持 data_cable_spool 按下面顺序在相邻接线柱间右键补 17 根线：",
    ]
    for i, (a, b) in enumerate(links2, 1):
        lines.append("     %2d. (%d,%d,%d) -> (%d,%d,%d)" % (i, a[0], a[1], a[2], b[0], b[1], b[2]))
    lines.append("   （每根耗 1 根数据线；对已连两柱再右键可断开并返还 1 根；空手/持线潜行右键接线柱断开该柱全部并返还。）")
    lines.append("")
    write_text(NOTES, "\n".join(lines))

    print("小型机房-最省蓝图: %d 格 %s 功耗 %d/%d W rank6 %.0f<=%d -> %s"
          % (st1["blocks"], st1["size"], st1["draw"], st1["supply"], st1["target6"], st1["heat"],
             os.path.basename(out1)))
    print("晶体管机房-拉线分散蓝图: %d 格 %s 接线柱 %d 计划链接 %d(≤32, 最大 %.2f) 功耗 %d/%d W rank6 %.0f<=%d -> %s"
          % (st2["blocks"], st2["size"], st2["connectors"], st2["links"], st2["max_link"],
             st2["draw"], st2["supply"], st2["target6"], st2["heat"], os.path.basename(out2)))
    print("补线说明 ->", os.path.relpath(NOTES, ROOT))


if __name__ == "__main__":
    main()
