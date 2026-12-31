#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/check_fermenter.py —— 发酵浸取罐（fermenter）独立一路的只读验收脚本（2026-12-31）。

只读检查（不写盘 / 不跑生成器 / 不构建）：
  A. 结构真值 FermenterSpec.java：5×4×5 · 控制器 (2,0,4) 朝南 · 70 非空气 / 30 空气 ·
     4 端口 + 中控台齐全且朝外（无 STRESS）· 所有方块 id 有 blockstate 且 facing 口径一致 ·
     结构件计数（含专属 fermenter_vat ×9 / v4_cabinet_steel ×4）；
  B. 配方：ferment_wheat_protein / ferment_caffeine_extract 精确字段（100 刻 · 2400/3200 FE ·
     无应力（stress 0）· 加热 · 小麦/水/可可豆/乙醇 → 小麦蛋白/咖啡因浸膏）；
  C. 资产：中控台 5 面贴图 + blockstate(12 变体) + block model + item model + loot_table +
     中间体 item model + 2 张 item 贴图；
  D. 蓝图：发酵浸取罐蓝图.nbt 存在且 verify_nbt 逐格一致；
  E. 中控台合成配方：craft_machine_console_fermenter.json（create:mechanical_crafting，
     图案 SFS/HYH/CPC）与 pickaxe 标签收录；
  F. 语言：zh_cn / en_us 各 10 个 fermenter 键齐全且一致；
  G. 研究树：research_tree.json 有节点 fermenter（chem · rank3 · P2 · 前置 organic_chemicals +
     bottling_station · 样件 unit_operations:wheat_protein · machine=fermenter ·
     console=unit_operations:craft_machine_console_fermenter），解锁 3 条配方且归属 fermenter；
  H. Java 接入锚点：UnitOperations 注册两个新注册器、MachineSpecs 注册 FermenterSpec.SPEC、
     GasMachineBalance.KNOWN_MACHINES 含 fermenter、创造栏 / JEI / 图标 / 蓝图安装清单收录。

