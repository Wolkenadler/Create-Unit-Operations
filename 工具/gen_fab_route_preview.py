# -*- coding: utf-8 -*-
"""
gen_fab_route_preview.py —— 精密电子加工路线 + 电子元件素材库 预览 HTML 生成器
（单文件、离线、0 外链 / 0 CDN）

口径（2026-11-23 用户）：
  「精密电子加工是这些机器的基石 —— 先做好地基」
  ⇒ 页面以 10 μm 基础段为骨架，6/3/1 μm 作为上层扩展，不从高阶往下铺。

只读：
  src/main/java/com/rog/unit_operations/block/StationKind.java
  src/main/java/com/rog/unit_operations/block/StationBalance.java
  src/main/java/com/rog/unit_operations/block/LithographyBalance.java
  src/main/java/com/rog/unit_operations/block/FurnaceControl.java
  src/main/java/com/rog/unit_operations/block/ZoneRefinerLayout.java
  src/main/java/com/rog/unit_operations/block/CrystalPullerLayout.java
  src/main/resources/data/unit_operations/recipe/*.json
  src/main/resources/assets/unit_operations/lang/zh_cn.json
  src/main/resources/assets/unit_operations/textures/{item,block}/*.png

只写：
  预览/精密电子/index.html

运行： python -I -X utf8 工具/gen_fab_route_preview.py
双跑逐字节一致：不读时间 / 随机 / 环境；所有输出只由磁盘数据 + 固定字符串决定。
"""
import base64
import glob
import json
import os
import re
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JAVA = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations", "block")
RECIPE = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
ITEM_TEX = os.path.join(ASSETS, "textures", "item")
BLOCK_TEX = os.path.join(ASSETS, "textures", "block")
LANG = os.path.join(ASSETS, "lang", "zh_cn.json")
OUT_DIR = os.path.join(ROOT, "预览", "精密电子")
OUT_HTML = os.path.join(OUT_DIR, "index.html")

VANILLA_ZH = {
    "minecraft:coal": "煤炭",
    "minecraft:quartz": "石英",
    "minecraft:quartz_block": "石英块",
    "minecraft:water": "水",
    "minecraft:deepslate": "深板岩",
    "minecraft:paper": "纸",
    "minecraft:slime_ball": "黏液球",
    "minecraft:clay_ball": "黏土球",
    "minecraft:copper_ingot": "铜锭",
    "minecraft:gold_ingot": "金锭",
    "minecraft:gold_nugget": "金粒",
    "minecraft:gold_block": "金块",
    "minecraft:redstone": "红石",
    "minecraft:redstone_block": "红石块",
    "minecraft:diamond": "钻石",
    "minecraft:emerald_block": "绿宝石块",
    "minecraft:glass_pane": "玻璃板",
    "minecraft:iron_nugget": "铁粒",
    "minecraft:alumina": "氧化铝",
}


# ── 基础 IO ───────────────────────────────────────────────────────────────────

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def b64_png(path):
    with open(path, "rb") as f:
        raw = f.read()
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def png_dim(path):
    with open(path, "rb") as f:
        f.read(16)
        w, h = struct.unpack(">II", f.read(8))
    return w, h


LANGD = load_json(LANG)


def zh(item_id):
    if item_id in VANILLA_ZH:
        return VANILLA_ZH[item_id]
    short = item_id.split(":")[-1]
    for prefix in ("item.", "block."):
        key = prefix + "unit_operations." + short
        if key in LANGD:
            return LANGD[key]
    return short


def icon_data(item_id, from_block=False):
    short = item_id.split(":")[-1]
    if item_id.startswith("minecraft:"):
        return None
    order = (BLOCK_TEX, ITEM_TEX) if from_block else (ITEM_TEX, BLOCK_TEX)
    for folder in order:
        p = os.path.join(folder, short + ".png")
        if os.path.exists(p):
            return b64_png(p)
    return None


# ── 解析 Java 纯类（数值唯一真值点）───────────────────────────────────────────

def read_text(name):
    with open(os.path.join(JAVA, name), "r", encoding="utf-8") as f:
        return f.read()


def parse_station_kind():
    src = read_text("StationKind.java")
    start = src.index("public enum StationKind {")
    end = src.index("public enum PortSide")
    body = src[start:end]
    pat = re.compile(
        r'([A-Z_]+)\(\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*PowerKind\.(\w+)\s*,\s*'
        r'Animation\.(\w+)\s*,\s*(.*?)\)\s*[,;]', re.S)
    out = {}
    order = []
    for m in pat.finditer(body):
        enum, rid, block, power, anim, tail = m.groups()
        tail = tail.strip()
        if tail.startswith("null"):
            side = None
        else:
            side = tail.split(",")[0].strip().replace("PortSide.", "")
            side = {"LEFT": "左", "RIGHT": "右", "BACK": "背"}.get(side, side)
        out[rid] = {
            "enum": enum, "block": block, "power": power,
            "anim": anim, "side": side,
        }
        order.append(rid)
    assert len(out) == 19, "StationKind 应解析出 19 站，实际 %d" % len(out)
    return out, order


def parse_station_balance():
    src = read_text("StationBalance.java")
    ticks = {m.group(1): int(m.group(2)) for m in re.finditer(
        r'public static final int ([A-Z_]+_TICKS) = (\d+);', src)}
    mbs = {m.group(1): int(m.group(2)) for m in re.finditer(
        r'public static final int ([A-Z_]+_MB) = (\d+);', src)}
    out = {
        "ticks": ticks,
        "mbs": mbs,
        "fe_per_tick": int(re.search(r'public static final int FE_PER_TICK = (\d+);', src).group(1)),
        "stress_su": float(re.search(r'public static final float STRESS_SU = ([\d.]+)F;', src).group(1)),
        "min_rpm": float(re.search(r'public static final float MIN_RPM = ([\d.]+)F;', src).group(1)),
        "energy_capacity": int(re.search(r'public static final int ENERGY_CAPACITY = (\d+);', src).group(1)),
        "max_receive": int(re.search(r'public static final int MAX_RECEIVE = (\d+);', src).group(1)),
        "input_slots": int(re.search(r'public static final int INPUT_SLOTS = (\d+);', src).group(1)),
    }
    for k in ("ZONE_PASSES", "ZONE_HALF_PASS_TICKS", "CRYSTAL_MELT_PER_INGOT",
              "CRYSTAL_TARGET_LENGTH", "CRYSTAL_MIN_LENGTH", "CRYSTAL_LENGTH_PER_MELT",
              "RPM_BAND_MIN", "RPM_BAND_MAX"):
        out[k] = int(re.search(r'public static final int %s = (\d+);' % k, src).group(1))
    for k in ("ZONE_GAIN_IN_BAND", "ZONE_GAIN_OUT_BAND", "ZONE_SUCCESS", "ZONE_BONUS",
              "CRYSTAL_QUALITY_SUCCESS", "CRYSTAL_QUALITY_BONUS",
              "CRYSTAL_QUALITY_GAIN_PER_TICK", "CRYSTAL_QUALITY_LOSS_PER_TICK"):
        out[k] = float(re.search(r'public static final double %s = ([\d.]+)D;' % k, src).group(1))
    return out