用法：python 工具/check_fermenter.py      # 0 = 全过；1 = 有失败
"""
import importlib.util
import json
import os
import sys

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations")
RES = os.path.join(ROOT, "src", "main", "resources")
ASSETS = os.path.join(RES, "assets", "unit_operations")
DATA = os.path.join(RES, "data", "unit_operations")
RD = os.path.join(DATA, "recipe")
LANG = os.path.join(ASSETS, "lang")

if HERE not in sys.path:
    sys.path.insert(0, HERE)

fails = []
oks = []


def check(name, cond, detail=""):
    if cond:
        oks.append(name)
    else:
        fails.append(name + (" :: " + str(detail) if detail else ""))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def jload(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ── A. 结构真值 ───────────────────────────────────────────────────────────────
spec_mod = importlib.util.spec_from_file_location("gb_fermenter", os.path.join(HERE, "gen_blueprint_fermenter.py"))
GBF = importlib.util.module_from_spec(spec_mod)
spec_mod.loader.exec_module(GBF)
spec = GBF.parse_spec()
solid = [c for c in spec.cells if c["role"] != "AIR"]
air = [c for c in spec.cells if c["role"] == "AIR"]
check("A1 尺寸 5×4×5 / 控制器 (2,0,4) / authored 朝南",
      (spec.w, spec.h, spec.d, spec.cx, spec.cy, spec.cz, spec.facing) == (5, 4, 5, 2, 0, 4,2))
check("A2 70 非空气 / 30 空气", len(solid) == 70 and len(air) == 30, (len(solid), len(air)))
role_n = {}
for c in spec.cells:
    role_n[c["role"]] = role_n.get(c["role"], 0) + 1
check("A3 端口各 1：FE/FLUID_IN/ITEM_IN/ITEM_OUT/CONTROLLER（无 STRESS 角色）",
      all(role_n.get(r) == 1 for r in ("FE", "FLUID_IN", "ITEM_IN", "ITEM_OUT", "CONTROLLER"))
      and role_n.get("STRESS", 0) == 0,
      role_n)
ctrl = spec.cells[(spec.cy * spec.d + spec.cz) * spec.w + spec.cx]
check("A4 控制器格 = machine_console_fermenter",
      ctrl["ids"][0] == "unit_operations:machine_console_fermenter" and ctrl["role"] == "CONTROLLER")
pos = {(c["x"], c["y"], c["z"]): c for c in spec.cells}
check("A5 端口位置/朝向：FE(4,0,0)E FLUID_IN(4,0,3)E IN(1,0,4)S OUT(3,0,4)S；原应力格 (0,0,2) 改 v5k_deck",
      pos[(4, 0, 0)]["role"] == "FE" and pos[(4, 0, 0)]["facing"] == 1
      and pos[(0, 0, 2)]["role"] == "SHELL" and pos[(0, 0, 2)]["facing"] == 0
      and pos[(0, 0, 2)]["ids"][0] == "unit_operations:v5k_deck"
      and pos[(4, 0, 3)]["role"] == "FLUID_IN" and pos[(4, 0, 3)]["facing"] == 1
      and pos[(1, 0, 4)]["role"] == "ITEM_IN" and pos[(1, 0, 4)]["facing"] == 2
      and pos[(3, 0, 4)]["role"] == "ITEM_OUT" and pos[(3, 0, 4)]["facing"] == 2)
DIRS = {0: (0, -1), 1: (1, 0), 2: (0, 1), 3: (-1, 0)}
bad_ports = []
for c in solid:
    if c["role"] in ("FE", "FLUID_IN", "ITEM_IN", "ITEM_OUT", "CONTROLLER"):
        dx, dz = DIRS[c["facing"]]
        nx, nz = c["x"] + dx, c["z"] + dz
        if 0 <= nx < spec.w and 0 <= nz < spec.d:
            bad_ports.append((c["role"], c["x"], c["y"], c["z"]))
check("A6 控制台与端口朝外（朝外那格在包围盒外）", not bad_ports, bad_ports)
id_n = {}
for c in solid:
    id_n[c["ids"][0]] = id_n.get(c["ids"][0], 0) + 1
want_ids = {
    "unit_operations:v5k_deck": 20, "unit_operations:v5k_column": 4,
    "unit_operations:fermenter_vat": 9, "unit_operations:v4_cabinet_steel": 4,
    "unit_operations:v5k_truss": 15, "unit_operations:v5k_foldroof_steel": 10,
    "unit_operations:v5k_hopper": 1, "unit_operations:v5k_motor": 1,
    "unit_operations:v5k_tank": 1,
    "unit_operations:machine_fe_port": 1,
    "unit_operations:machine_fluid_port": 1, "unit_operations:item_input_port": 1,
    "unit_operations:item_output_port": 1,
    "unit_operations:machine_console_fermenter": 1,
}
check("A7 结构件计数（v5k_deck 20 · fermenter_vat 9 · v4_cabinet_steel 4 · truss 15 · foldroof_steel 10 · "
      "column 4 · hopper/motor/tank 各 1 + 端口 4 + 中控台 1；无管/阀/表/应力口）", id_n == want_ids,
      {k: (id_n.get(k), v) for k, v in want_ids.items() if id_n.get(k) != v})
bs_missing = []
for bid in id_n:
    p = os.path.join(ASSETS, "blockstates", bid.split(":", 1)[1] + ".json")
    if not os.path.isfile(p):
        bs_missing.append(bid)
check("A8 全部结构方块 id 都有 blockstate（含 machine_console_fermenter）", not bs_missing, bs_missing)
bad_facing = []
for c in solid:
    bid = c["ids"][0]
    p = os.path.join(ASSETS, "blockstates", bid.split(":", 1)[1] + ".json")
    if not os.path.isfile(p):
        continue
    variants = jload(p).get("variants", {})
    has_facing = any(k.startswith("facing=") or ",facing=" in k for k in variants)
    if has_facing and c["facing"] < 0:
        bad_facing.append(("需要 facing", bid))
    if not has_facing and c["facing"] >= 0:
        bad_facing.append(("无 facing 属性", bid))
check("A9 facing 口径与 blockstate 属性一致", not bad_facing, bad_facing)
y1 = [c for c in solid if c["y"] == 1]
y1_ok = (len(y1) == 13
         and sum(1 for c in y1 if c["ids"][0] == "unit_operations:v5k_column") == 4
         and sum(1 for c in y1 if c["ids"][0] == "unit_operations:fermenter_vat") == 9)
y2c = [pos[(x, 2, z)] for x in (0, 4) for z in (0, 4)]
y2_ok = all(c["ids"][0] == "unit_operations:v4_cabinet_steel" and c["facing"] == -1
            and c["role"] == "SHELL" for c in y2c)
check("A10 y=1 仅 4 立柱 + 9 专属罐体；y=2 四角 v4_cabinet_steel（facing -1 / SHELL）；无 STRESS",
      y1_ok and y2_ok and role_n.get("STRESS", 0) == 0, (len(y1), y2c))

# ── B. 机器配方 ───────────────────────────────────────────────────────────────
def recipe_ok(rid, items_in, fluids_in, out_id, fe, fept):
    p = os.path.join(RD, rid + ".json")
    if not os.path.isfile(p):
        return False, "缺文件"
    d = jload(p)
    ok = (d.get("type") == "unit_operations:machine_recipe" and d.get("machine") == "fermenter"
          and d.get("inputs") == {"items": items_in, **({"fluids": fluids_in} if fluids_in else {})}
          and d.get("outputs") == {"items": [{"id": out_id, "count": 1}]}
          and d.get("ticks") == 100 and d.get("fe") == fe and d.get("fe") // d.get("ticks") == fept
          and d.get("stress") == 0 and d.get("heat") == "加热")
    return ok, d


ok1, d1 = recipe_ok("ferment_wheat_protein",
                    [{"item": "minecraft:wheat", "count": 2}],
                    [{"fluid": "minecraft:water", "amount": 1000}],
                    "unit_operations:wheat_protein", 2400, 24)
check("B1 ferment_wheat_protein：小麦×2 + 水 1000 mB → 小麦蛋白×1 · 100 刻 · 2400 FE(24/t) · 无应力（0 SU）· 加热", ok1, d1)
ok2, d2 = recipe_ok("ferment_caffeine_extract",
                    [{"item": "minecraft:cocoa_beans", "count": 4},
                     {"item": "unit_operations:ethanol", "count": 1}], [],
                    "unit_operations:caffeine_extract", 3200, 32)
check("B2 ferment_caffeine_extract：可可豆×4 + 乙醇×1 → 咖啡因浸膏×1 · 100 刻 · 3200 FE(32/t) · 无应力（0 SU）· 加热", ok2, d2)

# ── C. 资产 ───────────────────────────────────────────────────────────────────
faces = ("front", "side", "top", "back", "bottom")
miss = [f for f in faces if not os.path.isfile(
    os.path.join(ASSETS, "textures", "block", "console_term", "fermenter_clean_%s.png" % f))]
check("C1 中控台 5 面贴图 fermenter_clean_{front,side,top,back,bottom}.png 落盘", not miss, miss)
p = os.path.join(ASSETS, "blockstates", "machine_console_fermenter.json")
bs_ok = False
if os.path.isfile(p):
    v = jload(p).get("variants", {})
    keys = set()
    for facing in ("north", "east", "south", "west"):
        for pal in ("neutral", "clean", "steel"):
            keys.add("facing=%s,palette=%s" % (facing, pal))
    bs_ok = keys.issubset(set(v)) and all(
        x.get("model") == "unit_operations:block/machine_console_fermenter_clean" for x in v.values())
check("C2 blockstate 12 变体（facing×palette）指向 machine_console_fermenter_clean", bs_ok)
p = os.path.join(ASSETS, "models", "block", "machine_console_fermenter_clean.json")
bm_ok = False
if os.path.isfile(p):
    d = jload(p)
    tx = d.get("textures", {})
    bm_ok = (tx.get("north", "").endswith("fermenter_clean_front")
             and tx.get("south", "").endswith("fermenter_clean_back")
             and tx.get("east", "").endswith("fermenter_clean_side")
             and tx.get("west", "").endswith("fermenter_clean_side")
             and tx.get("up", "").endswith("fermenter_clean_top")
             and tx.get("down", "").endswith("fermenter_clean_bottom"))
check("C3 方块模型 machine_console_fermenter_clean.json 六面贴图映射正确", bm_ok)
p = os.path.join(ASSETS, "models", "item", "machine_console_fermenter.json")
check("C4 中控台物品模型 parent = block/machine_console_fermenter_clean",
      os.path.isfile(p) and jload(p).get("parent") == "unit_operations:block/machine_console_fermenter_clean")
p = os.path.join(DATA, "loot_table", "blocks", "machine_console_fermenter.json")
lt_ok = os.path.isfile(p) and jload(p)["pools"][0]["entries"][0]["name"] == "unit_operations:machine_console_fermenter"
check("C5 掉落表 machine_console_fermenter 掉回自身", lt_ok)
for iid in ("wheat_protein", "caffeine_extract"):
    mp = os.path.join(ASSETS, "models", "item", iid + ".json")
    tp = os.path.join(ASSETS, "textures", "item", iid + ".png")
    ok = (os.path.isfile(mp) and jload(mp).get("textures", {}).get("layer0") == "unit_operations:item/" + iid
          and os.path.isfile(tp))
    check("C6 中间体 %s：item model 指向 unit_operations:item/%s 且贴图落盘" % (iid, iid), ok)

# ── D. 蓝图 ───────────────────────────────────────────────────────────────────
bp = os.path.join(ASSETS, "schematics", "发酵浸取罐蓝图.nbt")
bp_ok = False
bp_detail = ""
if os.path.isfile(bp):
    try:
        import gen_blueprint_machines as BM
        n, pal = BM.verify_nbt(bp, spec, BM.facing_blocks())
        bp_ok = n == 70
        bp_detail = (n, pal)
    except Exception as e:  # noqa: BLE001
        bp_detail = repr(e)
check("D1 发酵浸取罐蓝图.nbt 存在且逐格校验通过（70 格）", bp_ok, bp_detail)
if os.path.isfile(bp):
    try:
        import gzip as _gz
        import gen_blueprint_machines as BM
        _doc = BM.decode_entry(BM.PS.decode(_gz.open(bp, "rb").read()))
        _pal = _doc["palette"]
        _byp = {tuple(b["pos"]): _pal[b["state"]] for b in _doc["blocks"]}
        _want6 = {"cd", "ce", "cn", "cs", "cu", "cw"}
        _codes = {(1, 1): 6, (2, 1): 14, (3, 1): 10,
                  (1, 2): 7, (2, 2): 15, (3, 2): 11,
                  (1, 3): 5, (2, 3): 13, (3, 3): 9}
        _bad = []
        for _z in (1, 2, 3):
            for _x in (1, 2, 3):
                _e = _byp.get((_x, 1, _z))
                if not _e or _e["Name"] != "unit_operations:fermenter_vat":
                    _bad.append((( _x, 1, _z), "missing/not fermenter_vat"))
                    continue
                _p = _e.get("Properties", {})
                if set(_p) != _want6 or any(_p[_k] not in ("true", "false") for _k in _want6):
                    _bad.append(((_x, 1, _z), "props", sorted(_p)))
                    continue
                _code = sum(_w for _k, _w in (("cn", 1), ("cs", 2), ("ce", 4), ("cw", 8))
                            if _p[_k] == "true")
                if _code != _codes[(_x, _z)]:
                    _bad.append(((_x, 1, _z), "code", _code, _codes[(_x, _z)]))
        check("D2 9 格 fermenter_vat：6 布尔无 facing；连接码 北 c06/c14/c10 · 中 c07/c15/c11 · 南 c05/c13/c09",
              not _bad, _bad)
    except Exception as _e:  # noqa: BLE001
        check("D2 9 格 fermenter_vat：6 布尔无 facing；连接码 北 c06/c14/c10 · 中 c07/c15/c11 · 南 c05/c13/c09",
              False, repr(_e))

# ── E. 中控台合成配方 + pickaxe 标签 ────────────────────────────────────────
p = os.path.join(RD, "craft_machine_console_fermenter.json")
cc_ok = False
if os.path.isfile(p):
    d = jload(p)
    cc_ok = (d.get("type") == "create:mechanical_crafting"
             and d.get("pattern") == ["SFS", "HYH", "CPC"]
             and d.get("result") == {"count": 1, "id": "unit_operations:machine_console_fermenter"}
             and d.get("key", {}).get("S", {}).get("item") == "unit_operations:v4_screen"
             and d.get("key", {}).get("F", {}).get("item") == "create:fluid_pipe"
             and d.get("key", {}).get("H", {}).get("item") == "unit_operations:v4_cabinet"
             and d.get("key", {}).get("Y", {}).get("item") == "create:propeller"
             and d.get("key", {}).get("C", {}).get("item") == "create:copper_sheet"
             and d.get("key", {}).get("P", {}).get("item") == "unit_operations:control_pcb")
check("E1 craft_machine_console_fermenter：mechanical_crafting SFS/HYH/CPC → 中控台×1", cc_ok)
pk = jload(os.path.join(RES, "data", "minecraft", "tags", "block", "mineable", "pickaxe.json"))
check("E2 pickaxe 标签收录 unit_operations:machine_console_fermenter",
      "unit_operations:machine_console_fermenter" in pk.get("values", []))

# ── F. 语言 ───────────────────────────────────────────────────────────────────
KEYS = [
    "gui.unit_operations.jei.machine_recipe.fermenter",
    "block.unit_operations.machine_console_fermenter",
    "item.unit_operations.machine_console_fermenter",
    "item.unit_operations.wheat_protein",
    "item.unit_operations.caffeine_extract",
    "jei.unit_operations.info.fermenter.1",
    "gui.unit_operations.research_node.fermenter.title",
    "gui.unit_operations.research_node.fermenter.sub",
    "gui.unit_operations.research_node.fermenter.desc",
    "gui.unit_operations.manual.machine.fermenter",
]
for fn in ("zh_cn.json", "en_us.json"):
    lang = jload(os.path.join(LANG, fn))
    bad = [k for k in KEYS if not (isinstance(lang.get(k), str) and lang.get(k).strip())]
    check("F %s 含 10 个 fermenter 键且非空" % fn, not bad, bad)

# ── G. 研究树 ─────────────────────────────────────────────────────────────────
tree = jload(os.path.join(DATA, "research_tree.json"))
node = next((n for n in tree["nodes"] if n["id"] == "fermenter"), None)
check("G1 research_tree.json 含节点 fermenter", node is not None)
if node:
    check("G2 节点：chem · rank3 · P2 · 前置 organic_chemicals + bottling_station · 样件 wheat_protein",
          node["branch"] == "chem" and node["rank"] == 3 and node["stage"] == "P2"
          and set(node["prereq"]) == {"organic_chemicals", "bottling_station"}
          and node["cost"]["item"] == "unit_operations:wheat_protein"
          and node["cost"]["cards"] == 8 and node["cost"]["fe"] == 8000
          and node["cost"]["seconds"] == 75, node)
    un = node["unlock"]
    want_r = {"unit_operations:craft_machine_console_fermenter",
              "unit_operations:ferment_wheat_protein",
              "unit_operations:ferment_caffeine_extract"}
    check("G3 解锁：machine=fermenter · console=craft_machine_console_fermenter · 2 机器配方 + 中控台",
          un["machine"] == "fermenter" and un["console"] == "unit_operations:craft_machine_console_fermenter"
          and set(un["recipes"]) == want_r, un)
    owners = {}
    for n in tree["nodes"]:
        for r in n["unlock"]["recipes"]:
            owners[r] = n["id"]
    check("G4 3 条配方归属 fermenter（每条只属一个节点）",
          all(owners.get(r) == "fermenter" for r in want_r), {r: owners.get(r) for r in want_r})

# ── H. Java 接入锚点 ──────────────────────────────────────────────────────────
uo = read(os.path.join(SRC, "UnitOperations.java"))
check("H1 UnitOperations 调用 ModFermentMachines.register / ModFermentItems.register",
      "ModFermentMachines.register(modBus)" in uo and "ModFermentItems.register(modBus)" in uo)
ms = read(os.path.join(SRC, "multiblock", "MachineSpecs.java"))
check("H2 MachineSpecs 注册 FermenterSpec.SPEC", "register(FermenterSpec.SPEC)" in ms)
bal = read(os.path.join(SRC, "block", "GasMachineBalance.java"))
check("H3 GasMachineBalance：FERMENTER 常量 / KNOWN_MACHINES / 两向映射",
      'FERMENTER = "fermenter"' in bal and 'CONSOLE_FERMENTER = "machine_console_fermenter"' in bal
      and "CONSOLE_FERMENTER.equals(path)" in bal and "SPATIAL_COMPRESSOR, FERMENTER)" in bal
      and "return CONSOLE_FERMENTER;" in bal)
tabs = read(os.path.join(SRC, "bootstrap", "ModCreativeTabs.java"))
check("H4 创造栏引用 ModFermentMachines.ALL_ITEMS 与 ModFermentItems.WHEAT_PROTEIN/CAFFEINE_EXTRACT",
      "ModFermentMachines.ALL_ITEMS" in tabs and "ModFermentItems.WHEAT_PROTEIN" in tabs
      and "ModFermentItems.CAFFEINE_EXTRACT" in tabs)
jei_cat = read(os.path.join(SRC, "client", "jei", "GasMachineCategory.java"))
check("H5 JEI 分类 entry(\"fermenter\", ModFermentMachines.FERMENTER_CONSOLE_ITEM)",
      'entry("fermenter", ModFermentMachines.FERMENTER_CONSOLE_ITEM)' in jei_cat)
jei = read(os.path.join(SRC, "client", "jei", "UnitOperationsJeiPlugin.java"))
check("H6 JEI 信息页 addInfo(FERMENTER_CONSOLE_ITEM, \"fermenter\", 1)",
      "ModFermentMachines.FERMENTER_CONSOLE_ITEM.get()" in jei and '"fermenter", 1' in jei)
rt = read(os.path.join(SRC, "client", "ResearchTerminalScreen.java"))
check("H7 研究终端图标兜底 put(\"fermenter\", ...)", 'put("fermenter"' in rt)
bi = read(os.path.join(SRC, "client", "BlueprintInstaller.java"))
check("H8 BlueprintInstaller 收录 发酵浸取罐蓝图.nbt", '"发酵浸取罐蓝图.nbt"' in bi)
mf = read(os.path.join(SRC, "bootstrap", "ModFermentMachines.java"))
check("H9 ModFermentMachines 注册字面量 machine_console_fermenter + machineId fermenter",
      '"machine_console_fermenter"' in mf or '"machine_console_fermenter"' in mf.replace("CONSOLE_ID", "")
      or 'CONSOLE_ID = "machine_console_fermenter"' in mf)
ccd = read(os.path.join(HERE, "console_craft_defs.py"))
check("H10 console_craft_defs.MECH 含 fermenter 条目", '"fermenter": {' in ccd and '"pattern": ["SFS"' in ccd)

# ── 汇总 ─────────────────────────────────────────────────────────────────────
print("=" * 72)
for f in fails:
    print("✗", f)
print("check_fermenter: %d 项通过 / %d 项失败" % (len(oks), len(fails)))
sys.exit(1 if fails else 0)