def parse_litho_balance():
    src = read_text("LithographyBalance.java")
    return {
        "ticks": int(re.search(r'public static final int TICKS_PER_OPERATION = (\d+);', src).group(1)),
        "fe_per_tick": int(re.search(r'public static final int FE_PER_TICK = (\d+);', src).group(1)),
        "chip_durability": int(re.search(r'public static final int CHIP_DURABILITY = (\d+);', src).group(1)),
        "chip_per_reticle": int(re.search(
            r'public static final int CHIP_DURABILITY_PER_RETICLE = (\d+);', src).group(1)),
    }


def parse_furnace_control():
    src = read_text("FurnaceControl.java")
    out = {}
    for k in ("RPM_BAND_MIN", "RPM_BAND_MAX"):
        # 这两个在 FurnaceControl 里是 StationBalance 的别名，不是字面量。
        out[k] = BAL[k]
    out["MAINTENANCE_MAX"] = int(re.search(
        r'public static final int MAINTENANCE_MAX = (\d+);', src).group(1))
    for k in ("BONUS_MAX_CHANCE", "CRYSTAL_PULL_UNITS_PER_TICK_AT_MIN_RPM",
              "ZONE_MAINTENANCE_PENALTY", "CRYSTAL_MAINTENANCE_PENALTY"):
        out[k] = float(re.search(r'public static final double %s = ([\d.]+)D;' % k, src).group(1))
    return out


def parse_layout(fname, size_names):
    src = read_text(fname)
    dims = {}
    for n in size_names:
        dims[n] = int(re.search(r'public static final int %s = (\d+);' % n, src).group(1))
    ctrl = {}
    for n in ("CONTROLLER_X", "CONTROLLER_Y", "CONTROLLER_Z"):
        ctrl[n] = int(re.search(r'public static final int %s = (\d+);' % n, src).group(1))

    start = src.index("private static VerticalFurnaceLayout.Cell[] cells()")
    body = src[start:]
    entries = re.findall(r'VerticalFurnaceLayout\.(block|air|free|ignored)\(([^)]*)\)', body)
    total = len(entries)
    n_air = sum(1 for k, _ in entries if k == "air")
    n_free = sum(1 for k, _ in entries if k == "free")
    n_ignored = sum(1 for k, _ in entries if k == "ignored")
    n_block = sum(1 for k, _ in entries if k == "block")

    # 端口坐标：行尾注释 // (x,y,z)
    ports = {}
    for line in body.splitlines():
        for pid in ("furnace_power_port", "furnace_stress_port"):
            if pid in line:
                m = re.search(r'//\s*\((\d+),(\d+),(\d+)\)', line)
                if m:
                    ports[pid] = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return {
        "dims": dims, "ctrl": ctrl, "total": total,
        "block": n_block, "air": n_air, "free": n_free, "ignored": n_ignored,
        "required": total - n_air - n_free - n_ignored,
        "ports": ports,
        "ids": [re.sub(r'\s+', ' ', a).split(",")[0].strip().strip('"') for k, a in entries if k == "block"],
    }


STATIONS, STATION_ORDER = parse_station_kind()
BAL = parse_station_balance()
LITHO = parse_litho_balance()
FUR = parse_furnace_control()
ZONE = parse_layout("ZoneRefinerLayout.java", ("SIZE_X", "SIZE_Y", "SIZE_Z"))
CRYS = parse_layout("CrystalPullerLayout.java", ("SIZE_X", "SIZE_Y", "SIZE_Z"))


# ── 配方扫描（只读磁盘 JSON）──────────────────────────────────────────────────

def all_recipes():
    out = {}
    for f in sorted(glob.glob(os.path.join(RECIPE, "*.json"))):
        rid = os.path.basename(f)[:-5]
        out[rid] = load_json(f)
    return out


RECIPES = all_recipes()


def rec(rid):
    if rid not in RECIPES:
        raise SystemExit("配方不存在（数据与生成器不符）：" + rid)
    return RECIPES[rid]


def ids_in(obj, acc):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("item", "result", "byproduct", "fail_result", "id") and isinstance(v, str):
                acc.add(v)
            ids_in(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            ids_in(v, acc)


def producers_of(item_id):
    out = []
    for rid in sorted(RECIPES):
        d = RECIPES[rid]
        res = d.get("result", d.get("results"))
        if res is None:
            continue
        if '"%s"' % item_id in json.dumps(res, ensure_ascii=False):
            out.append(rid)
    return out


def consumers_of(item_id):
    out = []
    for rid in sorted(RECIPES):
        d = RECIPES[rid]
        res = json.dumps(d.get("result", d.get("results", {})), ensure_ascii=False)
        if '"%s"' % item_id in res:
            continue
        acc = set()
        ids_in(d, acc)
        if item_id in acc:
            out.append(rid)
    return out


TYPE_ZH = {
    "minecraft:crafting_shaped": "工作台有序合成",
    "minecraft:crafting_shapeless": "工作台无序合成",
    "create:compacting": "压块机",
    "create:cutting": "切割机",
    "create:mixing": "搅拌机",
    "create:mechanical_crafting": "机械合成",
    "create:crushing": "粉碎轮",
    "create:milling": "研磨机",
    "create:pressing": "压片机",
    "unit_operations:process_station": "工位",
    "unit_operations:lithography_exposure": "光刻机",
}


# ── HTML 小件 ────────────────────────────────────────────────────────────────

_ICON_CACHE = {}


def icon_tag(item_id, size=18, from_block=False):
    key = (item_id, from_block)
    if key not in _ICON_CACHE:
        _ICON_CACHE[key] = icon_data(item_id, from_block=from_block)
    data = _ICON_CACHE[key]
    if data is None:
        return ""
    return ('<img class="ico" width="%d" height="%d" alt="" src="%s">'
            % (size, size, data))


def item_chip(item_id, count=1, out=False):
    cls = "chip out" if out else "chip"
    n = '<span class="chip-n">×%s</span>' % count if count and count != 1 else ""
    return ('<span class="%s">%s<span class="cap">%s</span>%s</span>'
            % (cls, icon_tag(item_id), zh(item_id), n))


def fluid_chip(fid, mb=250):
    name = zh(fid)
    return '<span class="chip fluid">%s %d mB</span>' % (name, mb)


def station_chip(rid):
    st = STATIONS[rid]
    power = {"ENERGY": "FE", "KINETIC": "应力", "HYBRID": "FE+应力"}[st["power"]]
    return ('<span class="st-chip"><b>%s</b><span class="st-meta">%s · %s</span></span>'
            % (zh("unit_operations:" + st["block"]), power, rid))


def pct(v):
    return "%g%%" % round(v * 100, 2)


def secs(ticks):
    v = ticks / 20.0
    return ("%g 秒" % round(v, 1))


def power_html(rid):
    st = STATIONS[rid]
    if st["power"] == "ENERGY":
        return '<span class="pw fe">FE 64/t</span>'
    if st["power"] == "KINETIC":
        return '<span class="pw ki">应力 · ≥32 RPM · 8 SU</span>'
    return '<span class="pw hy">FE 64/t + 应力（基座双端口）</span>'


def io_cells(recipe):
    ins = []
    for ing in recipe.get("ingredients", []):
        if "item" in ing:
            ins.append((ing["item"], ing.get("count", 1)))
        elif "tag" in ing:
            ins.append(("#" + ing["tag"], 1))
    outs = [(recipe["result"], recipe.get("result_count", 1))]
    if recipe.get("byproduct"):
        outs.append((recipe["byproduct"], recipe.get("byproduct_count", 1)))
    return ins, outs


def render_io(recipe):
    ins, outs = io_cells(recipe)
    left = "".join(item_chip(i, c) for i, c in ins)
    right = "".join(item_chip(i, c, out=True) for i, c in outs)
    return '<div class="io">%s<span class="arr">→</span>%s</div>' % (left, right)


def render_fluid(recipe, rid):
    st = STATIONS.get(rid)
    if not recipe.get("fluid"):
        return '<span class="muted">—</span>'
    mb = 0
    if st:
        key = {"POLISHER": "POLISHER_MB", "CLEAN": "CLEAN_WATER_MB", "FURNACE": "OXYGEN_MB",
               "DEVELOP": "DEVELOPER_MB", "ETCH": "ETCHANT_MB", "STRIP": "OXYGEN_MB"}.get(st["enum"])
        if key:
            mb = BAL["mbs"][key]
    return fluid_chip(recipe["fluid"], mb)


def station_label(rid):
    st = STATIONS[rid]
    return zh("unit_operations:" + st["block"])


POWER_ZH = {"ENERGY": "FE", "KINETIC": "应力", "HYBRID": "FE+应力"}

# ── 数据模型：10 μm 主链（18 步）+ 掩膜线（12 步）─────────────────────────────

MAIN_10 = [
    ("arc", "fab_arc_silicon", "石英还原成冶金硅"),
    ("zone", "fab_zone_purify", "区域熔炼提纯（多方块）"),
    ("crystal", "fab_crystal_pull", "直拉单晶（多方块）"),
    ("saw", "fab_saw_ingot", "切锭成片"),
    ("polish", "fab_polish_wafer", "机械研磨 + 水"),
    ("clean", "fab_clean_wafer", "超声水洗"),
    ("furnace", "fab_oxidize_wafer", "热氧化成膜"),
    ("spin", "fab_spin_coat_first", "旋涂光刻胶（第 1 层）"),
    ("expose", "lithography_exposure_10um", "光刻曝光（10 μm 掩模版）"),
    ("develop", "fab_develop_10um", "碱液显影"),
    ("etch", "fab_etch_10um", "氯气干法刻蚀"),
    ("strip", "fab_strip_10um", "氧等离子去胶 + 良品判定"),
    ("furnace", "fab_passivate_10um", "钝化（第 1 层封顶）"),
    ("saw", "fab_dice_10um", "划片成裸片"),
    ("die_attach", "fab_die_attach", "贴片 + 点胶 + 引线框架"),
    ("wire_bond", "fab_wire_bond", "金丝键合"),
    ("mold", "fab_mold", "塑封固化"),
    ("test", "fab_test_10um", "探针测试分出良品"),
]

MASK_10 = [
    ("furnace", "fab_fused_silica", "石英块熔成熔融石英"),
    ("polish", "fab_polish_substrate", "熔融石英磨成基板"),
    ("clean", "fab_clean_substrate", "基板清洗"),
    ("sputter", "fab_sputter_chromium", "溅射铬遮光层"),
    ("sputter", "fab_sputter_ar", "溅射氧化铬抗反层"),
    ("spin", "fab_spin_mask_blank", "涂电子束光刻胶"),
    ("ebeam", "fab_ebeam_10um", "电子束直写（10 μm）"),
    ("develop", "fab_mask_develop", "显影"),
    ("etch", "fab_mask_etch", "刻铬"),
    ("strip", "fab_mask_strip", "去胶"),
    ("inspect", "fab_mask_inspect_10um", "缺陷检测（98%）"),
    ("pellicle", "fab_mask_pellicle_10um", "贴防护膜 → 10 μm 掩模版"),
]

TIERS = [
    ("0", "10 μm", "10um", "1 层", "4 片"),
    ("1", "6 μm", "6um", "2 层", "6 片"),
    ("2", "3 μm", "3um", "3 层", "8 片"),
    ("3", "1 μm", "1um", "4 层", "12 片"),
]

# 电子元件素材库：类别 + 角色（磁盘上没有的类别如实留空）
COMPONENTS = [
    ("有源｜芯片", [
        ("chip_10um", "四档芯片", "测试机良品产出"),
        ("chip_6um", "四档芯片", "测试机良品产出"),
        ("chip_3um", "四档芯片", "测试机良品产出"),
        ("chip_1um", "四档芯片", "测试机良品产出"),
    ]),
    ("板卡｜PCB", [
        ("control_pcb", "控制电路板", "所有芯片模组与整机控制件的公共底板"),
    ]),
    ("有源｜IC 模组", [
        ("machine_control_module_10um", "机器控制模块", "芯片 + PCB 的成品模组"),
        ("machine_control_module_6um", "机器控制模块", "芯片 + PCB 的成品模组"),
        ("machine_control_module_3um", "机器控制模块", "芯片 + PCB 的成品模组"),
        ("machine_control_module_1um", "机器控制模块", "量子控制核心的输入"),
    ]),
    ("整机｜控制件", [
        ("quantum_control_core", "量子控制核心", "1 μm 芯片 + 1 μm 模组 → 终端件"),
        ("self_check_shield_module", "自检护盾模块", "1 μm 芯片 + PCB → 终端件"),
        ("quest_command_core", "任务指挥核心", "3 μm 芯片 + PCB → 终端件"),
    ]),
    ("互连 / 封装辅料", [
        ("lead_frame", "引线框架", "贴片工位的承载框架"),
        ("bond_wire", "键合丝", "键合工位的金丝"),
        ("die_attach", "贴片胶", "贴片工位的粘片胶"),
        ("dicing_tape", "划片胶带", "划片工位固定晶圆"),
        ("molding_compound", "塑封料", "塑封工位的包封料"),
        ("pellicle", "防护膜", "贴膜工位的掩模防护膜"),
    ]),
]


# ── 渲染：00 电子元件素材库 ───────────────────────────────────────────────────

def render_components():
    rows = []
    for cat, items in COMPONENTS:
        for i, (cid, role, note) in enumerate(items):
            full = "unit_operations:" + cid
            prods = producers_of(full)
            cons = consumers_of(full)
            if prods:
                p = rec(prods[0])
                how = TYPE_ZH.get(p["type"], p["type"])
                src = '<code>%s</code><span class="sub">%s</span>' % (prods[0], how)
            else:
                src = '<span class="muted">未找到产出配方</span>'
            if cons:
                cons_html = "".join('<code>%s</code>' % c for c in cons)
                status = '<span class="tag ok">已接线</span>'
            else:
                cons_html = '<span class="muted">无下游配方</span>'
                if cid.startswith(("quantum", "self_check", "quest")):
                    status = '<span class="tag term">终端成品</span>'
                else:
                    status = '<span class="tag bare">仅素材</span>'
            catcell = ('<td rowspan="%d" class="catcell">%s</td>' % (len(items), cat)) if i == 0 else ""
            rows.append(
                "<tr>" + catcell +
                '<td><div class="comp">%s<div><b>%s</b><span class="sub">%s</span></div></div></td>'
                % (icon_tag(full, 20), zh(full), role) +
                '<td><code>%s</code></td>' % cid +
                "<td>%s</td>" % src +
                "<td>%s</td>" % cons_html +
                "<td>%s</td>" % status +
                "</tr>")
    # 未注册类别：如实留空
    rows.append(
        '<tr><td class="catcell miss">无源</td>'
        '<td colspan="5" class="misscell">'
        '<b>本工程未注册分立无源元件</b>（电阻 / 电容 / 电感）。素材库里没有对应物品 / 贴图 / 配方，'
        '这里不虚构。</td></tr>')
    rows.append(
        '<tr><td class="catcell miss">传感器 / 执行器</td>'
        '<td colspan="5" class="misscell">'
        '<b>本工程未注册独立传感器 / 继电器 / 接插件 / 线束</b>。'
        '最接近的是上面「整机｜控制件」三件模组，但它们没有接入任何下游配方。</td></tr>')
    head = ('<div class="tablewrap"><table class="comptable">'
            '<thead><tr><th>类别</th><th>元件</th><th>id</th><th>配方来源 / 方式</th>'
            '<th>消费者</th><th>状态</th></tr></thead><tbody>')
    return head + "".join(rows) + "</tbody></table></div>"


def render_tree():
    """元件 → 模组/板卡 → 整机 三级树（只画磁盘上真实存在的边）。"""
    def node(img_id, label, sub):
        return ('<div class="tnode">%s<b>%s</b><span class="sub">%s</span></div>'
                % (icon_tag(img_id, 22), label, sub))

    l1 = "".join(node("unit_operations:chip_" + t[2], t[1] + " 芯片", "测试机良品")
                 for t in TIERS)
    l2 = (node("unit_operations:control_pcb", "控制电路板", "无序合成")
          + "".join(node("unit_operations:machine_control_module_" + t[2],
                         t[1] + " 控制模组", "芯片 + PCB") for t in TIERS))
    l3 = (node("unit_operations:quantum_control_core", "量子控制核心", "1 μm")
          + node("unit_operations:self_check_shield_module", "自检护盾模块", "1 μm")
          + node("unit_operations:quest_command_core", "任务指挥核心", "3 μm"))
    return ('<div class="tree">'
            '<div class="tcol"><div class="tcap">① 元件</div>%s</div>'
            '<div class="tarrow">→<span>合成</span></div>'
            '<div class="tcol"><div class="tcap">② 板卡 / 模组</div>%s</div>'
            '<div class="tarrow">→<span>合成</span></div>'
            '<div class="tcol"><div class="tcap">③ 整机控制件</div>%s</div>'
            '</div>' % (l1, l2, l3))


# ── 渲染：01 10 μm 基础段 ────────────────────────────────────────────────────

def render_main_rows():
    rows = []
    for i, (sid, rid, note) in enumerate(MAIN_10, 1):
        r = rec(rid)
        if sid == "expose":
            power = '<span class="pw fe">FE 1024/t</span>'
            time = '%s · %d FE/次' % (secs(LITHO["ticks"]), LITHO["ticks"] * LITHO["fe_per_tick"])
            chance = '<span class="muted">—</span>'
            fluid = '<span class="muted">—</span>'
            label = "光刻机（多方块）"
            meta = '<code>%s</code>' % rid
            io = ('<div class="io">%s<span class="arr">→</span>%s</div>'
                  % (item_chip(r["wafer"]["item"]) + item_chip(r["reticle"]["item"]),
                     item_chip(r["result"], out=True)))
        else:
            power = power_html(sid)
            if sid == "zone":
                ticks = BAL["ZONE_PASSES"] * 2 * BAL["ZONE_HALF_PASS_TICKS"]
                time = '%g 秒 @32 RPM' % round(ticks / 20.0, 1)
            elif sid == "crystal":
                ticks = int(round(BAL["CRYSTAL_TARGET_LENGTH"]
                                  / FUR["CRYSTAL_PULL_UNITS_PER_TICK_AT_MIN_RPM"]))
                time = '%g 秒 @32 RPM' % round(ticks / 20.0, 1)
            else:
                ticks = BAL["ticks"][STATIONS[sid]["enum"] + "_TICKS"]
                time = secs(ticks)
            chance = pct(r.get("chance", 1.0)) if r.get("chance", 1.0) < 1.0 else '<span class="muted">必成</span>'
            fluid = render_fluid(r, sid)
            label = station_label(sid)
            meta = '<code>%s</code>' % rid
            io = render_io(r)
        extra = ""
        if r.get("fail_result"):
            extra += '<div class="fail">失败 → %s</div>' % item_chip(r["fail_result"])
        if r.get("tier") is not None:
            extra += '<div class="fail">约束 tier=%s</div>' % r["tier"]
        rows.append(
            '<tr><td class="num">%02d</td>'
            '<td><div class="mach"><b>%s</b><span class="sub">%s</span>%s</div></td>'
            % (i, label, note, meta) +
            "<td>%s%s</td>" % (io, extra) +
            "<td>%s</td>" % fluid +
            "<td>%s</td>" % power +
            "<td class=\"nowrap\">%s</td>" % time +
            "<td>%s</td></tr>" % chance)
    return "".join(rows)


def render_mask_rows():
    rows = []
    for i, (sid, rid, note) in enumerate(MASK_10, 1):
        r = rec(rid)
        power = power_html(sid)
        ticks = BAL["ticks"][STATIONS[sid]["enum"] + "_TICKS"]
        chance = pct(r.get("chance", 1.0)) if r.get("chance", 1.0) < 1.0 else '必成'
        rows.append(
            '<tr><td class="num">%02d</td>'
            '<td><b>%s</b><span class="sub">%s</span><code>%s</code></td>'
            % (i, station_label(sid), note, rid) +
            "<td>%s</td>" % render_io(r) +
            "<td>%s</td>" % render_fluid(r, sid) +
            "<td>%s</td>" % power +
            "<td class=\"nowrap\">%s</td><td>%s</td></tr>" % (secs(ticks), chance))
    return "".join(rows)


# ── 渲染：02 6/3/1 μm 上层 ───────────────────────────────────────────────────

def tier_rows():
    rows = []
    for idx, label, key, layers, dice in TIERS:
        strip = rec("fab_strip_" + key)
        inspect = rec("fab_mask_inspect_" + key)
        test = rec("fab_test_" + key)
        dice_r = rec("fab_dice_" + key)
        reveal = ('spin 循环 %d 次（first + %d 个 layer 配方）'
                  % (int(layers.split()[0]), int(layers.split()[0]) - 1))
        if idx == "0":
            reveal = "spin 仅首次（无 layer 循环配方）"
        outs = []
        mod_id = "machine_control_module_" + key
        mod_cons = consumers_of("unit_operations:" + mod_id)
        mod_result_ids = set()
        if mod_cons:
            mod_names = []
            for c in mod_cons:
                res = rec(c).get("result")
                rid2 = res.get("id") if isinstance(res, dict) else res
                mod_result_ids.add(rid2)
                mod_names.append(zh(rid2) if rid2 else c)
            outs.append("芯片 → 控制模组 → " + "、".join(mod_names))
        else:
            outs.append("芯片 → 控制模组（模组无下游）")
        for cid in ("quantum_control_core", "self_check_shield_module", "quest_command_core"):
            core_id = "unit_operations:" + cid
            d = rec("fab_craft_" + cid)
            if core_id in mod_result_ids:
                continue
            if ("unit_operations:chip_" + key) in json.dumps(d, ensure_ascii=False):
                outs.append("芯片 → " + zh(core_id))
        rows.append(
            "<tr>"
            '<td><span class="tierpill">%s</span></td>' % label +
            '<td><code>reticle_%s</code></td>' % key +
            "<td>%s</td>" % reveal +
            '<td class="num">%d 层</td>' % int(layers.split()[0]) +
            '<td class="num">%d 片</td>' % dice_r.get("result_count", 1) +
            "<td>%s</td>" % pct(strip["chance"]) +
            "<td>%s</td>" % pct(inspect["chance"]) +
            "<td>%s</td>" % pct(test["chance"]) +
            "<td>%s</td>" % ("<br>".join(outs) if outs else '<span class="muted">无下游</span>') +
            "</tr>")
    return "".join(rows)


# ── 渲染：03 两座多方块炉 ────────────────────────────────────────────────────

ZONE_DIAGRAM = """Y0 基座  F P P P T / P P P P P / P P P P P
Y1 管道  C H H H v / p · · · · / p H H H c
Y2 顶架  p b b b b / p b b b b / p b b b b
F=furnace_power_port  T=furnace_stress_port  C=控制器
P=firebrick_base  H=heating_coil  v=heat_window  c=firebrick_wall
p=iron_post  b=iron_beam  ·=必需空气（熔区通道）"""

CRYS_DIAGRAM = """Y0 基座   F G T / G G G / G G G
Y1 坩埚   C w s / R K R / s V s
Y2 颈部   s w s / R · R / s V s
Y3 提拉下 s w s / S U S / s V s
Y4 提拉上 s w s / S U S / s V s
Y5 顶盖   s w t / t W t / s t s
F=furnace_power_port  T=furnace_stress_port  C=控制器
G=graphite_base  s=steel_post  R=crystal_heater  K=crucible
w=mica_window  U=pull_chamber  S=steel_shell  t=steel_beam  W=winch_cap
V=自由格（steel_shell / graphite_base / air）  ·=必需空气"""


def port_rows(layout, name):
    fe = layout["ports"].get("furnace_power_port")
    st = layout["ports"].get("furnace_stress_port")
    rows = []
    rows.append("<tr><td>FE 加热输入</td><td><code>furnace_power_port</code></td>"
                "<td>(%d,%d,%d)</td><td>基座结构格 · 朝正面(north)</td>"
                "<td>蓝色端子板 · 块级 FE</td></tr>" % fe)
    rows.append("<tr><td>应力输入</td><td><code>furnace_stress_port</code></td>"
                "<td>(%d,%d,%d)</td><td>基座结构格 · 朝正面(north)</td>"
                "<td>铜色轴孔 · Create 轴</td></tr>" % st)
    rows.append("<tr><td>控制器</td><td><code>%s</code></td>"
                "<td>(%d,%d,%d)</td><td>正面(north)</td>"
                "<td><b>无轴口 / 无 FE 面</b></td></tr>"
                % (name, layout["ctrl"]["CONTROLLER_X"], layout["ctrl"]["CONTROLLER_Y"],
                   layout["ctrl"]["CONTROLLER_Z"]))
    return "".join(rows)


def block_count_html(ids):
    counts = {}
    for i in ids:
        counts[i] = counts.get(i, 0) + 1
    parts = []
    for i in sorted(counts):
        parts.append('<span class="blk">%s<b>%s</b>×%d</span>' % (icon_tag("unit_operations:" + i, 16, True), zh("unit_operations:" + i), counts[i]))
    return "".join(parts)


def render_furnace_block(which):
    if which == "zone":
        L, spec, diagram, name = ZONE, "区域熔炼炉", ZONE_DIAGRAM, "zone_refiner"
        dims = "%d × %d × %d（宽×高×深）" % (L["dims"]["SIZE_X"], L["dims"]["SIZE_Y"], L["dims"]["SIZE_Z"])
        params = [
            ("路径", "%d 个道次；32 RPM 下半程 %d 刻" % (BAL["ZONE_PASSES"], BAL["ZONE_HALF_PASS_TICKS"])),
            ("每道次纯度", "窗口内 +%.2f / 窗口外 +%.2f" % (BAL["ZONE_GAIN_IN_BAND"], BAL["ZONE_GAIN_OUT_BAND"])),
            ("成功阈值", "纯度 ≥ %.2f" % BAL["ZONE_SUCCESS"]),
            ("额外产出", "纯度 ≥ %.2f 再 +1 高纯多晶硅" % BAL["ZONE_BONUS"]),
            ("维护惩罚", "每级 −%d%% 纯度增量" % round(FUR["ZONE_MAINTENANCE_PENALTY"] * 100)),
        ]
        accent = "zone"
    else:
        L, spec, diagram, name = CRYS, "直拉单晶炉", CRYS_DIAGRAM, "crystal_puller"
        dims = "%d × %d × %d（宽×高×深）" % (L["dims"]["SIZE_X"], L["dims"]["SIZE_Y"], L["dims"]["SIZE_Z"])
        params = [
            ("熔体", "1 个高纯多晶硅 = %d 格熔体；每 %d 长度 1 格" % (BAL["CRYSTAL_MELT_PER_INGOT"], BAL["CRYSTAL_LENGTH_PER_MELT"])),
            ("目标长度", "%d（低于 %d 算失败）" % (BAL["CRYSTAL_TARGET_LENGTH"], BAL["CRYSTAL_MIN_LENGTH"])),
            ("品质", "窗口内 +%.3f/刻，出窗口 −%.2f/刻" % (BAL["CRYSTAL_QUALITY_GAIN_PER_TICK"], BAL["CRYSTAL_QUALITY_LOSS_PER_TICK"])),
            ("成功阈值", "品质 ≥ %.2f（≥ %.2f 触发额外产出，概率上限 %d%%）"
             % (BAL["CRYSTAL_QUALITY_SUCCESS"], BAL["CRYSTAL_QUALITY_BONUS"], round(FUR["BONUS_MAX_CHANCE"] * 100))),
            ("维护惩罚", "每级 −%d%% 品质增量" % round(FUR["CRYSTAL_MAINTENANCE_PENALTY"] * 100)),
        ]
        accent = "crys"

    param_rows = "".join("<tr><td>%s</td><td>%s</td></tr>" % (a, b) for a, b in params)
    return (
        '<div class="fbox %s">'
        '<div class="fhead"><div><b>%s</b><span class="sub">%s · <code>%s</code></span></div>'
        '<div class="fstat">%d 格：%d 必需方块 + %d 空气 + %d 自由</div></div>'
        '<div class="fbody">'
        '<div class="fcol">'
        '<h4>尺寸与构成</h4><p>%s；总格数 <b>%d</b>。</p>'
        '<div class="blocks">%s</div>'
        '<h4>示意（authored，正面 = -Z）</h4><pre class="diagram">%s</pre>'
        '</div>'
        '<div class="fcol">'
        '<h4>端口（两路都在基座）</h4>'
        '<div class="tablewrap"><table class="portable"><thead><tr>'
        '<th>接口</th><th>方块</th><th>坐标</th><th>结构</th><th>形态</th></tr></thead><tbody>%s</tbody></table></div>'
        '<h4>物理参数</h4><div class="tablewrap"><table class="portable"><tbody>%s'
        '<tr><td>转速窗口</td><td>%d – %d RPM（反向也认）</td></tr>'
        '</tbody></table></div>'
        '<p class="sub">控制器本身无轴口 / 无 FE 面；两路都从基座结构格进，缺任一路就停。'
        '未成型不加工，允许预装料 / 接电。</p>'
        '</div></div></div>'
        % (accent, spec, name, name, L["total"], L["required"], L["air"], L["free"],
           dims, L["total"], block_count_html(L["ids"]), diagram,
           port_rows(L, name), param_rows, FUR["RPM_BAND_MIN"], FUR["RPM_BAND_MAX"])
    )


# ── 渲染：04 差异 ────────────────────────────────────────────────────────────

def render_sources():
    items = [
        ("工位枚举与端口", "block/StationKind.java"),
        ("工位数值（刻 / 流体 / FE / 应力）", "block/StationBalance.java"),
        ("曝光数值", "block/LithographyBalance.java"),
        ("两座炉物理", "block/FurnaceControl.java"),
        ("区域炉逐格表", "block/ZoneRefinerLayout.java"),
        ("直拉炉逐格表", "block/CrystalPullerLayout.java"),
        ("通用工位配方类型", "recipe/ProcessStationRecipe.java"),
        ("配方 JSON", "data/unit_operations/recipe/（本页读取 %d 个）" % len(RECIPES)),
        ("物品注册", "bootstrap/ModFabItems.java / ModLithoItems.java / ModItems.java"),
        ("语言与贴图", "assets/unit_operations/lang/zh_cn.json · textures/item · textures/block"),
    ]
    return "".join("<li><b>%s</b><code>%s</code></li>" % (a, b) for a, b in items)


# ── CSS / 页面 ───────────────────────────────────────────────────────────────

CSS = """
:root{
  --charcoal:#26231F; --charcoal2:#2e2a25; --charcoal3:#35302a;
  --rice:#A8A292; --rice-hi:#D8D2C4; --rice-lo:#6f6a60;
  --orange:#C4602A; --orange-d:#96481E; --orange-hi:#E0844A;
  --line:#403a33; --ok:#7f9a5a; --warn:#c99a45;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0;overflow-x:hidden}
body{background:var(--charcoal);color:var(--rice);
  font-family:"Segoe UI","Microsoft YaHei",system-ui,-apple-system,"Noto Sans SC",sans-serif;
  line-height:1.62;font-size:15px;-webkit-font-smoothing:antialiased}
.wrap{max-width:1180px;margin:0 auto;padding:32px 20px 84px}
h1,h2,h3,h4{color:var(--rice-hi);font-weight:650;letter-spacing:.3px}
h1{font-size:26px;margin:0 0 6px}
h2{font-size:19px;margin:48px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--line)}
h2 .n{color:var(--orange);font-weight:700;margin-right:10px}
h3{font-size:16px;margin:24px 0 10px;color:var(--orange-hi)}
h4{font-size:13.5px;margin:18px 0 8px;color:var(--rice-hi);text-transform:none;letter-spacing:0}
p{margin:8px 0}
code{font-family:"Cascadia Code",Consolas,monospace;font-size:.84em;color:var(--orange-hi);
  background:#1d1b18;border:1px solid var(--line);border-radius:4px;padding:1px 5px;word-break:break-all}
.sub{color:var(--rice-lo);font-size:12.5px}
.muted{color:var(--rice-lo)}
.lead{max-width:900px}
header.top{margin-bottom:26px}
.badges{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 4px}
.badge{font-size:12px;font-weight:600;padding:3px 10px;border-radius:999px;border:1px solid var(--line);background:#1f1c19}
.badge.ok{color:#cfe0b8;border-color:#4d5e3a;background:#232a1d}
.badge.warn{color:#f0d6a2;border-color:#6b5527;background:#2c2417}
.badge.info{color:#e9c3ab;border-color:#7a4526;background:#2e2118}
.ico{display:inline-block;vertical-align:middle;image-rendering:pixelated;border-radius:3px;flex:none}
.ico-ph{display:inline-block;vertical-align:middle;background:var(--charcoal3);border:1px solid var(--line);border-radius:3px}
.tip{border-left:3px solid var(--orange);padding:11px 15px;background:#2b2219;border-radius:0 8px 8px 0;margin:14px 0}
.tip b{color:var(--orange-hi)}

/* 通用 */
.box{background:var(--charcoal2);border:1px solid var(--line);border-radius:12px;padding:16px 18px}
.tablewrap{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--charcoal2);-webkit-overflow-scrolling:touch}
table{border-collapse:collapse;width:100%;font-size:13px}
th,td{text-align:left;padding:10px 11px;border-bottom:1px solid var(--line);vertical-align:middle}
th{background:#1f1c19;color:var(--rice-hi);font-weight:600;white-space:nowrap}
tbody tr:hover{background:#2b2722}
tbody tr:last-child td{border-bottom:none}
.nowrap{white-space:nowrap}
.num{color:var(--orange);font-weight:700;font-variant-numeric:tabular-nums}
.misscell{color:var(--rice-lo);background:#221f1b;line-height:1.8}
.misscell b{color:#d9b48a}

/* 元件库 */
.comptable{min-width:920px}
.catcell{background:#221f1b;color:var(--rice-hi);font-weight:600;white-space:nowrap;border-right:1px solid var(--line)}
.catcell.miss{color:#b98a63}
.comp{display:flex;align-items:center;gap:10px}
.comp b{color:var(--rice-hi);display:block;line-height:1.3;white-space:nowrap}
.comp .sub{display:block;font-size:11px;white-space:nowrap}
.comptable code{white-space:nowrap;word-break:normal}
.tag{font-size:11px;padding:2px 8px;border-radius:999px;border:1px solid var(--line);white-space:nowrap}
.tag.ok{color:#cfe0b8;border-color:#4d5e3a;background:#232a1d}
.tag.bare{color:#f0d6a2;border-color:#6b5527;background:#2c2417}
.tag.term{color:#9fbcc4;border-color:#3c555c;background:#20302f}
.tree{display:flex;align-items:stretch;gap:0;flex-wrap:wrap;background:var(--charcoal2);
  border:1px solid var(--line);border-radius:12px;padding:16px;margin-top:14px}
.tcol{flex:1 1 220px;min-width:200px;display:flex;flex-direction:column;gap:8px}
.tcap{font-size:11px;color:var(--orange-hi);font-weight:700;letter-spacing:.5px;margin-bottom:2px}
.tnode{display:flex;align-items:center;gap:9px;background:var(--charcoal3);border:1px solid var(--line);
  border-radius:8px;padding:7px 9px}
.tnode b{color:var(--rice-hi);font-size:12.5px;display:block;line-height:1.25}
.tnode .sub{display:block;font-size:10.5px}
.tarrow{flex:0 0 auto;display:flex;flex-direction:column;justify-content:center;align-items:center;
  color:var(--orange);font-size:20px;font-weight:700;padding:0 12px;min-width:56px}
.tarrow span{font-size:10px;color:var(--rice-lo);font-weight:400}

/* 流程表 */
.flowtable{min-width:1080px}
.io{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.arr{color:var(--orange);font-size:17px;font-weight:700;padding:0 2px}
.chip{display:inline-flex;align-items:center;gap:4px;background:var(--charcoal3);
  border:1px solid var(--line);border-radius:7px;padding:2px 6px;font-size:11.5px;color:var(--rice);white-space:nowrap}
.chip.out{border-color:#57452f}
.chip .cap{color:var(--rice);max-width:96px;overflow:hidden;text-overflow:ellipsis}
.chip.out .cap{color:var(--orange-hi)}
.chip-n{color:var(--rice-lo);font-size:10.5px}
.chip.fluid{color:#9fbcc4;border-color:#3c555c;background:#20302f;font-size:11px;white-space:nowrap}
.mach b{color:var(--rice-hi);display:block;line-height:1.3}
.mach .sub{display:block;font-size:11px;margin-bottom:2px}
.mach code{font-size:10.5px}
.fail{font-size:10.5px;color:#c98f6a;margin-top:3px}
.pw{font-size:11px;padding:2px 7px;border-radius:6px;border:1px solid var(--line);white-space:nowrap}
.pw.fe{color:#e7b07f;border-color:#6b4526;background:#2e2118}
.pw.ki{color:#cfe0b8;border-color:#4d5e3a;background:#232a1d}
.pw.hy{color:#e9c3ab;border-color:#7a4526;background:#2e2118}

/* 档位 */
.tiertable{min-width:1040px}
.tierpill{display:inline-block;font-weight:700;color:var(--orange-hi);background:#33251b;
  border:1px solid var(--orange-d);border-radius:999px;padding:2px 11px;white-space:nowrap}

/* 两台炉 */
.fbox{background:var(--charcoal2);border:1px solid var(--line);border-radius:14px;margin:16px 0;overflow:hidden}
.fbox.zone{border-top:3px solid #7a4526}
.fbox.crys{border-top:3px solid #3c555c}
.fhead{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between;
  padding:13px 18px;background:#1f1c19;border-bottom:1px solid var(--line)}
.fhead b{color:var(--rice-hi);font-size:15px}
.fhead .sub{display:block}
.fstat{font-size:12px;color:var(--rice-lo)}
.fbody{display:grid;grid-template-columns:1fr 1fr;gap:18px;padding:16px 18px}
.fcol h4:first-child{margin-top:0}
.blocks{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
.blk{display:inline-flex;align-items:center;gap:4px;background:var(--charcoal3);border:1px solid var(--line);
  border-radius:6px;padding:2px 7px;font-size:11px;color:var(--rice)}
.blk b{color:var(--rice-hi);font-weight:600}
.diagram{background:#1d1b18;border:1px solid var(--line);border-radius:8px;padding:12px;
  font-family:"Cascadia Code",Consolas,monospace;font-size:11.5px;line-height:1.75;color:var(--rice);
  overflow-x:auto;white-space:pre;margin:0}
.portable{min-width:0}
.portable td:first-child{color:var(--rice-hi);white-space:nowrap}
.portable td{padding:8px 10px}

/* 附录 */
.app{list-style:none;padding:0;margin:10px 0}
.app li{padding:8px 0;border-bottom:1px dashed var(--line);font-size:13px;display:flex;flex-wrap:wrap;gap:10px}
.app li:last-child{border-bottom:none}
.app li b{color:var(--rice-hi);min-width:180px}
.app code{font-size:11px}
.diff li{margin:7px 0}
.diff b{color:#d9b48a}
.note{background:#2b2219;border:1px solid #6b5527;border-radius:10px;padding:14px 16px;margin:14px 0}
.note h3{margin-top:0;color:#f0d6a2}
.foot{margin-top:54px;padding-top:16px;border-top:1px solid var(--line);color:var(--rice-lo);font-size:12px}

@media (max-width:860px){
  .wrap{padding:22px 14px 60px}
  h1{font-size:22px}
  .fbody{grid-template-columns:1fr}
  .tree{padding:12px}
  .tarrow{min-width:100%;padding:6px 0;flex-direction:row;gap:8px}
  .app li b{min-width:100%}
}
"""


def build_html():
    main_rows = render_main_rows()
    mask_rows = render_mask_rows()
    tier_body = tier_rows()
    total_fe = BAL["fe_per_tick"] * BAL["ticks"]["FURNACE_TICKS"]

    doc = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>精密电子加工 · 路线与配方（预览）</title>
<style>%(css)s</style>
</head>
<body>
<div class="wrap">

<header class="top">
  <h1>精密电子加工 · 路线与配方（预览）</h1>
  <div class="badges">
    <span class="badge ok">已实装数据</span>
    <span class="badge warn">未实机</span>
    <span class="badge info">数值待调</span>
  </div>
  <p class="lead sub">口径：<b>先把 10 μm 基础段做成骨架</b>，6 / 3 / 1 μm 是同一条线上的精度上探，不是另一条线。
  本页全部内容从工程磁盘读取：19 个工位（17 单方块 + 2 座多方块竖炉）、%(nrecipes)d 条配方 JSON、
  真实的 16×16 物品 / 方块贴图。数值来自 <code>StationBalance</code> / <code>LithographyBalance</code> /
  <code>FurnaceControl</code> 三个纯类，页面不另抄一份。仅预览，未进游戏验证。</p>
</header>

<h2><span class="n">00</span>电子元件素材库（地基元件）</h2>
<div class="tip">
<b>先摆事实：</b>工程里实际注册的“电子元件”只有<b>芯片、控制电路板、控制模组、封装辅料</b>四类。
分立无源件（电阻 / 电容 / 电感）和独立传感器 / 接插件<b>没有注册</b>——素材库里也没有对应贴图。
下表按“元件 → 模组 / 板卡 → 整机”组织，只写磁盘上真实存在的配方与消费者；没有下游的如实标注。
</div>

%(comp)s

<h3>元件 → 模组 / 板卡 → 整机</h3>
%(tree)s
<p class="sub">箭头只代表“磁盘上有这条合成配方”，不代表已接入机器或玩法。10 / 6 / 3 μm 的控制模组目前没有下游配方；
量子控制核心、自检护盾模块、任务指挥核心是链尾成品，也没有再被任何配方消费。</p>

<h2><span class="n">01</span>10 μm 基础段（骨架）</h2>
<p class="lead">这条线是全部精密电子的地基：<b>18 个工序</b>从石英走到第一块 10 μm 芯片。
前 3 步是硅的提纯与成锭（其中后两步是多方块竖炉），之后进入晶圆前道、曝光、后道封装测试。
下表每一行的机器、时间、动力、流体都直接由 <code>StationBalance</code> 与配方 JSON 计算。</p>

<div class="tablewrap">
<table class="flowtable">
<thead><tr><th>#</th><th>工位 / 配方</th><th>输入 → 输出</th><th>流体 / 气体</th><th>动力</th><th>时间</th><th>成功率</th></tr></thead>
<tbody>%(main)s</tbody>
</table>
</div>
<p class="sub">说明：FE 工位按 %(fe)d FE/t 计；应力工位需 ≥%(rpm)g RPM、占 %(su)g SU；
高温炉氧化一次约 %(total_fe)d FE。两台多方块竖炉<b>不走固定刻数</b>，按物理推进
（区域炉 3 个道次、直拉炉拉满 100 长度），表中给出 32 RPM 估值；细节见 03。
曝光是独立的光刻机（多方块），不在 19 个通用工位内，每次 %(ltick)d 刻、%(lfe)d FE/t，合计 %(ltot)d FE。</p>

<h3>10 μm 掩模线（第一块掩模版之后才有机器可复制）</h3>
<p class="sub">首块 <code>reticle_10um</code> 只能手工合成（高纯石英 → 手磨基板 → 手涂铬胶 → 工作台压出）；
造电子束直写站的本体还要再消耗一块 <code>reticle_10um</code>。之后用直写站量产同档掩模版；
空芯片槽直写 10 μm，有芯片时每块掩模版扣 %(chipdur)d 点芯片耐久。</p>
<div class="tablewrap">
<table class="flowtable">
<thead><tr><th>#</th><th>工位 / 配方</th><th>输入 → 输出</th><th>流体 / 气体</th><th>动力</th><th>时间</th><th>成功率</th></tr></thead>
<tbody>%(mask)s</tbody>
</table>
</div>

<h2><span class="n">02</span>6 / 3 / 1 μm（从地基往上长）</h2>
<p class="lead"><b>上层不新增机器。</b>同一套 19 工位、同一台光刻机、同一批工序，只拧四个旋钮：
掩模版精度、光刻层数、每片划出的裸片数、各环节良品率。换句话说，先把 10 μm 跑通，才有资格换更高精度的掩模版。</p>
<div class="tablewrap">
<table class="tiertable">
<thead><tr><th>档位</th><th>掩模版</th><th>光刻循环</th><th>层数</th><th>每片裸片</th>
<th>去胶/检测良品率</th><th>掩模检测良品率</th><th>测试良品率</th><th>芯片去向</th></tr></thead>
<tbody>%(tiers)s</tbody>
</table>
</div>
<div class="tip">
<b>解锁链：</b>空芯片槽直写 10 μm → 产出 10 μm 芯片后可用 10 / 6 μm 掩模版 → 6 μm 芯片解锁 10 / 6 / 3 μm →
3 μm 或 1 μm 芯片解锁全部。每高一档，掩模版更贵、层数更多、良品率更低，但设备与工序完全复用。
</div>

<h2><span class="n">03</span>两座多方块竖炉</h2>
<p class="lead">区域熔炼炉与直拉单晶炉是基础段里唯一需要“搭结构”的机器。两座都是 <b>FE 加热 + 应力运动</b> 的双动力，
<b>两个接口都做在基座结构格里</b>；控制器本身没有轴口、也没有 FE 面。</p>
%(zone)s
%(crys)s

<h2><span class="n">04</span>数据来源与差异</h2>
<h3>数据来源</h3>
<ul class="app">%(sources)s</ul>

<h3>发现的差异（不掩盖）</h3>
<ul class="diff">
  <li><b>没有分立电子元件：</b>电阻 / 电容 / 电感 / 二极管 / 三极管 / 接插件 / 传感器 / 线束在工程里<b>均未注册</b>。
  本页 00 节只能盘点实际存在的芯片、PCB、控制模组与封装辅料；“无源”“传感器/执行器”两行如实留空。</li>
  <li><b>控制模组未接线：</b><code>machine_control_module_10um / 6um / 3um</code> 只有合成配方、没有任何下游消费者；
  仅 1 μm 模组进入量子控制核心。三件整机控制件（量子核心 / 护盾模块 / 任务指挥核心）同样是链尾，无再消费配方。</li>
  <li><b>基础段缺工序：</b>任务书骨架里提到的“掺杂 / 扩散”“CMP”“主线薄膜 / 溅射”在本工程<b>没有对应工位或配方</b>。
  溅射镀膜站只服务掩模线的铬 / 氧化铬，不在晶圆主线上。基础段实际是 18 步，不是把 1970s 全流程照搬。</li>
  <li><b>良品率写在“去胶”与“测试”里：</b>晶圆检测没有独立工位；<code>fab_strip_*</code> 产图案化晶圆时掷一次良品率，
  <code>fab_test_*</code> 在测试机掷第二次。掩模检测另在 <code>inspect_station</code> 完成。</li>
  <li><b>抛光有两条路：</b><code>fab_polish_wafer</code> 用石英粉，<code>rock_polish_wafer_alumina</code> 用氧化铝，产物同为抛光硅片。</li>
  <li><b>两座炉的固定刻数不参与完成判定：</b><code>StationBalance</code> 里区域炉 %(ztick)d 刻 / 直拉炉 %(ctick)d 刻
  只给 JEI 与传送带分母看；实际完成由 <code>tickZone</code> / <code>tickPull</code> 的物理推进决定
  （3 道次 / 拉满 100 长度），32 RPM 下约 36 秒 / 20 秒。</li>
  <li><b>两座炉的“格数”口径：</b>区域炉 %(ztotal)d 格 = %(zreq)d 必需方块 + %(zair)d 必需空气；
  直拉炉 %(ctotal)d 格 = %(creq)d 必需方块 + %(cair)d 必需空气 + %(cfree)d 自由格（钢壳 / 石墨 / 空气三选一）。</li>
  <li><b>未实机：</b>以上全部为代码与数据层事实；右键手势、成型判定、蓝图粘贴、光刻机实跑均未进游戏验收。</li>
</ul>

<div class="foot">
  生成器：<code>工具/gen_fab_route_preview.py</code>（单文件、离线、0 外链）。只读工程数据，不修改 Java / 资源 / 配方 / 世界生成。
</div>

</div>
</body>
</html>
""" % {
        "css": CSS,
        "nrecipes": len(RECIPES),
        "comp": render_components(),
        "tree": render_tree(),
        "main": main_rows,
        "mask": mask_rows,
        "tiers": tier_body,
        "zone": render_furnace_block("zone"),
        "crys": render_furnace_block("crystal"),
        "sources": render_sources(),
        "fe": BAL["fe_per_tick"],
        "rpm": BAL["min_rpm"],
        "su": BAL["stress_su"],
        "total_fe": total_fe,
        "ltick": LITHO["ticks"],
        "lfe": LITHO["fe_per_tick"],
        "ltot": LITHO["ticks"] * LITHO["fe_per_tick"],
        "chipdur": LITHO["chip_per_reticle"],
        "ztotal": ZONE["total"], "zreq": ZONE["required"], "zair": ZONE["air"],
        "ctotal": CRYS["total"], "creq": CRYS["required"], "cair": CRYS["air"], "cfree": CRYS["free"],
        "ztick": BAL["ticks"]["ZONE_REFINER_TICKS"],
        "ctick": BAL["ticks"]["CRYSTAL_PULLER_TICKS"],
    }
    return doc


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    doc = build_html()
    with open(OUT_HTML, "w", encoding="utf-8", newline="\n") as f:
        f.write(doc)
    print("写出:", OUT_HTML)
    print("字节:", os.path.getsize(OUT_HTML))
    print("工位:", len(STATIONS), "配方 JSON:", len(RECIPES))
    print("10μm 主链:", len(MAIN_10), "步；掩模线:", len(MASK_10), "步")
    print("区域炉:", ZONE["total"], "格", ZONE["required"], "必需 +", ZONE["air"], "空气;",
          "端口", ZONE["ports"])
    print("直拉炉:", CRYS["total"], "格", CRYS["required"], "必需 +", CRYS["air"], "空气 +",
          CRYS["free"], "自由;", "端口", CRYS["ports"])


if __name__ == "__main__":
    main()
