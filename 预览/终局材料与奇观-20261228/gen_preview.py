#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
机械动力：工法 —— 「终局材料线（人工基岩 / 基岩合金）+ 奇观群」设计方案（修订第 2 版）预览生成器（幂等）。

修订要点（用户 2026-12-28 四点意见 + 两次追加）：
  1. 基岩合金链整体重做：凝相（硬质骨架）+ 虚空相（星馏分 / 息馏分）；加入钴粘结相、硬质相复合粉预烧、
     稀土晶粒细化剂、人工下界之星、仿生龙息；不再照搬旧 80/20 的 4 料占位。
  2. 人工下界之星（掺钕激光玻璃棒 + 钨腔体 + H₂/Ar → 分子重组仪）与仿生龙息（稀土荧光粉 + 萤石粉 + 硫粉 + 蒸汽
     → 化学池 → 虚空蒸馏塔）两条工业链；原版 BOSS 掉落只作 1/4 低效应急路线。
  3. 稀土：不再引用「稀土精矿」（rare_earth_concentrate）；改用具体产物（氧化镧 / 氧化铈 → 稀土晶粒细化剂；
     氧化钕 → 掺钕激光玻璃棒；稀土荧光粉 → 仿生龙息）。稀土前端链正由另一实装 agent 同步重做，页面注明。
  4. 命名：「魔幻相萃取塔」→「虚空蒸馏塔」（Void Distillation Tower，id `void_distillation_tower`）；
     术语 物理相→凝相、魔幻相→虚空相（/虚空物）；保留候选名表。

只读工程数据（research_tree.json / recipe/*.json / lang / 资产 / ModFluids / GasMachineBalance / 预览/材料/*.png），
只写本目录 index.html。不改 src / 工具 / memory；不跑 gradle；不开浏览器；不 git。

重跑：
    python 预览/终局材料与奇观-20261228/gen_preview.py
"""
from __future__ import annotations

import base64
import collections
import datetime
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TREE = ROOT / "src/main/resources/data/unit_operations/research_tree.json"
RECIPE_DIR = ROOT / "src/main/resources/data/unit_operations/recipe"
JAVA = ROOT / "src/main/java/com/rog/unit_operations"
ASSETS = ROOT / "src/main/resources/assets/unit_operations"
LANG_DIR = ASSETS / "lang"
ITEM_MODELS = ASSETS / "models/item"
BLOCKSTATES = ASSETS / "blockstates"
MAT_DIR = ROOT / "预览/材料"
OUT = HERE / "index.html"

try:
    from PIL import Image
except Exception:  # pragma: no cover
    Image = None


# ═══════════════════════════════════════════════════════════════════════════
# 0 · 读盘实时数据
# ═══════════════════════════════════════════════════════════════════════════
def load_json(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def load_text(p: Path, default=""):
    try:
        return p.read_text(encoding="utf-8")
    except Exception:
        return default


tree = load_json(TREE, {"nodes": [], "root": "basic_computing"})
NODES = tree.get("nodes", [])
BY_ID = {n["id"]: n for n in NODES}
LIVE_GATES = set()
LIVE_OWNER = {}
for _n in NODES:
    for _r in (_n.get("unlock") or {}).get("recipes") or []:
        LIVE_GATES.add(_r)
        LIVE_OWNER[_r] = _n["id"]
LIVE_EDGES = sum(len(n.get("prereq") or []) for n in NODES)

recipes = {}
type_counts = collections.Counter()
for p in sorted(RECIPE_DIR.glob("*.json")):
    d = load_json(p, {}) or {}
    d["_id"] = p.stem
    recipes[p.stem] = d
    type_counts[d.get("type", "?")] += 1
N_RECIPES = len(recipes)

ZH = load_json(LANG_DIR / "zh_cn.json", {}) or {}
EN = load_json(LANG_DIR / "en_us.json", {}) or {}
EXISTING_ITEMS = {p.stem for p in ITEM_MODELS.glob("*.json")}
EXISTING_BLOCKS = {p.stem for p in BLOCKSTATES.glob("*.json")}

_mf = load_text(JAVA / "fluid/ModFluids.java")
EXISTING_FLUIDS = set(re.findall(r'FLUID_TYPES\.register\("([a-z0-9_]+)"', _mf))
_gmb = load_text(JAVA / "block/GasMachineBalance.java")
_mblk = re.search(r"KNOWN_MACHINES = List\.of\((.*?)\);", _gmb, re.S)
_GCONST = dict(re.findall(r'public static final String ([A-Z_]+)\s*=\s*"([a-z0-9_]+)";', _gmb))
KNOWN_MACHINES = []
if _mblk:
    KNOWN_MACHINES = [_GCONST[t] for t in re.findall(r"[A-Z_]+", _mblk.group(1)) if t in _GCONST]

_tree_mtime = datetime.datetime.fromtimestamp(TREE.stat().st_mtime).strftime("%Y-%m-%d %H:%M")

# 稀土前端链是否已重做落盘（另一实装 agent 正在改；本页只做探测、不改盘）
_re_bast = load_text(RECIPE_DIR / "re_bastnasite_acid.json")
if "rare_earth_concentrate" in _re_bast:
    RE_FRONT_STATE = "改造中（盘上读时仍是旧黑盒 rare_earth_concentrate；本方案不引用它）"
elif "rare_earth_leachate" in _re_bast:
    RE_FRONT_STATE = "新前端已落盘（氟碳铈矿 焙烧→酸浸 → rare_earth_leachate + 氢氟酸副产；独居石 碱分解→rare_earth_hydroxide → 酸溶 → rare_earth_leachate → 滤压/净化/硫酸盐 → P507）"
else:
    RE_FRONT_STATE = "稀土前端正在改（盘上读时状态介于新旧之间）"
RE_FRONT_OK = "rare_earth_leachate" in _re_bast and "rare_earth_concentrate" not in _re_bast


def has_item(i: str) -> bool:
    if not i.startswith("unit_operations:"):
        return True
    s = i.split(":", 1)[1]
    return s in EXISTING_ITEMS or s in EXISTING_BLOCKS


def has_fluid(i: str) -> bool:
    if not i.startswith("unit_operations:"):
        return True
    return i.split(":", 1)[1] in EXISTING_FLUIDS


def owner_of_recipe(rid):
    return LIVE_OWNER.get("unit_operations:" + rid) or LIVE_OWNER.get(rid)


def disk_recipe(rid):
    return recipes.get(rid) or {}


# ═══════════════════════════════════════════════════════════════════════════
# 1 · 名称表
# ═══════════════════════════════════════════════════════════════════════════
NEW_ZH = {
    "unit_operations:tungsten_carbide": "碳化钨",
    "unit_operations:re_grain_refiner": "稀土晶粒细化剂",
    "unit_operations:hard_phase_blend": "硬质相复合粉",
    "unit_operations:artificial_bedrock": "人工基岩",
    "unit_operations:nd_laser_rod": "掺钕激光玻璃棒",
    "unit_operations:artificial_nether_star": "人工下界之星",
    "unit_operations:liquid_netherite": "液态下界合金",
    "unit_operations:bionic_dragon_breath": "仿生龙息",
    "unit_operations:void_star_distillate": "虚空星馏分",
    "unit_operations:void_breath_distillate": "虚空息馏分",
    "unit_operations:void_residue": "虚空釜残",
    "unit_operations:liquid_netherite_bucket": "液态下界合金桶",
    "unit_operations:bionic_dragon_breath_bucket": "仿生龙息桶",
    "unit_operations:void_star_distillate_bucket": "虚空星馏分桶",
    "unit_operations:void_breath_distillate_bucket": "虚空息馏分桶",
    "unit_operations:void_residue_bucket": "虚空釜残桶",
    "unit_operations:aggregation_field": "超固态物质聚合场",
    "unit_operations:molecular_reassembler": "分子重组仪",
    "unit_operations:void_distillation_tower": "虚空蒸馏塔",
    "unit_operations:bedrock_foundry": "基岩合金熔铸炉",
    "unit_operations:spatial_compressor": "空间压缩工厂",
    "unit_operations:bedrock_forge": "基岩合金锻造台",
    "unit_operations:machine_console_aggregation_field": "超固态物质聚合场中控台",
    "unit_operations:machine_console_molecular_reassembler": "分子重组仪中控台",
    "unit_operations:machine_console_void_distillation_tower": "虚空蒸馏塔中控台",
    "unit_operations:machine_console_bedrock_foundry": "基岩合金熔铸炉中控台",
    "unit_operations:machine_console_spatial_compressor": "空间压缩工厂中控台",
    "unit_operations:machine_console_bedrock_forge": "基岩合金锻造台中控台",
}
EXT_ZH = {
    "minecraft:ancient_debris": "远古残骸",
    "minecraft:netherite_scrap": "下界合金碎片",
    "minecraft:netherite_ingot": "下界合金锭",
    "minecraft:nether_star": "下界之星",
    "minecraft:dragon_breath": "龙息（瓶）",
    "minecraft:glass_bottle": "玻璃瓶",
    "minecraft:stone": "石头",
    "minecraft:deepslate": "深板岩",
    "minecraft:gold_ingot": "金锭",
    "minecraft:gold_block": "金块",
    "minecraft:iron_ingot": "铁锭",
    "minecraft:iron_block": "铁块",
    "minecraft:diamond": "钻石",
    "minecraft:redstone_block": "红石块",
    "minecraft:quartz_block": "石英块",
    "create:copper_sheet": "铜板",
    "create:iron_sheet": "铁板",
    "create:precision_mechanism": "精密构件",
    "create:andesite_alloy": "安山合金",
    "create:electron_tube": "电子管",
    "create:shaft": "传动杆",
    "create:propeller": "螺旋桨",
}


def zh(i: str) -> str:
    if i in NEW_ZH:
        return NEW_ZH[i]
    if i in EXT_ZH:
        return EXT_ZH[i]
    for pre in ("item.", "block.", "fluid_type."):
        if pre + i in ZH:
            return ZH[pre + i]
    return i


def id_code(i: str) -> str:
    return i.split(":", 1)[1] if i.startswith("unit_operations:") else i


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def chip(t, k=""):
    return f'<span class="chip {k}">{esc(t)}</span>'


def tbl(headers, rows, aligns=None, cls="compact", minw=None):
    aligns = aligns or [""] * len(headers)
    th = "".join(f'<th class="{aligns[i]}">{h}</th>' for i, h in enumerate(headers))
    body = []
    for r in rows:
        if isinstance(r, str):
            body.append(f'<tr class="grp"><td colspan="{len(headers)}">{r}</td></tr>')
            continue
        tds = "".join(f'<td class="{aligns[i] if i < len(aligns) else ""}">{c}</td>' for i, c in enumerate(r))
        body.append(f"<tr>{tds}</tr>")
    style = f' style="min-width:{minw}px"' if minw else ""
    return (f'<div class="tbl-wrap"><table class="{cls}"{style}><thead><tr>{th}</tr></thead>'
            f"<tbody>{''.join(body)}</tbody></table></div>")


def flow(steps):
    parts = []
    for i, (txt, kind) in enumerate(steps):
        if i:
            parts.append('<span class="ar">→</span>')
        cls = {"new": "f new", "chg": "f chg", "bad": "f bad", "ok": "f ok", "dim": "f dim"}.get(kind, "f")
        parts.append(f'<span class="{cls}">{txt}</span>')
    return '<div class="flow">' + "".join(parts) + "</div>"


# ═══════════════════════════════════════════════════════════════════════════
# 2 · 方案（本预览唯一真值；全部是“提案”，未进游戏）
# ═══════════════════════════════════════════════════════════════════════════
NEW_ITEMS = [
    ("tungsten_carbide", "碳化钨", "Tungsten Carbide",
     "硬质相晶粒（钨粉 + 石墨粉 → 真空烧结，WC 1:1）", "预览/材料/tungsten_carbide_16.png"),
    ("re_grain_refiner", "稀土晶粒细化剂", "Rare-Earth Grain Refiner",
     "La/Ce 复合氧化物：抑制 WC 晶粒长大 + 促进烧结（氧化镧 + 氧化铈 → 化学池）", None),
    ("hard_phase_blend", "硬质相复合粉", "Hard-Phase Blend",
     "凝相预制粉：碳化钨 + 碳-碳 + 铱 + 晶粒细化剂 → 真空烧结炉预烧", None),
    ("artificial_bedrock", "人工基岩", "Artificial Bedrock",
     "凝相骨架：超固态物质聚合场产物", "预览/材料/artificial_bedrock_16.png"),
    ("nd_laser_rod", "掺钕激光玻璃棒", "Nd-Doped Laser Glass Rod",
     "激光增益介质：氧化钕 + 熔融石英 → 直拉单晶炉", None),
    ("artificial_nether_star", "人工下界之星", "Artificial Nether Star",
     "工业合成的虚空星核：激光棒 + 钨腔体 + 氢/氩 → 分子重组仪", None),
]
NEW_FLUIDS = [
    ("liquid_netherite", "液态下界合金", "Liquid Netherite",
     "熔铸炉熔 远古残骸 / 下界合金碎片 / 下界合金锭", "预览/材料/liquid_netherite_still_16.png"),
    ("bionic_dragon_breath", "仿生龙息", "Bionic Dragon's Breath",
     "稀土荧光粉 + 萤石粉 + 硫粉 + 蒸汽 → 化学池配制的发光雾液（蒸馏塔进料）", None),
    ("void_star_distillate", "虚空星馏分", "Void Star Distillate",
     "虚空蒸馏塔塔顶轻馏分（人工下界之星 2000 mB/颗）", "预览/材料/liquid_nether_star_still_16.png"),
    ("void_breath_distillate", "虚空息馏分", "Void Breath Distillate",
     "虚空蒸馏塔侧线中馏分（即龙息浓缩液；仿生龙息 2:1 精制）", "预览/材料/dragon_breath_concentrate_still_16.png"),
    ("void_residue", "虚空釜残", "Void Still Residue",
     "虚空蒸馏塔塔底重馏分（可回炼，25% 回收仿生龙息）", None),
]


def I(i, c=1): return ("item", i, c)
def F(i, m): return ("fluid", i, m)
def G(i, m): return ("gas", i, m)


# kind: machine (machine_recipe) / chem (chemistry_pool) / station (process_station)
RECIPES = [
    # ── A · 凝相（凝相原料 / 硬质相） ──
    dict(id="sinter_tungsten_carbide", kind="machine", machine="sintering_furnace", node="sintering_furnace",
         grp="A · 凝相原料（硬质相）", title="碳化钨烧结",
         ins=[I("unit_operations:tungsten_powder", 2), I("unit_operations:graphite_powder", 2)],
         outs=[I("unit_operations:tungsten_carbide", 2)],
         ticks=200, fe=24000, stress=48, heat="高温",
         note="WC 1:1 原子比（2 W + 2 C → 2 WC）；石墨粉 ← 电弧炉 煤×4；钨粉 ← 三氧化钨 + H₂ 3000。"),
    dict(id="metal_iridium_reduce", kind="machine", machine="vacuum_arc_furnace", node="vacuum_arc_furnace",
         grp="A · 凝相原料（硬质相）", title="铱精炼（确定性路线）",
         ins=[I("unit_operations:precious_metal_concentrate", 2)],
         gins=[G("unit_operations:hydrogen", 2000)],
         outs=[I("unit_operations:iridium_ingot", 1)],
         ticks=200, fe=24000, stress=64, heat="高温",
         note="替代旧路仅靠 precious_reduce 的 2% 概率掉铱（期望 50 份精矿/铱 → 现在 2 份）；旧 2% 副产保留为彩蛋。"),
    dict(id="make_re_grain_refiner", kind="chem", machine="chemistry_pool", node="chemical_engineering",
         grp="A · 凝相原料（硬质相）", title="稀土晶粒细化剂（La/Ce 复合氧化物）",
         ins=[I("unit_operations:lanthanum_oxide", 1), I("unit_operations:cerium_oxide", 1)],
         outs=[I("unit_operations:re_grain_refiner", 8)],
         ticks=100, fe=0, stress=0, heat="加热",
         note="由 P507 反萃出的具体稀土氧化物复配（不引用稀土精矿）；细化剂每份 = 0.125 La₂O₃ + 0.125 CeO₂。"),
    dict(id="sinter_hard_phase_blend", kind="machine", machine="sintering_furnace", node="sintering_furnace",
         grp="A · 凝相原料（硬质相）", title="硬质相复合粉预烧",
         ins=[I("unit_operations:tungsten_carbide", 2), I("unit_operations:carbon_carbon", 2),
              I("unit_operations:iridium_ingot", 1), I("unit_operations:re_grain_refiner", 1)],
         outs=[I("unit_operations:hard_phase_blend", 2)],
         ticks=200, fe=24000, stress=48, heat="高温",
         note="WC + 碳-碳 + 铱 + 晶粒细化剂在真空烧结炉里预烧成均匀复合粉（4 种物品进料，占满机器的 4 个进槽）。"),
    # ── B · 人工下界之星 ──
    dict(id="pull_nd_laser_rod", kind="station", machine="crystal_puller", node="crystal_puller",
         grp="B · 人工下界之星（工业合成）", title="掺钕激光玻璃棒（直拉）",
         ins=[I("unit_operations:neodymium_oxide", 1), I("unit_operations:fused_silica", 2)],
         outs=[I("unit_operations:nd_laser_rod", 1)],
         ticks=400, fe=25600, stress=8, heat="—",
         note="process_station.station=crystal（直拉单晶炉既有常量：400 刻 / 64 FE/t / 8 SU）。钕 ← P507 反萃氧化钕；熔融石英 ← 高温炉 石英块。"),
    dict(id="synthesize_artificial_star", kind="machine", machine="molecular_reassembler", node="molecular_reassembly",
         grp="B · 人工下界之星（工业合成）", title="激光约束点火 → 人工下界之星",
         ins=[I("unit_operations:nd_laser_rod", 1), I("unit_operations:tungsten_ingot", 2)],
         gins=[G("unit_operations:hydrogen", 2000), G("unit_operations:argon", 1000)],
         outs=[I("unit_operations:artificial_nether_star", 1)],
         ticks=600, fe=480000, stress=128, heat="高温",
         note="800 FE/t（≤ MAX_RECEIVE 1024）；氢作燃料气、氩作约束/保护气；钨锭作高密度腔体（激光黑腔 / 屏蔽）。"),
    # ── C · 虚空蒸馏塔（分馏） ──
    dict(id="distill_void_star", kind="machine", machine="void_distillation_tower", node="void_distillation",
         grp="C · 虚空蒸馏塔（分馏 · 进料 → 馏分）", title="人工下界之星 → 塔顶轻馏分",
         ins=[I("unit_operations:artificial_nether_star", 1)],
         outs=[F("unit_operations:void_star_distillate", 2000), F("unit_operations:void_residue", 250)],
         ticks=300, fe=48000, stress=48, heat="高温",
         note="塔釜 260 °C / 塔顶冷凝段 150 °C（游戏内=高温 + 48,000 FE + 300 刻）。"),
    dict(id="distill_bionic_breath", kind="machine", machine="void_distillation_tower", node="void_distillation",
         grp="C · 虚空蒸馏塔（分馏 · 进料 → 馏分）", title="仿生龙息 → 侧线中馏分（2:1）",
         ins=[F("unit_operations:bionic_dragon_breath", 2000)],
         outs=[F("unit_operations:void_breath_distillate", 1000), F("unit_operations:void_residue", 1000)],
         ticks=100, fe=16000, stress=32, heat="加热",
         note="塔釜 240 °C / 侧线 180 °C 采出息馏分（游戏内=加热 + 16,000 FE + 100 刻）。"),
    dict(id="distill_vanilla_star_emergency", kind="machine", machine="void_distillation_tower", node="void_distillation",
         grp="C · 虚空蒸馏塔（分馏 · 进料 → 馏分）", title="（应急）原版下界之星 → 1/4 轻馏分",
         ins=[I("minecraft:nether_star", 1)],
         outs=[F("unit_operations:void_star_distillate", 500), F("unit_operations:void_residue", 50)],
         ticks=300, fe=48000, stress=48, heat="高温",
         note="原版 BOSS 掉落只作低效应急：同样 1 颗只能出 500 mB（工业人工星 2000 mB = 4 倍）。"),
    dict(id="distill_vanilla_breath_emergency", kind="machine", machine="void_distillation_tower", node="void_distillation",
         grp="C · 虚空蒸馏塔（分馏 · 进料 → 馏分）", title="（应急）原版龙息（瓶）→ 1/4 中馏分",
         ins=[I("minecraft:dragon_breath", 1)],
         outs=[I("minecraft:glass_bottle", 1), F("unit_operations:void_breath_distillate", 250), F("unit_operations:void_residue", 100)],
         ticks=100, fe=16000, stress=32, heat="加热",
         note="原版龙息瓶应急：250 mB（仿生龙息路线 1000 mB 得 1000 mB 息馏分；工业路线 4 倍效）+ 玻璃瓶返还。"),
    dict(id="make_bionic_dragon_breath", kind="chem", machine="chemistry_pool", node="void_distillation",
         grp="C · 虚空蒸馏塔（分馏 · 进料 → 馏分）", title="仿生龙息配制（蒸馏塔进料）",
         ins=[I("unit_operations:rare_earth_phosphor", 1), I("unit_operations:fluorite_dust", 2),
              I("unit_operations:sulfur_dust", 1)],
         gins=[G("unit_operations:steam", 1000)],
         outs=[F("unit_operations:bionic_dragon_breath", 4000)],
         ticks=200, fe=8000, stress=0, heat="加热",
         note="40 FE/t；稀土荧光粉（发光/光谱）+ 萤石（氟, 腐蚀性）+ 硫（蓝粉双色雾）+ 水蒸气载体 → 仿生龙息 4000 mB。"),
    dict(id="reflux_void_residue", kind="chem", machine="chemistry_pool", node="void_distillation",
         grp="C · 虚空蒸馏塔（分馏 · 进料 → 馏分）", title="虚空釜残回炼（25% 回收）",
         fins=[F("unit_operations:void_residue", 1000)],
         gins=[G("unit_operations:steam", 1000)],
         outs=[F("unit_operations:bionic_dragon_breath", 500)],
         ticks=100, fe=2000, stress=0, heat="加热",
         note="20 FE/t；重馏分 + 蒸汽 → 回收 25% 仿生龙息（消耗蒸汽 + FE，非增殖环）。"),
    # ── D · 液态下界合金 ──
    dict(id="melt_liquid_netherite_debris", kind="machine", machine="bedrock_foundry", node="bedrock_foundry",
         grp="D · 液态下界合金（基岩合金熔铸炉熔解）", title="熔远古残骸",
         ins=[I("minecraft:ancient_debris", 1)],
         outs=[F("unit_operations:liquid_netherite", 1000)],
         ticks=240, fe=36000, stress=64, heat="高温",
         note="旧工程口径「残骸 = 1000 mB」（可参考、不继承）。"),
    dict(id="melt_liquid_netherite_scrap", kind="machine", machine="bedrock_foundry", node="bedrock_foundry",
         grp="D · 液态下界合金（基岩合金熔铸炉熔解）", title="熔下界合金碎片",
         ins=[I("minecraft:netherite_scrap", 1)],
         outs=[F("unit_operations:liquid_netherite", 1000)],
         ticks=240, fe=36000, stress=64, heat="高温",
         note="碎片与残骸同价 1000 mB。"),
    dict(id="melt_liquid_netherite_ingot", kind="machine", machine="bedrock_foundry", node="bedrock_foundry",
         grp="D · 液态下界合金（基岩合金熔铸炉熔解）", title="熔下界合金锭",
         ins=[I("minecraft:netherite_ingot", 1)],
         outs=[F("unit_operations:liquid_netherite", 5000)],
         ticks=240, fe=36000, stress=64, heat="高温",
         note="旧口径「下界合金锭 = 5000 mB」（5×碎片当量，可按 Q6 调 4000）。"),
    # ── E · 人工基岩（凝相骨架） ──
    dict(id="aggregate_artificial_bedrock", kind="machine", machine="aggregation_field", node="super_solid_aggregation",
         grp="E · 人工基岩（凝相骨架）", title="超固态聚合 → 人工基岩",
         ins=[I("unit_operations:hard_phase_blend", 2), I("unit_operations:cobalt_ingot", 1)],
         fins=[F("unit_operations:liquid_netherite", 1000)],
         gins=[G("unit_operations:argon", 1000)],
         outs=[I("unit_operations:artificial_bedrock", 2)],
         ticks=600, fe=240000, stress=128, heat="高温",
         note="炉次 30 s / 24 万 FE / 400 FE/t；钴 = WC-Co 硬质合金的粘结相（现实依据）；氩气 = 保护气氛。"),
    # ── F · 基岩合金锭 ──
    dict(id="cast_bedrock_alloy", kind="machine", machine="bedrock_foundry", node="bedrock_foundry",
         grp="F · 基岩合金锭（浸渍熔铸）", title="浸渍熔铸 → 基岩合金锭（替代占位 fab_chem_bedrock_alloy）",
         ins=[I("unit_operations:artificial_bedrock", 2)],
         fins=[F("unit_operations:void_star_distillate", 500), F("unit_operations:void_breath_distillate", 500)],
         outs=[I("unit_operations:bedrock_alloy_ingot", 2)],
         ticks=400, fe=160000, stress=96, heat="高温",
         note="炉次 20 s / 16 万 FE / 400 FE/t。每 2 锭：凝相 8 份（WC 2 / C-C 2 / 铱 1 / 钴 1 / 液态下界合金 1000 mB=2 份）: 虚空相 2 份（星馏分 500 / 息馏分 500） = 8:2 = 80:20（按份数可核对）。"),
    # ── G · 空间压缩工厂 ──
    dict(id="spatial_compress_bedrock_alloy_block", kind="machine", machine="spatial_compressor", node="spatial_compressor",
         grp="G · 空间压缩工厂（9 → 1 压块 / 解压）", title="压缩：基岩合金块（独占）",
         ins=[I("unit_operations:bedrock_alloy_ingot", 9)],
         fins=[F("unit_operations:void_breath_distillate", 100)],
         outs=[I("unit_operations:bedrock_alloy_block", 1)],
         ticks=100, fe=36000, stress=48, heat="—",
         note="若 Q8=A：删除原 3×3 手搓 fab_craft_bedrock_alloy_block，块只能由空间压缩工厂压出。"),
    dict(id="spatial_decompress_bedrock_alloy_block", kind="machine", machine="spatial_compressor", node="spatial_compressor",
         grp="G · 空间压缩工厂（9 → 1 压块 / 解压）", title="解压：基岩合金块 → 9 锭",
         ins=[I("unit_operations:bedrock_alloy_block", 1)],
         outs=[I("unit_operations:bedrock_alloy_ingot", 9)],
         ticks=60, fe=12000, stress=32, heat="—",
         note="可逆无损（9↔1），无增殖。"),
    dict(id="spatial_compress_gold_block", kind="machine", machine="spatial_compressor", node="spatial_compressor",
         grp="G · 空间压缩工厂（9 → 1 压块 / 解压）", title="压缩：金块（物流演示）",
         ins=[I("minecraft:gold_ingot", 9)],
         fins=[F("unit_operations:void_breath_distillate", 25)],
         outs=[I("minecraft:gold_block", 1)],
         ticks=60, fe=12000, stress=32, heat="—",
         note="与工作台 9 锭→块同产物；工厂价值在可自动化 / 批量。"),
    dict(id="spatial_decompress_gold_block", kind="machine", machine="spatial_compressor", node="spatial_compressor",
         grp="G · 空间压缩工厂（9 → 1 压块 / 解压）", title="解压：金块 → 9 锭",
         ins=[I("minecraft:gold_block", 1)],
         outs=[I("minecraft:gold_ingot", 9)],
         ticks=40, fe=6000, stress=16, heat="—",
         note="物流反向。"),
    dict(id="spatial_compress_iron_block", kind="machine", machine="spatial_compressor", node="spatial_compressor",
         grp="G · 空间压缩工厂（9 → 1 压块 / 解压）", title="压缩：铁块（物流演示）",
         ins=[I("minecraft:iron_ingot", 9)],
         fins=[F("unit_operations:void_breath_distillate", 25)],
         outs=[I("minecraft:iron_block", 1)],
         ticks=60, fe=12000, stress=32, heat="—",
         note="同上。"),
    dict(id="spatial_decompress_iron_block", kind="machine", machine="spatial_compressor", node="spatial_compressor",
         grp="G · 空间压缩工厂（9 → 1 压块 / 解压）", title="解压：铁块 → 9 锭",
         ins=[I("minecraft:iron_block", 1)],
         outs=[I("minecraft:iron_ingot", 9)],
         ticks=40, fe=6000, stress=16, heat="—",
         note="物流反向。"),
    # ── H · 基岩合金锻造台（9 件装备；能力←原料） ──
    dict(id="forge_bedrock_sword", kind="machine", machine="bedrock_forge", node="bedrock_forge",
         grp="H · 基岩合金锻造台 · 装备（9 件）", title="基岩合金剑",
         ins=[I("unit_operations:bedrock_alloy_ingot", 2)],
         outs=[I("unit_operations:bedrock_alloy_sword", 1)], ticks=160, fe=48000, stress=64, heat="高温",
         note="原版剑形状（2 锭）。"),
    dict(id="forge_bedrock_pickaxe", kind="machine", machine="bedrock_forge", node="bedrock_forge",
         grp="H · 基岩合金锻造台 · 装备（9 件）", title="基岩合金镐",
         ins=[I("unit_operations:bedrock_alloy_ingot", 3)],
         outs=[I("unit_operations:bedrock_alloy_pickaxe", 1)], ticks=160, fe=48000, stress=64, heat="高温",
         note="原版镐形状（3 锭）。"),
    dict(id="forge_bedrock_axe", kind="machine", machine="bedrock_forge", node="bedrock_forge",
         grp="H · 基岩合金锻造台 · 装备（9 件）", title="基岩合金斧",
         ins=[I("unit_operations:bedrock_alloy_ingot", 3)],
         outs=[I("unit_operations:bedrock_alloy_axe", 1)], ticks=160, fe=48000, stress=64, heat="高温",
         note="原版斧形状（3 锭）。"),
    dict(id="forge_bedrock_shovel", kind="machine", machine="bedrock_forge", node="bedrock_forge",
         grp="H · 基岩合金锻造台 · 装备（9 件）", title="基岩合金锹",
         ins=[I("unit_operations:bedrock_alloy_ingot", 1)],
         outs=[I("unit_operations:bedrock_alloy_shovel", 1)], ticks=100, fe=24000, stress=48, heat="高温",
         note="原版锹形状（1 锭）。"),
    dict(id="forge_bedrock_hoe", kind="machine", machine="bedrock_forge", node="bedrock_forge",
         grp="H · 基岩合金锻造台 · 装备（9 件）", title="基岩合金锄",
         ins=[I("unit_operations:bedrock_alloy_ingot", 2)],
         outs=[I("unit_operations:bedrock_alloy_hoe", 1)], ticks=120, fe=36000, stress=64, heat="高温",
         note="原版锄形状（2 锭）。"),
    dict(id="forge_bedrock_helmet", kind="machine", machine="bedrock_forge", node="bedrock_forge",
         grp="H · 基岩合金锻造台 · 装备（9 件）", title="基岩合金头盔（+碳化钨）",
         ins=[I("unit_operations:bedrock_alloy_ingot", 5), I("unit_operations:tungsten_carbide", 1)],
         outs=[I("unit_operations:bedrock_alloy_helmet", 1)], ticks=160, fe=64000, stress=64, heat="高温",
         note="能力←原料：头盔 = 免疫弹射物 ← 碳化钨。"),
    dict(id="forge_bedrock_chestplate", kind="machine", machine="bedrock_forge", node="bedrock_forge",
         grp="H · 基岩合金锻造台 · 装备（9 件）", title="基岩合金胸甲（+铱）",
         ins=[I("unit_operations:bedrock_alloy_ingot", 8), I("unit_operations:iridium_ingot", 1)],
         outs=[I("unit_operations:bedrock_alloy_chestplate", 1)], ticks=240, fe=96000, stress=96, heat="高温",
         note="能力←原料：胸甲 = 免疫爆炸 / 免击退 ← 铱（高密度）。"),
    dict(id="forge_bedrock_leggings", kind="machine", machine="bedrock_forge", node="bedrock_forge",
         grp="H · 基岩合金锻造台 · 装备（9 件）", title="基岩合金护腿（+碳-碳）",
         ins=[I("unit_operations:bedrock_alloy_ingot", 7), I("unit_operations:carbon_carbon", 1)],
         outs=[I("unit_operations:bedrock_alloy_leggings", 1)], ticks=240, fe=84000, stress=96, heat="高温",
         note="能力←原料：护腿 = 免疫火焰 / 岩浆 ← 碳-碳复合材料（耐高温）。"),
    dict(id="forge_bedrock_boots", kind="machine", machine="bedrock_forge", node="bedrock_forge",
         grp="H · 基岩合金锻造台 · 装备（9 件）", title="基岩合金靴子（+人工基岩）",
         ins=[I("unit_operations:bedrock_alloy_ingot", 4), I("unit_operations:artificial_bedrock", 1)],
         outs=[I("unit_operations:bedrock_alloy_boots", 1)], ticks=120, fe=48000, stress=64, heat="高温",
         note="能力←原料：靴子 = 免疫摔落 ← 人工基岩（它就是地面）。"),
    # ── I · 分子重组仪（附带奇观用途） ──
    dict(id="reassemble_gold", kind="machine", machine="molecular_reassembler", node="molecular_reassembly",
         grp="I · 分子重组仪 · 附带奇观用途（点石成金 / 铱兜底）", title="点石成金",
         ins=[I("minecraft:deepslate", 32)],
         fins=[F("unit_operations:void_star_distillate", 100), F("unit_operations:void_breath_distillate", 100)],
         outs=[I("minecraft:gold_ingot", 1)],
         ticks=240, fe=120000, stress=96, heat="高温",
         note="500 FE/t；无环：产物金锭不回灌本机输入；消耗 0.05 颗星当量 + 0.1 瓶龙息当量 + 12 万 FE / 锭。"),
    dict(id="reassemble_iridium", kind="machine", machine="molecular_reassembler", node="molecular_reassembly",
         grp="I · 分子重组仪 · 附带奇观用途（点石成金 / 铱兜底）", title="元素重组 · 铱（高代价兜底）",
         ins=[I("minecraft:deepslate", 64)],
         fins=[F("unit_operations:void_star_distillate", 1000), F("unit_operations:void_breath_distillate", 1000)],
         outs=[I("unit_operations:iridium_ingot", 1)],
         ticks=800, fe=800000, stress=128, heat="高温",
         note="1000 FE/t（贴 MAX_RECEIVE 1024）；0.5 颗星当量 + 1 瓶龙息当量 + 80 万 FE / 铱 —— 比真空电弧炉正线贵得多，只作周目兜底。"),
]

# 既有配方 → 改归属 / 新增门禁 / 删除
REOWNED = {
    "fab_craft_quantum_control_core": ("tier_1um", "bedrock_forge", "crafting_shaped（保留原配方，只改门禁归属）"),
    "fab_craft_self_check_shield_module": ("tier_1um", "bedrock_forge", "crafting_shaped（保留原配方，只改门禁归属）"),
    "bedrock_gold_composite": (None, "bedrock_forge", "create:mechanical_crafting（原无门禁 → 进 bedrock_forge）"),
}
REMOVED_RECIPES = {
    "fab_chem_bedrock_alloy": ("chemical_engineering", "删除；由 bedrock_foundry 的机器配方 cast_bedrock_alloy 取代"),
    "fab_craft_bedrock_alloy_block": (None, "删除；由 spatial_compressor 的 spatial_compress_bedrock_alloy_block 取代（Q8=A）"),
}

# 6 台机器（奇观群）
MACHINES = [
    dict(
        mid="aggregation_field", zh="超固态物质聚合场", en="Super-Solid Aggregation Field",
        tier="必需生产 · 奇观",
        role="人工基岩合成器：硬质相复合粉 + 钴粘结相在超高压 / 超导磁场 / 氩气保护下熔渗 液态下界合金 → 人工基岩（凝相骨架）",
        size_txt="5×5×5（125 格；非空气约 60~75）",
        finishes="graphite 主（地台 / 立柱 / 桁架 / 折板顶）+ steel 辅；点缀：冷白 + 铜母排",
        ports=[("ITEM_IN", "S (0,0,4)"), ("CONTROLLER", "S (2,0,4)"), ("ITEM_OUT", "S (4,0,4)"),
               ("FE", "W (0,0,0)"), ("STRESS", "E (4,0,0)"), ("FLUID_IN", "E (4,0,2)"), ("GAS", "N (2,0,0)")],
        specs=[("as_chamber", "超固相聚合腔（中央观察窗 + 基岩晶核）"),
               ("as_anvil", "超高压砧座 / 下压头"),
               ("as_coil", "超导约束线圈（四角）"),
               ("as_capbank", "脉冲母排 / 电容组")],
        rules=[
            "每炉 600 刻（30 s）· 240,000 FE（400 FE/t）· 应力 128 SU · 高温（机内电加热）",
            "启动原子扣料：硬质相复合粉×2 · 钴锭×1 · 液态下界合金 1000 mB · 氩气 1000 mB",
            "缺 FE / 欠应力（转速 0 或过载）/ 缺料 / 输出满 → 冻结进度，不清零、不退料、不扣 FE",
            "无冷却液进口（非机床）；连续运行：交付成功后下一 tick 自动起下一炉；拆机当前已扣料一炉不返",
            "FE/t ≤ MAX_RECEIVE 1024；蓄电 20,000 FE 缓冲可撑 50 刻",
        ],
        node="super_solid_aggregation",
        blueprint="超固态物质聚合场蓝图.nbt",
        console="craft_machine_console_aggregation_field",
        console_items=[("v4_screen", "控制屏面板 ×2"), ("create:copper_sheet", "铜板 ×1"),
                       ("v4_cabinet_steel", "钢灰柜体 ×1"), ("control_pcb", "控制电路板 ×2"),
                       ("hard_phase_blend", "硬质相复合粉 ×2"), ("tungsten_carbide", "碳化钨 ×2")],
        cost_note="中控台吃 硬质相复合粉×2 + 碳化钨×2 + 控制电路板×2；专属件吃 碳-碳 / 碳化钨 / 钴 / 石墨电极（量级估算，P2 出件表后钉死）",
        recipes=["aggregate_artificial_bedrock"],
        short="人工基岩 2/炉次",
    ),
    dict(
        mid="molecular_reassembler", zh="分子重组仪", en="Molecular Reassembler",
        tier="必需生产 · 奇观",
        role="两用：① 人工下界之星合成（掺钕激光玻璃棒 + 钨腔体 + 氢/氩，激光约束点火）；② 点石成金 + 铱锭兜底重组",
        size_txt="5×5×5（125 格；非空气约 60~75）",
        finishes="porcelain 主 + steel 辅；点缀：黄铜 / 金 / 冷青（面积 ≤10%）",
        ports=[("ITEM_IN", "S (0,0,4)"), ("CONTROLLER", "S (2,0,4)"), ("ITEM_OUT", "S (4,0,4)"),
               ("FE", "W (0,0,0)"), ("STRESS", "E (4,0,0)"), ("FLUID_IN", "N (2,0,0)"), ("GAS", "W (0,0,2)")],
        specs=[("mr_resonance_chamber", "谐振腔（中央观察窗）"),
               ("mr_field_ring", "场环（四角）"),
               ("mr_focus_lens", "聚能透镜 / 激光馈入口")],
        rules=[
            "造星：600 刻（30 s）· 480,000 FE（800 FE/t）· 128 SU · 高温；点石成金：240 刻 · 120,000 FE（500 FE/t）· 96 SU；铱：800 刻 · 800,000 FE（1000 FE/t）· 128 SU",
            "GAS 口 2 只进气罐（氢 2000 mB + 氩 1000 mB）供造星；FLUID_IN 口 2 只进液罐供点石成金 / 铱（星馏分 + 息馏分）",
            "缺 FE / 欠应力 / 缺料 / 缺气 / 缺液 / 输出满 → 冻结进度；无冷却液；连续运行",
            "造星配方 4 个物品进槽只用 2 种（激光棒×1 + 钨锭×2）；FE/t ≤ 1000",
        ],
        node="molecular_reassembly",
        blueprint="分子重组仪蓝图.nbt",
        console="craft_machine_console_molecular_reassembler",
        console_items=[("v4_screen", "控制屏面板 ×2"), ("create:copper_sheet", "铜板 ×1"),
                       ("v4_cabinet", "暖瓷柜体 ×1"), ("control_pcb", "控制电路板 ×2"),
                       ("nd_laser_rod", "掺钕激光玻璃棒 ×2"), ("quartz_resonator", "石英谐振器 ×2")],
        cost_note="中控台吃 掺钕激光玻璃棒×2 + 石英谐振器×2 + 控制电路板×2；专属件吃 碳化钨 / 碳-碳 / 石英（整机需先有稀土 Nd₂O₃）",
        recipes=["synthesize_artificial_star", "reassemble_gold", "reassemble_iridium"],
        short="人工下界之星 1/炉次 · 金锭 1/炉次 · 铱锭 1/炉次（兜底）",
    ),
    dict(
        mid="void_distillation_tower", zh="虚空蒸馏塔", en="Void Distillation Tower",
        tier="必需生产 · 奇观",
        role="分馏设备：人工下界之星 → 塔顶 虚空星馏分 + 塔底 虚空釜残；仿生龙息 → 侧线 虚空息馏分 + 塔底 釜残（原版掉落仅 1/4 应急）",
        size_txt="5×6×5（150 格；非空气约 55~70）",
        finishes="steel 主（塔体 / 塔板段）+ graphite 辅（塔基 / 顶罩）；点缀：冷青 + 粉（虚空馏分双色，面积 ≤10%）",
        ports=[("ITEM_IN", "S (0,0,4)"), ("CONTROLLER", "S (2,0,4)"), ("ITEM_OUT", "S (4,0,4)"),
               ("FE", "W (0,0,1)"), ("STRESS", "E (4,0,1)"), ("FLUID_IN", "N (1,0,0)"), ("FLUID_OUT", "N (3,0,0)")],
        specs=[("vd_tray_column", "塔板柱（中段连纹；多层塔板 + 视镜）"),
               ("vd_reboiler", "再沸器（塔底加热段，热橙）"),
               ("vd_condenser", "塔顶冷凝器（冷青 / 粉渐层）"),
               ("vd_reflux", "回流分配器（回流比视窗 + 管线）")],
        rules=[
            "多段蒸馏塔（带塔板与回流）：同一台塔按进料切换「温度程序」——星进料=高温段（釜 260 °C / 顶 150 °C），龙息进料=加热段（釜 240 °C / 侧线 180 °C）",
            "塔：300 刻（15 s）· 48,000 FE（160 FE/t）· 48 SU · 高温；龙息：100 刻（5 s）· 16,000 FE（160 FE/t）· 32 SU · 加热",
            "FLUID_IN 1 只进液罐（仿生龙息）；FLUID_OUT 2 只出液罐（各 4000 mB，按馏分占罐）；物品进 = 人工下界之星 / 原版星 / 龙息瓶",
            "缺 FE / 欠应力 / 缺料 / 出液罐满 → 冻结进度；无冷却液；连续运行；原版掉落只作应急（1/4 产率）",
        ],
        node="void_distillation",
        blueprint="虚空蒸馏塔蓝图.nbt",
        console="craft_machine_console_void_distillation_tower",
        console_items=[("v4_screen", "控制屏面板 ×2"), ("create:copper_sheet", "铜板 ×1"),
                       ("v4_cabinet", "暖瓷柜体 ×1"), ("control_pcb", "控制电路板 ×2"),
                       ("rare_earth_phosphor", "稀土荧光粉 ×2"), ("quartz_resonator", "石英谐振器 ×2")],
        cost_note="中控台吃 稀土荧光粉×2 + 石英谐振器×2 + 控制电路板×2；专属件吃 钢 / 硼硅玻璃 / 石墨电极 / 铜（无原版 BOSS 掉落硬门槛）",
        recipes=["distill_void_star", "distill_bionic_breath",
                 "distill_vanilla_star_emergency", "distill_vanilla_breath_emergency"],
        extra_recipes=["make_bionic_dragon_breath", "reflux_void_residue"],
        short="星馏分 2000 mB/颗 · 息馏分 1000 mB/2000 mB 仿生龙息 · 釜残可回炼",
    ),
    dict(
        mid="bedrock_foundry", zh="基岩合金熔铸炉", en="Bedrock Alloy Foundry",
        tier="必需生产 · 新增",
        role="两用熔铸：① 熔 远古残骸 / 下界合金碎片 / 下界合金锭 → 液态下界合金；② 人工基岩 + 虚空星馏分 + 虚空息馏分 浸渍熔铸 → 基岩合金锭",
        size_txt="7×4×4（112 格；非空气约 45~60）",
        finishes="olive 主 + graphite 辅（外露热橙 ≤5%：熔池 / 浇口 / 锭模）",
        ports=[("ITEM_IN", "S (0,0,3)"), ("CONTROLLER", "S (3,0,3)"), ("ITEM_OUT", "S (6,0,3)"),
               ("FE", "W (0,0,0)"), ("STRESS", "E (6,0,0)"), ("FLUID_IN", "N (2,0,0)"), ("FLUID_OUT", "N (4,0,0)")],
        specs=[("bf_infusion_chamber", "浸渍腔（观察窗内双馏分液面）"),
               ("bf_mold_tray", "基岩合金锭模盘（连纹 2 格）"),
               ("bf_launder", "熔液流槽"),
               ("bf_heater", "感应加热套 / 炉头")],
        rules=[
            "熔：240 刻（12 s）· 36,000 FE（150 FE/t）· 64 SU · 高温；铸：400 刻（20 s）· 160,000 FE（400 FE/t）· 96 SU · 高温",
            "FLUID_IN 2 只进液罐（星馏分 / 息馏分，各 4000 mB）；FLUID_OUT 2 只出液罐（液态下界合金）",
            "熔配方要出液罐有空位；铸配方要星馏分 ≥500 + 息馏分 ≥500 mB；缺任何一项不启动（冻结）",
            "缺 FE / 欠应力 / 缺料 / 出液满 / 产品满 → 冻结进度；连续运行",
        ],
        node="bedrock_foundry",
        blueprint="基岩合金熔铸炉蓝图.nbt",
        console="craft_machine_console_bedrock_foundry",
        console_items=[("v4_screen", "控制屏面板 ×2"), ("create:copper_sheet", "铜板 ×1"),
                       ("v4_cabinet_brick", "砖砌柜体 ×1"), ("control_pcb", "控制电路板 ×2"),
                       ("artificial_bedrock", "人工基岩 ×2"), ("tungsten_carbide", "碳化钨 ×2")],
        cost_note="中控台吃 人工基岩×2 + 碳化钨×2 + 控制电路板×2；专属件吃 钴 / 碳-碳 / 石墨电极（在人工基岩造出来之后才建得起）",
        recipes=["cast_bedrock_alloy", "melt_liquid_netherite_debris",
                 "melt_liquid_netherite_scrap", "melt_liquid_netherite_ingot"],
        short="基岩合金锭 2/炉次；液态下界合金 1000 / 1000 / 5000 mB",
    ),
    dict(
        mid="spatial_compressor", zh="空间压缩工厂", en="Spatial Compression Factory",
        tier="终局物流 · 奇观",
        role="空间压缩：9 锭 → 1 块（基岩合金块 / 金块 / 铁块）与反向解压；基岩合金块唯一来源（Q8=A 时）",
        size_txt="7×4×4（112 格；非空气约 40~55）",
        finishes="steel 主 + porcelain 辅；点缀：冷青（折叠空间环）",
        ports=[("ITEM_IN", "S (0,0,3)"), ("CONTROLLER", "S (3,0,3)"), ("ITEM_OUT", "S (6,0,3)"),
               ("FE", "W (0,0,0)"), ("STRESS", "E (6,0,0)"), ("FLUID_IN", "N (3,0,0)")],
        specs=[("sc_compression_chamber", "压缩腔（折叠空间纹观察窗）"),
               ("sc_fold_ring", "折叠环（横跨 2 格连纹）"),
               ("sc_cargo_dock", "货柜坞 / 装载台")],
        rules=[
            "压块：100 刻（5 s）· 36,000 FE（360 FE/t）· 48 SU · —；解压：60 刻（3 s）· 12,000 FE（200 FE/t）· 32 SU · —",
            "压缩需 虚空息馏分 100 mB（基岩合金块）/ 25 mB（金 / 铁块）；解压不耗液（只吃 FE + 应力）",
            "FLUID_IN 单只进液罐；缺 FE / 欠应力 / 缺液 / 缺料 / 输出满 → 冻结进度；连续运行",
            "9 ↔ 1 可逆无损，无增殖",
        ],
        node="spatial_compressor",
        blueprint="空间压缩工厂蓝图.nbt",
        console="craft_machine_console_spatial_compressor",
        console_items=[("v4_screen", "控制屏面板 ×2"), ("create:copper_sheet", "铜板 ×1"),
                       ("v4_cabinet_steel", "钢灰柜体 ×1"), ("control_pcb", "控制电路板 ×2"),
                       ("bedrock_alloy_ingot", "基岩合金锭 ×2"), ("create:precision_mechanism", "精密构件 ×2")],
        cost_note="中控台吃 基岩合金锭×2 + 精密构件×2 + 控制电路板×2；专属件吃 基岩合金锭 / 铁板 / 铜（整机量级 ~4 基岩合金锭）",
        recipes=["spatial_compress_bedrock_alloy_block", "spatial_decompress_bedrock_alloy_block",
                 "spatial_compress_gold_block", "spatial_decompress_gold_block",
                 "spatial_compress_iron_block", "spatial_decompress_iron_block"],
        short="基岩合金块 9→1 / 1→9；金 / 铁块 9↔1",
    ),
    dict(
        mid="bedrock_forge", zh="基岩合金锻造台", en="Bedrock Alloy Forge",
        tier="终局装配 · 新增",
        role="终极装备装配台：基岩合金锭 + 能力原料 → 9 件装备（4 甲 5 工具）；原版工作台总装件门禁改归本节点",
        size_txt="5×4×4（80 格；非空气约 34~45）",
        finishes="olive 主 + steel 辅；点缀：烧橙工装 / 冷白刃口",
        ports=[("ITEM_IN", "S (0,0,3)"), ("CONTROLLER", "S (2,0,3)"), ("ITEM_OUT", "S (4,0,3)"),
               ("FE", "W (0,0,0)"), ("STRESS", "E (4,0,0)")],
        specs=[("bfg_anvil", "锻造砧 / 落锤"),
               ("bfg_quench", "淬火槽"),
               ("bfg_rack", "工装架 / 总装台")],
        rules=[
            "工具：100~160 刻 · 24,000~48,000 FE（240~300 FE/t）· 48~64 SU · 高温",
            "护甲：120~240 刻 · 48,000~96,000 FE（400 FE/t）· 64~96 SU · 高温",
            "纯物品机（无流体 / 气体口）：最多 2 种原料（锭 + 能力原料）",
            "缺 FE / 欠应力 / 缺料 / 输出满 → 冻结进度；连续运行",
        ],
        node="bedrock_forge",
        blueprint="基岩合金锻造台蓝图.nbt",
        console="craft_machine_console_bedrock_forge",
        console_items=[("v4_screen", "控制屏面板 ×2"), ("create:copper_sheet", "铜板 ×1"),
                       ("v4_cabinet_brick", "砖砌柜体 ×1"), ("control_pcb", "控制电路板 ×2"),
                       ("bedrock_alloy_ingot", "基岩合金锭 ×2"), ("nickel_superalloy_ingot", "镍基高温合金锭 ×2")],
        cost_note="中控台吃 基岩合金锭×2 + 镍基高温合金锭×2 + 控制电路板×2；专属件吃 基岩合金锭 / 铁板 / 石墨电极（量级：整机 ~6 基岩合金锭）",
        recipes=["forge_bedrock_sword", "forge_bedrock_pickaxe", "forge_bedrock_axe",
                 "forge_bedrock_shovel", "forge_bedrock_hoe", "forge_bedrock_helmet",
                 "forge_bedrock_chestplate", "forge_bedrock_leggings", "forge_bedrock_boots"],
        short="9 件装备（4 甲 5 工具）",
    ),
]

# 新增研究节点（6 个；P4 rank 6；branch=metal）
NEW_NODES = [
    dict(id="super_solid_aggregation", title="超固态物质聚合场", sub="人工基岩 · 凝相骨架聚合",
         branch="metal", stage="P4", rank=6,
         prereq=["tier_1um", "zone_refiner", "melting_furnace", "sintering_furnace",
                 "vacuum_arc_furnace", "organic_chemicals"],
         sample="unit_operations:hard_phase_blend",
         machine="aggregation_field",
         gate="硬质相复合粉（碳化钨 + 碳-碳 + 铱 + 稀土晶粒细化剂 预烧）+ 钴锭 + 液态下界合金 + 氩气",
         desc="超固态物质聚合场（5×5×5）：硬质相复合粉×2 + 钴锭×1 + 液态下界合金 1000 mB + 氩气 1000 mB → 人工基岩×2（600 刻 · 240,000 FE · 128 SU · 高温）。"),
    dict(id="molecular_reassembly", title="分子重组仪", sub="人工下界之星 · 点石成金 · 铱兜底",
         branch="metal", stage="P4", rank=6,
         prereq=["tier_1um", "crystal_puller", "zone_refiner", "melting_furnace",
                 "chemical_engineering", "organic_chemicals"],
         sample="unit_operations:neodymium_oxide",
         machine="molecular_reassembler",
         gate="掺钕激光玻璃棒（直拉单晶炉：氧化钕 + 熔融石英）+ 钨锭 + 氢 / 氩",
         desc="分子重组仪（5×5×5）：掺钕激光玻璃棒×1 + 钨锭×2 + 氢 2000 + 氩 1000 → 人工下界之星×1（600 刻 · 480,000 FE · 128 SU · 高温）；另有点石成金（深板岩×32 + 虚空星馏分 100 + 虚空息馏分 100 → 金锭）与铱兜底（80 万 FE）。"),
    dict(id="void_distillation", title="虚空蒸馏塔", sub="虚空相分馏 · 星馏分 / 息馏分 / 釜残",
         branch="metal", stage="P4", rank=6,
         prereq=["tier_1um", "molecular_reassembly", "chemical_engineering", "organic_chemicals"],
         sample="unit_operations:rare_earth_phosphor",
         machine="void_distillation_tower",
         gate="人工下界之星（分子重组仪）+ 仿生龙息（稀土荧光粉 + 萤石粉 + 硫粉 + 蒸汽，化学池）",
         desc="虚空蒸馏塔（5×6×5）：人工下界之星 → 虚空星馏分 2000 mB + 釜残 250 mB（高温段）；仿生龙息 2000 mB → 虚空息馏分 1000 mB + 釜残 1000 mB（加热段）；原版下界之星 / 龙息瓶只作 1/4 应急。另配化学池配方 仿生龙息配制 + 釜残回炼。"),
    dict(id="bedrock_foundry", title="基岩合金熔铸炉", sub="液态下界合金 · 基岩合金浸渍熔铸",
         branch="metal", stage="P4", rank=6,
         prereq=["super_solid_aggregation", "void_distillation", "melting_furnace", "vacuum_arc_furnace"],
         sample="unit_operations:artificial_bedrock",
         machine="bedrock_foundry",
         gate="人工基岩（超固态聚合场）+ 虚空星馏分 + 虚空息馏分（虚空蒸馏塔）",
         desc="基岩合金熔铸炉（7×4×4）：熔 远古残骸 / 下界合金碎片 / 下界合金锭 → 液态下界合金（1000 / 1000 / 5000 mB）；浸渍熔铸 人工基岩×2 + 虚空星馏分 500 mB + 虚空息馏分 500 mB → 基岩合金锭×2（400 刻 · 160,000 FE · 96 SU · 高温）。取代占位 fab_chem_bedrock_alloy。"),
    dict(id="spatial_compressor", title="空间压缩工厂", sub="9 → 1 空间压块 · 物流奇观",
         branch="metal", stage="P4", rank=6,
         prereq=["bedrock_foundry", "void_distillation"],
         sample="unit_operations:bedrock_alloy_ingot",
         machine="spatial_compressor",
         gate="基岩合金锭（熔铸炉）+ 虚空息馏分（虚空蒸馏塔）",
         desc="空间压缩工厂（7×4×4）：9 基岩合金锭 + 虚空息馏分 100 mB → 基岩合金块（100 刻 · 36,000 FE），反向解压；金 / 铁块 9↔1。基岩合金块唯一来源（删 3×3 手搓）。"),
    dict(id="bedrock_forge", title="基岩合金锻造台", sub="终局装备 · 9 件锻造",
         branch="metal", stage="P4", rank=6,
         prereq=["bedrock_foundry", "spatial_compressor"],
         sample="unit_operations:bedrock_alloy_ingot",
         machine="bedrock_forge",
         gate="基岩合金锭（熔铸炉）+ 基岩合金块（空间压缩工厂）+ 1μm 芯片 / 控制电路板（tier_1um）",
         desc="基岩合金锻造台（5×4×4）：锻造 9 件装备（4 甲 5 工具；头盔+碳化钨 / 胸甲+铱 / 护腿+碳-碳 / 靴子+人工基岩，能力←原料）；原版工作台搓的 quantum_control_core / self_check_shield_module / bedrock_gold_composite 改归本节点。"),
]

# 命名（已拍板：虚空蒸馏塔；保留候选表）
TOWER_CANDIDATES = [
    ("虚空蒸馏塔", "Void Distillation Tower", "void_distillation_tower", "void_distillation",
     "已拍板默认。炼化行业标准叫法（常压蒸馏塔 / 减压蒸馏塔都能切多馏分）；多段塔板 + 侧线采出 + 塔底釜残，名副其实。", True),
    ("虚空精馏塔", "Void Rectification Tower", "void_rectifier", "void_rectification",
     "「精馏」= 带回流的多级分离，化工规范更强调高纯度；若更看重“精制/回流”味道可选。", False),
    ("虚空分馏塔", "Void Fractionation Tower", "void_fractionator", "void_fractionation",
     "强调「按沸程切多馏分」；最贴多馏分叙事，但偏炼油分馏语境。", False),
    ("虚空分离塔", "Void Separation Tower", "void_separator", "void_separation",
     "功能中性直白；缺“塔板/回流/馏分”的工艺感。", False),
    ("虚空提纯塔", "Void Refining Tower", "void_refiner", "void_refining",
     "偏“产品提纯”，不强调来源是混合进料。", False),
    ("异相蒸馏塔", "Heterophase Distillation Tower", "heterophase_distiller", "heterophase_distillation",
     "不带「虚空」术语基；若将来不用虚空系列可作备选。", False),
]
TERM_CANDIDATES = [
    ("凝相 / 虚空相", "凝相（凝聚态硬质骨架料，原「物理相」）；虚空相 / 虚空物（原「魔幻相」，含星馏分 / 息馏分 / 釜残）", True),
    ("凝相 / 虚空", "把「虚空」当物质总称（不缀“相”）：凝相料 + 虚空物（虚空星馏分 / 虚空息馏分）", False),
    ("物理相 / 虚空相", "只改魔幻相→虚空相；物理相保留旧称", False),
    ("实相 / 虚空相", "实相对虚空，对立最整齐；但与旧文档「物理相」换算多一层", False),
    ("凝相 / 虚焉相", "用户曾提议的「虚焉」；本次已拍板改用「虚空」", False),
]

# 待拍板
QUESTIONS = [
    ("Q1", "终局材料线 + 奇观群的整体范围？", [
        ("A", "按本修订版：重做基岩合金链 + 人工下界之星 / 仿生龙息 / 具体稀土 + 6 台奇观群", "建议"),
        ("B", "只做材料链（含人工星 / 仿生龙息），6 台奇观下一轮", ""),
        ("C", "维持旧占位 fab_chem_bedrock_alloy / 降级为普通合金", ""),
    ]),
    ("Q2", "实装节奏？", [
        ("A", "三阶段：P1 材料链（物品/流体/上游配方 + 稀土细化剂 + 激光棒）→ P2 6 台机器（聚合场/分子重组仪/虚空蒸馏塔/熔铸炉/空间压缩工厂/锻造台）→ P3 美术/手册/蓝图", "建议"),
        ("B", "一次全上", ""),
        ("C", "先做「分子重组仪 + 虚空蒸馏塔 + 熔铸炉」三台（人工星→虚空相→基岩合金的必经链）试点", ""),
    ]),
    ("Q3", "人工下界之星放在哪台机器合成？", [
        ("A", "分子重组仪（把原「点石成金」奇观升级为必经生产设备；造星 + 点石成金 + 铱兜底）", "建议"),
        ("B", "化学池 + 真空烧结炉多步（不走奇观机器；分子重组仪仍只是奇观）", ""),
        ("C", "新增第 7 台专用机器（星核合成炉）", ""),
    ]),
    ("Q4", "熔下界合金走哪台机器？", [
        ("A", "基岩合金熔铸炉带 FLUID_OUT（熔残骸/碎片/锭 + 浸渍熔铸一体；需补 GasMachineBlockEntity 出液罐/出液口）", "建议"),
        ("B", "改走化学池 superheated（零 Java 改动），熔铸炉只做铸造", ""),
    ]),
    ("Q5", "铱的供应路线？", [
        ("A", "真空电弧炉确定性路线：贵金属精矿×2 + H₂ 2000 → 铱锭×1（旧 2% 副产保留）", "建议"),
        ("B", "保持只靠 precious_reduce 2% 概率", ""),
    ]),
    ("Q6", "液态下界合金的三档汇率？", [
        ("A", "远古残骸 1000 / 下界合金碎片 1000 / 下界合金锭 5000 mB（沿用旧口径参考）", "建议"),
        ("B", "下界合金锭 4000 mB（与 4 碎片严格等当量，去掉 25% 铸造溢价）", ""),
    ]),
    ("Q7", "仿生龙息 / 虚空馏分的产率设置？", [
        ("A", "仿生龙息：荧光粉×1+萤石粉×2+硫粉×1+蒸汽 1000 → 4000 mB；塔 2:1 得息馏分 1000 mB；人工星 → 星馏分 2000 mB；原版掉落 1/4 应急", "建议"),
        ("B", "更肝：仿生龙息 2000 mB / 次；人工星 1000 mB；原版掉落 1/8", ""),
        ("C", "更松：仿生龙息 8000 mB / 次；人工星 4000 mB；原版掉落 1/2", ""),
    ]),
    ("Q8", "基岩合金块由谁造？", [
        ("A", "空间压缩工厂独占（9 锭 + 虚空息馏分 100 mB → 1 块）；删 fab_craft_bedrock_alloy_block", "建议"),
        ("B", "保留工作台 3×3 手搓；空间压缩工厂只做金 / 铁块物流演示", ""),
    ]),
    ("Q9", "9 件装备的配方怎么接？", [
        ("A", "基岩合金锻造台出 9 件装备（4 甲 5 工具）+ 护甲按「能力←原料」加碳化钨/铱/碳-碳/人工基岩各 1", "建议"),
        ("B", "工作台 / Create 机械合成配方（不进锻造台），不加能力原料", ""),
    ]),
    ("Q10", "分子重组仪的铱兜底配方要不要？", [
        ("A", "要：深板岩×64 + 虚空星馏分 1000 + 虚空息馏分 1000 + 80 万 FE → 铱锭×1（比正线贵得多）", "建议"),
        ("B", "不要：分子重组仪只做人工星 + 点石成金", ""),
    ]),
    ("Q11", "稀土晶粒细化剂做成复合物还是直接用氧化镧？", [
        ("A", "复合物：氧化镧×1 + 氧化铈×1 → 稀土晶粒细化剂×8（化学池）；人工基岩每炉次用 1 份", "建议"),
        ("B", "直接用氧化镧×1（省一个物品，但氧化铈少一个终局用途）", ""),
    ]),
    ("Q12", "人工基岩要不要钴粘结相？", [
        ("A", "要：硬质相复合粉×2 + 钴锭×1（现实 WC-Co 硬质合金依据，顺便给钴链终局用途）", "建议"),
        ("B", "不要：只用复合粉 + 液态下界合金", ""),
    ]),
    ("Q13", "虚空釜残怎么处理？", [
        ("A", "化学池回炼：釜残 1000 + 蒸汽 1000 → 仿生龙息 500 mB（25% 回收；耗蒸汽/FE，非增殖环）", "建议"),
        ("B", "只作废液可排（不设回炼配方）", ""),
    ]),
    ("Q14", "稀土前端链换新后，终局侧怎么衔接？", [
        ("A", "终局只硬依赖 P507 下游的具体产物 id（lanthanum_oxide / cerium_oxide / neodymium_oxide / rare_earth_phosphor）；前端中间物（rare_earth_leachate 等）变动不影响本方案", "建议"),
        ("B", "等稀土前端旧物品清理完 / 下游 id 定稿后再定终局配方", ""),
    ]),
    ("Q15", "研究树 6 个新节点放哪条泳道？", [
        ("A", "沿用现成 metal（冶金与材料）泳道；不动 Java UI 的 7 条 LANES", "建议"),
        ("B", "新增 wonder 泳道（要改 ResearchTree.BRANCHES + ResearchUiLayout.LANES + 自测）", ""),
    ]),
    ("Q16", "术语对照用哪套？", [
        ("A", "凝相 / 虚空相（推荐；机器名「虚空蒸馏塔」）", "建议"),
        ("B", "凝相 / 虚空（物质总称「虚空物」）", ""),
        ("C", "物理相 / 虚空相（物理相保留旧称）", ""),
        ("D", "实相 / 虚空相", ""),
    ]),
    ("Q17", "原版下界之星 / 龙息（boss 掉落）怎么处理？", [
        ("A", "保留为 1/4 低效应急路线，仍走虚空蒸馏塔（Q7=A 同款）", "建议"),
        ("B", "彻底删掉原版掉落配方（只能走工业链）", ""),
        ("C", "原版掉落保满额（工业链只是可自动化替代）", ""),
    ]),
    ("Q18", "机器 BE 怎么扩？", [
        ("A", "复用公开的 GasMachineBlockEntity：补 FLUID_OUT 出液罐/出液口 + 按机种 1~2 只进液罐 / 1~2 只出液罐", "建议"),
        ("B", "新建 WonderMachineBlockEntity 子类/独立类", ""),
    ]),
    ("Q19", "预览/材料 旧稿要不要按 v5 返工？", [
        ("A", "返工：5 只流体重画（≤7 色 / ≤238 / 无孤立 / 真 flow）；4 件新物品补画；钨/铱晶粒改有序抖动；碳-碳编织纹加强", "建议"),
        ("B", "直接搬进游戏，先跑通再说", ""),
    ]),
    ("Q20", "「星辉能量核心 / 基岩采掘 / 空间投送」是否留作 P3 扩展？", [
        ("A", "是：本轮不做，只写进扩展接口（注意本模组 FE 蓄电 maxExtract=0 政策）", "建议"),
        ("B", "本轮顺手做星辉能量核心（发电奇观）", ""),
    ]),
]

# 美术：预览/材料 现有稿与修订后的对象对照
MAT_ART = [
    ("tungsten_carbide", "碳化钨", "item（新物品，待注册）", "tungsten_carbide_16.png", "solid",
     "冷灰白 · 细密硬质晶粒", "预览有 16px 稿；拷进 textures/item/ + 物品模型 + lang；晶粒建议改有序抖动"),
    ("carbon_carbon", "碳-碳复合材料", "item（已有 carbon_carbon.png）", "carbon_carbon_16.png", "solid",
     "暖黑 · 编织纹", "游戏内已有（5 色 / max 81，与预览一致）；编织纹偏弱，可加强"),
    ("iridium", "铱锭", "item（已有 iridium_ingot.png）", "iridium_16.png", "solid",
     "冷银白 · 比碳化钨更亮更镜面", "游戏内已有 iridium_ingot.png（6 色 / max 176，与预览 7 色 226 不同）；与碳化钨仍偏像"),
    ("artificial_bedrock", "人工基岩", "item（新物品，待注册）", "artificial_bedrock_16.png", "solid",
     "暖中灰 · 基岩乱斑", "预览有 16px 稿；拷进 textures/item/ + 物品模型 + lang"),
    ("rare_earth", "稀土精矿（旧稿，本方案已不用）", "item（盘上已有，稀土前端正在重做）", "rare_earth_16.png", "solid",
     "钕紫粉堆", "本方案不引用 rare_earth_concentrate；稀土末端改用 La/Ce/Nd 氧化物 + 稀土荧光粉（前端同步：" + RE_FRONT_STATE[:24] + "）"),
    ("liquid_netherite", "液态下界合金", "fluid（新流体，待注册）", "liquid_netherite_still_16.png", "fluid",
     "暗棕金 · 熔融流动亮暗带", "预览 8 色 / max 232（色数 >7）；flow 占位 → 重画真 flow + 压到 ≤7 色"),
    ("void_star_distillate", "虚空星馏分（旧稿名：液态下界之星）", "fluid（新流体，待注册）", "liquid_nether_star_still_16.png", "fluid",
     "黄白星核 + 冷青辉", "预览 9 色 / max 255（超 ≤238）；flow 占位 → 必须重画并改名"),
    ("void_breath_distillate", "虚空息馏分（旧稿名：龙息浓缩液）", "fluid（新流体，待注册）", "dragon_breath_concentrate_still_16.png", "fluid",
     "蓝 + 粉双色 · 两色分层", "预览 8 色 / max 238（色数 >7）；flow 占位 → 重画 + 改名"),
    ("bionic_dragon_breath", "仿生龙息", "fluid（新流体，待注册）", None, "fluid",
     "蓝 + 粉双色雾液（与息馏分同色系但更淡、带颗粒）", "新画：可复用旧龙息预览色板；≤7 色 / ≤238 / 无孤立 / 真 flow"),
    ("void_residue", "虚空釜残", "fluid（新流体，待注册）", None, "fluid",
     "暗紫灰 / 焦褐重质残液", "新画：低饱和暗色（塔底重馏分）；≤7 色 / ≤238 / 无孤立 / 真 flow"),
]


def live_note():
    return {"nodes": len(NODES), "gates": len(LIVE_GATES), "edges": LIVE_EDGES,
            "recipes": N_RECIPES, "machines": len(KNOWN_MACHINES)}


# ═══════════════════════════════════════════════════════════════════════════
# 3 · 方案自检
# ═══════════════════════════════════════════════════════════════════════════
def validate_proposal():
    errs = []
    new_item_ids = {"unit_operations:" + x[0] for x in NEW_ITEMS}
    new_fluid_ids = {"unit_operations:" + x[0] for x in NEW_FLUIDS}
    rid_set = {r["id"] for r in RECIPES}
    if len(rid_set) != len(RECIPES):
        errs.append("recipe id 重复")
    node_ids = {n["id"] for n in NEW_NODES} | set(BY_ID)

    def known(i):
        return (not i.startswith("unit_operations:")) or has_item(i) or i in new_item_ids or has_fluid(i) or i in new_fluid_ids

    for r in RECIPES:
        for kind, i, n in r.get("ins", []) + r.get("fins", []) + r.get("gins", []) + r.get("outs", []):
            if not known(i):
                errs.append(f"{r['id']} 引用未知 id：{i}")
        if r["fe"] % r["ticks"] != 0:
            errs.append(f"{r['id']} fe/ticks 非整数：{r['fe']}/{r['ticks']}")
        fpt = (r["fe"] + r["ticks"] - 1) // r["ticks"]
        if fpt > 1024:
            errs.append(f"{r['id']} FE/t {fpt} > MAX_RECEIVE 1024")
        if r["kind"] == "machine" and r["heat"] != "—" and r["fe"] <= 0:
            errs.append(f"{r['id']} machine_recipe 热档非 — 但 fe=0")
        n_in_items = sum(1 for k, _, _ in r.get("ins", []) if k == "item")
        n_out_items = sum(1 for k, _, _ in r.get("outs", []) if k == "item")
        if n_in_items > 4 or n_out_items > 4:
            errs.append(f"{r['id']} 物品条目 >4（GasMachineBlockEntity 只有 4 进 / 4 出槽）")
        if sum(1 for k, _, _ in r.get("fins", []) if k == "fluid") > 2:
            errs.append(f"{r['id']} 进液种类 >2")
        if sum(1 for k, _, _ in r.get("gins", []) if k == "gas") > 2:
            errs.append(f"{r['id']} 进气种类 >2")
        if n_out_items > 4:
            errs.append(f"{r['id']} 物品产出 >4")
        if r["node"] not in node_ids:
            errs.append(f"{r['id']} 归属节点不存在：{r['node']}")
        if r["kind"] == "station" and r["node"] != "crystal_puller":
            errs.append(f"{r['id']} station 节点应为 crystal_puller")
    for n in NEW_NODES:
        for p in n["prereq"]:
            if p not in node_ids:
                errs.append(f"节点 {n['id']} 前置不存在：{p}")
        if n["machine"] not in {m["mid"] for m in MACHINES}:
            errs.append(f"节点 {n['id']} 机器不存在：{n['machine']}")
    for m in MACHINES:
        for rid in m["recipes"] + m.get("extra_recipes", []):
            if rid not in rid_set:
                errs.append(f"机器 {m['mid']} 引用了不存在的配方 {rid}")
    # 不得再引用稀土精矿黑盒
    for r in RECIPES:
        blob = json.dumps(r, ensure_ascii=False)
        if "rare_earth_concentrate" in blob:
            errs.append(f"{r['id']} 仍引用 rare_earth_concentrate")
    return errs


PROPOSAL_ERRORS = validate_proposal()

# ── 动态统计 ──
NEW_RID_OWNER = {r["id"]: r["node"] for r in RECIPES}
CONSOLE_IDS = {m["console"]: m["node"] for m in MACHINES}

GATE_DELTA = collections.Counter()
for rid, node in list(NEW_RID_OWNER.items()) + list(CONSOLE_IDS.items()):
    old = owner_of_recipe(rid)
    if old is None:
        GATE_DELTA[node] += 1
    elif old != node:
        GATE_DELTA[old] -= 1
        GATE_DELTA[node] += 1
for rid, (old, new, _) in REOWNED.items():
    old_owner = owner_of_recipe(rid)
    if old_owner != new:
        if old_owner:
            GATE_DELTA[old_owner] -= 1
        GATE_DELTA[new] += 1
for rid, (old, _) in REMOVED_RECIPES.items():
    old_owner = owner_of_recipe(rid)
    if old_owner:
        GATE_DELTA[old_owner] -= 1

PROJECTED_NODES = len(NODES) + len(NEW_NODES)
PROJECTED_GATES = len(LIVE_GATES) + sum(GATE_DELTA.values())
PROJECTED_EDGES = LIVE_EDGES + sum(len(n["prereq"]) for n in NEW_NODES)
PROJECTED_RECIPES = N_RECIPES + len(RECIPES) + len(CONSOLE_IDS) - len(
    [k for k in REMOVED_RECIPES if k in recipes])


def fmt_entry(kind, i, n):
    nm = zh(i)
    code = id_code(i)
    if kind == "item":
        return f'<b>{esc(nm)}</b> <span class="muted small">{esc(code)}</span> ×{n}'
    return f'<b>{esc(nm)}</b> <span class="muted small">{esc(code)}</span> {n} mB'


def recipe_rows():
    rows = []
    last_grp = None
    for r in RECIPES:
        if r.get("grp") != last_grp:
            rows.append(r.get("grp", ""))
            last_grp = r.get("grp")
        ins = [fmt_entry(k, i, n) for k, i, n in r.get("ins", [])]
        ins += [fmt_entry(k, i, n) for k, i, n in r.get("fins", [])]
        ins += [fmt_entry(k, i, n) for k, i, n in r.get("gins", [])]
        outs = [fmt_entry(k, i, n) for k, i, n in r.get("outs", [])]
        fpt = r["fe"] // r["ticks"]
        machine_txt = r["machine"] if r["kind"] == "machine" else f'{r["machine"]}（{r["kind"]}）'
        rows.append([
            f'<code>{esc(r["id"])}</code><br><span class="small muted">{esc(r["title"])}</span>',
            f'<code>{esc(machine_txt)}</code>',
            " · ".join(ins) or "—",
            " · ".join(outs) or "—",
            f'{r["ticks"]}<br><span class="muted small">{r["ticks"]/20:.1f} s</span>',
            f'{r["fe"]:,}<br><span class="muted small">{fpt} FE/t</span>',
            f'{r["stress"]}',
            esc(r["heat"]),
            f'<code>{esc(r["node"])}</code>',
            f'<span class="small">{esc(r["note"])}</span>',
        ])
    return rows


def _disk_fe(rid, default_fe=0, default_ticks=100):
    d = disk_recipe(rid)
    if not d:
        return default_fe, default_ticks
    fe = int(d.get("fe", 0) or 0)
    if fe == 0:
        fe = int(d.get("processing_time", 0) or 0) * int(d.get("fe_per_tick", 0) or 0)
    ticks = int(d.get("processing_time", d.get("ticks", default_ticks)) or default_ticks)
    return fe, ticks


def plan_numbers():
    """每 2 锭炉次与每锭当量（全部由 RECIPES + 盘上既有配方推，不手填结果）。"""
    by = {r["id"]: r for r in RECIPES}
    cc_fe, cc_ticks = _disk_fe("fab_chem_carbon_carbon", 11520, 240)
    wox_fe, wox_ticks = _disk_fe("metal_tungsten_oxide", 3600, 120)
    wpow_fe, wpow_ticks = _disk_fe("metal_tungsten_powder", 0, 100)
    wti_fe, wti_ticks = _disk_fe("metal_tungsten_ingot", 7200, 120)
    cu_fe, cu_ticks = _disk_fe("electrolytic_copper", 6400, 100)
    pconc_fe, pconc_ticks = _disk_fe("precious_concentrate", 0, 120)
    co_smelt_fe, co_smelt_ticks = _disk_fe("refined_smelt_cobalt", 7200, 120)
    co_ref_fe, co_ref_ticks = _disk_fe("refine_cobalt", 3000, 100)
    # process_station 常量（StationBalance）：直拉 400 刻 × 64 FE/t；高温炉 200 刻 × 64 FE/t
    pull_fe, pull_ticks = 64 * 400, 400
    silica_fe, silica_ticks = 64 * 200, 200
    # 每 2 锭炉次（1 炉次聚合 + 1 炉次熔铸）
    items = [
        ("超固态聚合（B）", by["aggregate_artificial_bedrock"]["fe"], by["aggregate_artificial_bedrock"]["ticks"]),
        ("硬质相复合粉预烧（B）", by["sinter_hard_phase_blend"]["fe"], by["sinter_hard_phase_blend"]["ticks"]),
        ("碳化钨烧结（B）", by["sinter_tungsten_carbide"]["fe"], by["sinter_tungsten_carbide"]["ticks"]),
        ("碳-碳（化学池，2 个）", cc_fe * 2, cc_ticks * 2),
        ("三氧化钨焙烧 ×2（既有）", wox_fe * 2, wox_ticks * 2),
        ("钨粉氢还原 ×2（既有，0 FE）", wpow_fe * 2, wpow_ticks * 2),
        ("铱真空电弧（B）", by["metal_iridium_reduce"]["fe"], by["metal_iridium_reduce"]["ticks"]),
        ("铜电解阳极泥 ×2", cu_fe * 2, cu_ticks * 2),
        ("贵金属精矿浸出 ×2（0 FE）", pconc_fe * 2, pconc_ticks * 2),
        ("钴熔炼/浸出 ×0.5", (co_smelt_fe + co_ref_fe) * 0.5, (co_smelt_ticks + co_ref_ticks) * 0.5),
        ("稀土晶粒细化剂 ×1/8（0 FE）", 0, by["make_re_grain_refiner"]["ticks"] / 8),
        ("熔液态下界合金（B）", by["melt_liquid_netherite_debris"]["fe"], by["melt_liquid_netherite_debris"]["ticks"]),
        ("人工下界之星合成 ×0.25", by["synthesize_artificial_star"]["fe"] * 0.25, by["synthesize_artificial_star"]["ticks"] * 0.25),
        ("掺钕激光玻璃棒 ×0.25（直拉）", pull_fe * 0.25, pull_ticks * 0.25),
        ("熔融石英 ×0.5（高温炉）", silica_fe * 0.5, silica_ticks * 0.5),
        ("造星用钨锭 ×0.5（含氧化钨/钨粉）", (wti_fe + 2 * wox_fe) * 0.5, (wti_ticks + 2 * wox_ticks + 2 * wpow_ticks) * 0.5),
        ("虚空星馏分精馏 ×0.25", by["distill_void_star"]["fe"] * 0.25, by["distill_void_star"]["ticks"] * 0.25),
        ("仿生龙息配制 ×0.25", by["make_bionic_dragon_breath"]["fe"] * 0.25, by["make_bionic_dragon_breath"]["ticks"] * 0.25),
        ("仿生龙息精馏 ×0.5", by["distill_bionic_breath"]["fe"] * 0.5, by["distill_bionic_breath"]["ticks"] * 0.5),
        ("基岩合金熔铸（B）", by["cast_bedrock_alloy"]["fe"], by["cast_bedrock_alloy"]["ticks"]),
    ]
    total_batch_fe = sum(x[1] for x in items)
    return by, items, total_batch_fe


# ═══════════════════════════════════════════════════════════════════════════
# 4 · 美术资产统计
# ═══════════════════════════════════════════════════════════════════════════
def tex_stats(p: Path):
    if Image is None or not p.exists():
        return None
    try:
        im = Image.open(p).convert("RGBA")
        w, h = im.size
        px = im.load()
        cols = set()
        maxch = 0
        tot = 0
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if a > 0:
                    cols.add((r, g, b))
                    maxch = max(maxch, r, g, b)
                    tot += 1
        iso = 0
        for y in range(h):
            for x in range(w):
                if px[x, y][3] == 0:
                    continue
                c = px[x, y][:3]
                same = False
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] > 0 and px[nx, ny][:3] == c:
                        same = True
                        break
                if not same:
                    iso += 1
        return {"size": f"{w}×{h}", "colors": len(cols), "maxch": maxch, "iso": iso / tot if tot else 0.0}
    except Exception:
        return None


def data_uri(p: Path):
    try:
        return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")
    except Exception:
        return ""


def tex_img(p: Path, px=64):
    uri = data_uri(p)
    if not uri:
        return '<span class="muted small">（无图）</span>'
    return f'<img class="tex" width="{px}" height="{px}" alt="" src="{uri}">'


# ═══════════════════════════════════════════════════════════════════════════
# 5 · CSS / JS
# ═══════════════════════════════════════════════════════════════════════════
CSS = r"""
:root{
  --bg:#0d1217;--bg2:#111a22;--panel:#151e27;--panel2:#1b2632;--line:#2a3846;
  --tx:#e7eef5;--dim:#93a5b6;--acc:#f1e3c6;--blue:#6cb6e8;--good:#3ddc97;
  --warn:#f5b942;--bad:#ef6a5b;--purple:#b79cf5;--teal:#39d0c4;
  --code:rgba(255,255,255,.07);--shadow:0 8px 24px rgba(0,0,0,.25);
}
:root[data-theme="light"]{
  --bg:#f3f6f9;--bg2:#e9eef3;--panel:#ffffff;--panel2:#eef3f7;--line:#d4dde5;
  --tx:#18222c;--dim:#566575;--acc:#243747;--blue:#1e6fb8;--good:#12855a;
  --warn:#a86b00;--bad:#c43b2f;--purple:#6d4bd0;--teal:#0f8f86;
  --code:rgba(0,0,0,.06);--shadow:0 8px 24px rgba(20,40,60,.10);
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.7 "Segoe UI","Microsoft YaHei","PingFang SC",sans-serif}
a{color:var(--blue);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:1220px;margin:0 auto;padding:0 18px 72px}
header{background:linear-gradient(180deg,var(--bg2),var(--bg));border-bottom:1px solid var(--line);padding:28px 0 20px;margin-bottom:6px}
:root[data-theme="light"] header{background:linear-gradient(180deg,#e2e9f0,var(--bg))}
h1{font-size:25px;margin:0 0 6px;color:var(--acc);letter-spacing:.3px;line-height:1.35}
h2{font-size:20px;margin:38px 0 12px;padding-left:11px;border-left:4px solid var(--blue);color:var(--acc);scroll-margin-top:58px}
h3{font-size:15.5px;margin:0 0 6px;color:var(--tx)}
h4{font-size:13.5px;margin:14px 0 4px;color:var(--blue)}
p{margin:6px 0}
.sub{color:var(--dim);font-size:13px}
.muted{color:var(--dim)}
.small{font-size:12.5px}
code{font-family:Consolas,"Cascadia Mono","Courier New",monospace;background:var(--code);padding:1px 5px;border-radius:4px;font-size:12.5px;color:var(--acc);word-break:break-word}
strong,b{color:var(--tx)}
.topline{display:flex;justify-content:space-between;gap:12px;align-items:flex-start;flex-wrap:wrap}
.toggle{background:var(--panel);color:var(--dim);border:1px solid var(--line);border-radius:16px;padding:4px 12px;font-size:12px;cursor:pointer}
.toggle:hover{color:var(--tx);border-color:var(--blue)}
.badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.badge{font-size:12px;border:1px solid var(--line);border-radius:999px;padding:2px 10px;background:var(--panel);color:var(--dim);white-space:nowrap}
.badge b{color:var(--tx);font-weight:600}
.badge.ok{border-color:var(--good);color:var(--good)}
.badge.ok b{color:var(--good)}
.badge.warn{border-color:var(--warn);color:var(--warn)}
.badge.warn b{color:var(--warn)}
nav.toc{position:sticky;top:0;z-index:20;background:var(--bg);border-bottom:1px solid var(--line);padding:8px 0;display:flex;gap:6px 14px;flex-wrap:wrap;font-size:13px;margin-bottom:4px}
nav.toc a{color:var(--dim);white-space:nowrap}
nav.toc a:hover{color:var(--blue)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:12px 0}
.tile{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:11px 14px}
.tile .k{font-size:12px;color:var(--dim)}
.tile .v{font-size:23px;font-weight:700;line-height:1.25;color:var(--tx);letter-spacing:-.3px}
.tile .v small{font-size:12px;color:var(--dim);font-weight:400;letter-spacing:0}
.tile .n{font-size:11.5px;color:var(--dim);margin-top:2px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:15px 17px;margin:12px 0;box-shadow:var(--shadow)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:12px;margin:12px 0}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:13px 15px;box-shadow:var(--shadow)}
.card.accent-good{border-left:4px solid var(--good)}
.card.accent-warn{border-left:4px solid var(--warn)}
.card.accent-bad{border-left:4px solid var(--bad)}
.card.accent-blue{border-left:4px solid var(--blue)}
.card.accent-purple{border-left:4px solid var(--purple)}
.card.accent-teal{border-left:4px solid var(--teal)}
.card-head{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:7px}
.card-head h3{flex:1 1 180px}
.chip{display:inline-block;font-size:11.5px;border:1px solid var(--line);border-radius:999px;padding:1px 8px;color:var(--dim);white-space:nowrap;line-height:1.6}
.chip.ok{color:var(--good);border-color:var(--good)}
.chip.warn{color:var(--warn);border-color:var(--warn)}
.chip.bad{color:var(--bad);border-color:var(--bad)}
.chip.blue{color:var(--blue);border-color:var(--blue)}
.chip.purple{color:var(--purple);border-color:var(--purple)}
.chip.teal{color:var(--teal);border-color:var(--teal)}
ul,ol{margin:6px 0;padding-left:22px}
li{margin:3px 0}
.card ul,.card ol{padding-left:19px}
.kv{display:grid;grid-template-columns:108px 1fr;gap:5px 10px;margin:6px 0 0;font-size:13px}
.kv dt{color:var(--dim);font-weight:600}
.kv dd{margin:0}
@media(max-width:520px){.kv{grid-template-columns:1fr;gap:0 0}.kv dd{margin-bottom:6px}}
.callout{border:1px solid var(--line);border-left:4px solid var(--blue);border-radius:10px;padding:11px 14px;margin:10px 0;background:var(--panel2);font-size:13px}
.callout.good{border-left-color:var(--good)}
.callout.warn{border-left-color:var(--warn)}
.callout.bad{border-left-color:var(--bad)}
.callout .t{font-weight:700;color:var(--tx);margin-bottom:3px}
.tbl-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:10px;margin:10px 0;background:var(--panel)}
table{border-collapse:collapse;width:100%;min-width:720px;font-size:13px}
th,td{padding:7px 10px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
th{background:var(--panel2);color:var(--acc);font-weight:600;white-space:nowrap;position:sticky;top:0}
tr:last-child td{border-bottom:none}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tr.grp td{background:var(--panel2);color:var(--acc);font-weight:600}
table.compact th,table.compact td{padding:5px 8px}
.flow{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:8px 0}
.flow .f{background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:4px 8px;font-size:12px;white-space:nowrap}
.flow .f.new{border-color:var(--good);color:var(--good)}
.flow .f.chg{border-color:var(--warn);color:var(--warn)}
.flow .f.bad{border-color:var(--bad);color:var(--bad)}
.flow .f.ok{border-color:var(--blue);color:var(--blue)}
.flow .f.dim{opacity:.75}
.flow .ar{color:var(--dim);font-size:12px}
details{border:1px solid var(--line);border-radius:8px;padding:6px 10px;margin:6px 0;background:var(--panel2)}
details summary{cursor:pointer;color:var(--dim);font-size:12.5px}
details[open] summary{margin-bottom:5px}
.timeline{position:relative;margin:14px 0 6px;padding-left:28px}
.timeline:before{content:"";position:absolute;left:9px;top:6px;bottom:6px;width:2px;background:var(--line)}
.tl{position:relative;margin:0 0 14px}
.tl:before{content:"";position:absolute;left:-24px;top:8px;width:12px;height:12px;border-radius:50%;background:var(--bg);border:3px solid var(--blue)}
.tl.mile:before{border-color:var(--good)}
.tl.risk:before{border-color:var(--warn)}
.tl .stage-k{font-size:11.5px;letter-spacing:.6px;color:var(--dim);text-transform:uppercase}
.tl .stage-t{font-size:16px;font-weight:700;color:var(--acc);margin:1px 0 5px}
.tl .card{margin:0}
.decision .opt{display:inline-flex;gap:6px;align-items:baseline;text-align:left;background:var(--panel2);border:1px solid var(--line);color:var(--tx);border-radius:9px;padding:6px 10px;font:inherit;font-size:13px;cursor:pointer;margin:3px 6px 3px 0;line-height:1.5}
.decision .opt:hover{border-color:var(--blue)}
.decision .opt.on{border-color:var(--good);box-shadow:0 0 0 1px var(--good) inset;background:color-mix(in srgb,var(--good) 12%,var(--panel2))}
.decision .opt b{color:var(--blue);flex:0 0 auto}
.decision .opt.on b{color:var(--good)}
.decision .opt .rec{font-size:11px;color:var(--warn);border:1px solid var(--warn);border-radius:999px;padding:0 6px;flex:0 0 auto}
.verdict{position:sticky;bottom:0;z-index:30;background:var(--panel);border:1px solid var(--line);border-top:3px solid var(--good);border-radius:12px 12px 0 0;padding:10px 13px;margin-top:16px;box-shadow:0 -6px 20px rgba(0,0,0,.25)}
.verdict .vrow{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.verdict .vtext{flex:1 1 260px;font-family:Consolas,"Cascadia Mono","Courier New",monospace;font-size:13px;background:var(--code);border-radius:6px;padding:5px 8px;min-height:30px;color:var(--acc);word-break:break-all}
.btn{background:var(--panel2);border:1px solid var(--line);color:var(--tx);border-radius:8px;padding:5px 11px;font:inherit;font-size:12.5px;cursor:pointer}
.btn:hover{border-color:var(--blue)}
.btn.primary{border-color:var(--good);color:var(--good)}
.foot{color:var(--dim);font-size:12px;margin-top:30px;border-top:1px solid var(--line);padding-top:14px}
.tex{image-rendering:pixelated;background:
  linear-gradient(45deg,#3a3632 25%,transparent 25%,transparent 75%,#3a3632 75%),
  linear-gradient(45deg,#3a3632 25%,#2c2926 25%,#2c2926 75%,#3a3632 75%);
  background-size:12px 12px;background-position:0 0,6px 6px;border:1px solid var(--line);border-radius:6px}
.texrow{display:flex;flex-wrap:wrap;gap:14px;align-items:flex-end;margin:10px 0}
.texitem{text-align:center;font-size:12px;color:var(--dim);max-width:150px}
.texitem b{display:block;color:var(--tx);font-size:12.5px}
.hl{color:var(--acc);font-weight:600}
@media(max-width:700px){
  h1{font-size:20px}
  h2{font-size:17px}
  .wrap{padding:0 12px 64px}
  .tile .v{font-size:20px}
  table{font-size:12px}
}
@media print{
  nav.toc,.toggle,.verdict{display:none!important}
  body{background:#fff;color:#000}
  .card,.panel,.tbl-wrap{box-shadow:none;break-inside:avoid}
}
"""

JS = r"""
(function(){
  var root=document.documentElement;
  try{var t=localStorage.getItem('uo.preview.theme');if(t)root.dataset.theme=t;}catch(e){}
  var tg=document.getElementById('themeToggle');
  if(tg){tg.addEventListener('click',function(){
    var n=(root.dataset.theme==='light')?'dark':'light';
    root.dataset.theme=n;
    try{localStorage.setItem('uo.preview.theme',n);}catch(e){}
  });}
  var KEY='uo.preview.decisions.20261228_wonder_v2';
  var state={};
  try{state=JSON.parse(localStorage.getItem(KEY)||'{}')||{};}catch(e){state={};}
  function render(){
    var parts=[];
    Object.keys(state).sort(function(a,b){return parseInt(a.slice(1),10)-parseInt(b.slice(1),10);})
      .forEach(function(q){parts.push(q+'='+state[q]);});
    var txt=parts.join('、');
    var el=document.getElementById('vtext');
    if(el){el.textContent=txt||'（还没选；点上面的选项，或直接回：Q1=A、Q2=A）';}
    document.querySelectorAll('.opt').forEach(function(b){
      var on=state[b.getAttribute('data-q')]===b.getAttribute('data-v');
      b.classList.toggle('on',on);
      b.setAttribute('aria-pressed',on?'true':'false');
    });
    try{localStorage.setItem(KEY,JSON.stringify(state));}catch(e){}
  }
  document.querySelectorAll('.opt').forEach(function(b){
    b.addEventListener('click',function(){
      var q=b.getAttribute('data-q'),v=b.getAttribute('data-v');
      if(state[q]===v){delete state[q];}else{state[q]=v;}
      render();
    });
  });
  var cp=document.getElementById('vcopy');
  if(cp){cp.addEventListener('click',function(){
    var el=document.getElementById('vtext');var s=el?el.textContent:'';
    if(!s||s.indexOf('还没选')>=0){return;}
    try{
      if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(s);}
      else{var ta=document.createElement('textarea');ta.value=s;document.body.appendChild(ta);ta.select();document.execCommand('copy');document.body.removeChild(ta);}
      cp.textContent='已复制';setTimeout(function(){cp.textContent='复制答案';},1200);
    }catch(e){}
  });}
  var cl=document.getElementById('vclear');
  if(cl){cl.addEventListener('click',function(){state={};render();});}
  render();
})();
"""


# ═══════════════════════════════════════════════════════════════════════════
# 6 · HTML 分节
# ═══════════════════════════════════════════════════════════════════════════
def build_header():
    ln = live_note()
    return f"""
<header><div class="wrap">
  <div class="topline">
    <div>
      <h1>机械动力：工法 · 终局材料线（人工基岩 / 基岩合金）+ 奇观群 · 设计方案（修订第 2 版）</h1>
      <p class="sub">用户四点修订：重做基岩合金链 · 人工下界之星 + 仿生龙息 · 具体稀土产物 · 命名统一为「虚空蒸馏塔 / 凝相 / 虚空相」· 只读设计预览（未改 <code>src/</code> / <code>工具/</code> / <code>memory/</code>；未构建；未进游戏）</p>
    </div>
    <button id="themeToggle" class="toggle" type="button">切换明暗</button>
  </div>
  <div class="badges">
    <span class="badge">快照 <b>读盘于 {esc(_tree_mtime)}</b>（另一实装 agent 仍在改盘）</span>
    <span class="badge">盘上：配方 <b>{ln['recipes']}</b> · 研究树 <b>{ln['nodes']} 节点 / {ln['gates']} 门禁 / {ln['edges']} 边</b> · known_machines <b>{ln['machines']}</b></span>
    <span class="badge ok">本版：新增 <b>6 物品 · 5 流体 · 6 节点 · 6 机器 · 34 配方 + 6 中控台 · 删 2</b></span>
    <span class="badge warn">基线 {ln['nodes']} 节点 / {ln['gates']} 门禁 → 投影 <b>{PROJECTED_NODES} 节点 / {PROJECTED_GATES} 门禁 / {PROJECTED_EDGES} 边 / {PROJECTED_RECIPES} 配方</b></span>
    <span class="badge warn">稀土前端链：{esc(RE_FRONT_STATE)}</span>
  </div>
</div></header>
"""


def build_s0():
    by, items, total_batch_fe = plan_numbers()
    per_ingot_fe = total_batch_fe / 2
    return f"""
<h2 id="s0">一、顶部结论（直白版）</h2>
<div class="panel">
  <p style="font-size:14px;color:var(--tx)">
  <b>终局 = 一条重做的材料链（凝相骨架 + 虚空相馏分）+ 一个 6 台机器的奇观群（每台都在必经链上）。</b>
  凝相骨架 = 碳化钨 + 碳-碳 + 铱 + <b>稀土晶粒细化剂</b>（氧化镧 + 氧化铈）→ 硬质相复合粉 → 超固态物质聚合场（+ 钴粘结相 + 液态下界合金 + 氩）→ 人工基岩；
  虚空相 = <b>人工下界之星</b>（掺钕激光玻璃棒 + 钨腔体 + 氢/氩，分子重组仪）→ 虚空蒸馏塔 → 虚空星馏分；<b>仿生龙息</b>（稀土荧光粉 + 萤石粉 + 硫粉 + 蒸汽，化学池）→ 虚空蒸馏塔 → 虚空息馏分；
  基岩合金熔铸炉 → 基岩合金锭；空间压缩工厂 → 基岩合金块；基岩合金锻造台 → 9 件装备。
  <b>原版下界之星 / 龙息不再是主原料，只留 1/4 低效应急路线。</b>
  </p>
</div>
<div class="tiles">
  <div class="tile"><div class="k">凝相 : 虚空相（每 2 锭）</div><div class="v">8 : 2 <small>份</small></div><div class="n">凝相 8 份（WC 2 / C-C 2 / 铱 1 / 钴 1 / 液态下界合金 1000 mB=2）: 虚空 2 份（星馏分 500 / 息馏分 500 mB）</div></div>
  <div class="tile"><div class="k">每锭 FE 当量</div><div class="v">{per_ingot_fe/10000:.1f}<small> 万 FE</small></div><div class="n">比旧版（≈27.3 万）+{per_ingot_fe/10000-27.3:.1f} 万；含造星 6 万 / 激光棒 / 稀土 / 钴等</div></div>
  <div class="tile"><div class="k">单线节拍</div><div class="v">25 <small>s / 锭</small></div><div class="n">聚合 30 s/2 锭 + 熔铸 20 s/2 锭（2.4 锭/分）</div></div>
  <div class="tile"><div class="k">全套终端需求</div><div class="v">72 <small>锭</small></div><div class="n">装备 35 + 量子核心 2 块 18 + 护盾模块 2 块 18 + 复合体 1；需人工星 9 颗</div></div>
  <div class="tile"><div class="k">工业链（新）</div><div class="v">2 <small>条</small></div><div class="n">人工下界之星 2 步 · 仿生龙息 2 步 → 虚空蒸馏塔分馏</div></div>
  <div class="tile"><div class="k">研究节点</div><div class="v">+6 <small>P4 r6</small></div><div class="n">6×16 卡 / 24,000 FE / 150 s；前置 tier_1um</div></div>
</div>
<div class="callout good">
  <div class="t">本版已按用户意见改完的 4 点</div>
  <ol>
    <li><b>基岩合金链重做</b>：不再照搬旧 80/20 四料；新增 钴粘结相 + 硬质相复合粉预烧 + 氧化镧/氧化铈→稀土晶粒细化剂 + 精确 8:2 份数（旧：碳化钨/碳-碳/铱/液态下界合金 4 料压成，没有粘结相、没有稀土细分、依赖原版掉落）。</li>
    <li><b>人工下界之星 + 仿生龙息</b>：两条可自动化工序（激光玻璃棒→分子重组仪造星；荧光粉+萤石+硫+蒸汽→仿生龙息），原版 BOSS 掉落降为 1/4 应急。</li>
    <li><b>稀土具体化</b>：全部改用具体产物 — 氧化镧 + 氧化铈 → 稀土晶粒细化剂；氧化钕 → 掺钕激光玻璃棒；稀土荧光粉 → 仿生龙息；不再出现 <code>rare_earth_concentrate</code>。稀土前端链由另一实装 agent 同步重做（{esc(RE_FRONT_STATE)}）。</li>
    <li><b>命名</b>：旧「魔幻相萃取塔」→ <b>虚空蒸馏塔</b>（Void Distillation Tower，<code>void_distillation_tower</code>）；术语 物理相→<b>凝相</b>、魔幻相→<b>虚空相</b>；流体同步改名（虚空星馏分 / 虚空息馏分 / 虚空釜残）；候选名表保留在 §四。</li>
  </ol>
</div>
<div class="callout warn">
  <div class="t">直白说清楚的代价</div>
  <ul>
    <li><b>不是零改动</b>：<code>GasMachineBlockEntity</code> 现不支持 <code>fluidOutputs</code>、只有 1 只进液罐（<code>INPUT_FLUID_TANKS = 1</code>）、4 物品进槽 / 4 出槽 —— 熔铸炉、虚空蒸馏塔、分子重组仪的「出液 / 双进液」必须补 Java（§八）。</li>
    <li><b>装备是 9 件不是 10 件</b>（4 甲 + 5 工具；+锭 +块 = 11 件）；盘上这 9 件<b>目前 0 配方</b>，本方案由基岩合金锻造台补上。</li>
    <li><b>占位 <code>fab_chem_bedrock_alloy</code> 现归 <code>chemical_engineering</code>（P1 化学池 10 秒搓终局锭）</b>；本方案删除它、换成 <code>bedrock_foundry</code> 的机器配方（P4 节点）。</li>
    <li><b>稀土前端链（同步中）</b>：{esc(RE_FRONT_STATE)}。本方案只引用 P507 下游的 <code>lanthanum_oxide / cerium_oxide / neodymium_oxide / rare_earth_phosphor</code>，前端中间物改名不影响终局侧（若新前端改了下游 id，按新 id 同步即可）。</li>
    <li><b>旧预览美术不满足 v5</b>：3 只旧流体 8~9 色 / <code>liquid_nether_star</code> 亮部 255（超 ≤238）且 flow 占位；钨/铱晶粒是伪随机撒点 → 要重画（§七）。</li>
  </ul>
</div>
"""


def build_s1():
    # 盘上缺口实时核实
    cc_consumers = []
    for rid, d in recipes.items():
        if rid == "fab_chem_carbon_carbon":
            continue
        if "unit_operations:carbon_carbon" in json.dumps({k: v for k, v in d.items() if k != "_id"}, ensure_ascii=False):
            cc_consumers.append(rid)
    ir_prod = []
    for rid, d in recipes.items():
        out_txt = json.dumps({k: d.get(k) for k in ("outputs", "results", "result", "item_outputs") if k in d}, ensure_ascii=False)
        if "iridium_ingot" in out_txt:
            ir_prod.append(rid)
    equip = ["bedrock_alloy_helmet", "bedrock_alloy_chestplate", "bedrock_alloy_leggings",
             "bedrock_alloy_boots", "bedrock_alloy_sword", "bedrock_alloy_pickaxe",
             "bedrock_alloy_axe", "bedrock_alloy_shovel", "bedrock_alloy_hoe"]
    equip_hits = []
    for e in equip:
        for rid, d in recipes.items():
            if e in json.dumps({k: v for k, v in d.items() if k != "_id"}, ensure_ascii=False):
                equip_hits.append((e, rid))
    ph_owner = owner_of_recipe("fab_chem_bedrock_alloy") or "（无门禁）"
    blk_owner = owner_of_recipe("fab_craft_bedrock_alloy_block") or "（无门禁）"
    comp_owner = owner_of_recipe("bedrock_gold_composite") or "（无门禁）"
    qc_owner = owner_of_recipe("fab_craft_quantum_control_core") or "（无门禁）"
    sh_owner = owner_of_recipe("fab_craft_self_check_shield_module") or "（无门禁）"
    gap_rows = [
        [chip("占位", "bad"), "<code>fab_chem_bedrock_alloy</code>（化学池：远古残骸 + 下界合金锭 + 钻石 + 黑曜石 → 基岩合金锭）",
         f"归属 <b>{esc(ph_owner)}</b>（{esc(BY_ID.get(ph_owner, {}).get('stage', '?'))} 早期）；旧 80/20 的物理/魔幻相全无来源",
         "删除；改为 <code>bedrock_foundry</code> 的 <code>cast_bedrock_alloy</code>（P4 节点）"],
        [chip("旁路", "bad"), "<code>carbon_carbon</code>（L3 已做）", f"盘上消费者 <b>{len(cc_consumers)}</b> 个（0 消费者）",
         "接进 <code>sinter_hard_phase_blend</code>（每炉次 2 个）+ 护腿锻造（1 个）"],
        [chip("瓶颈", "warn"), "<code>iridium_ingot</code>",
         f"产出配方：<b>{esc('、'.join(ir_prod) or '无')}</b>（2% 概率，期望 50 份精矿/铱）；唯一消费者 <code>bedrock_gold_composite</code>",
         "新增 <code>metal_iridium_reduce</code>（真空电弧炉：贵金属精矿×2 + H₂ 2000 → 铱锭×1）"],
        [chip("缺", "bad"), "5 只流体（液态下界合金 / 仿生龙息 / 虚空星馏分 / 虚空息馏分 / 虚空釜残）",
         f"<code>ModFluids</code> 注册表里 <b>0</b> 个；只有 <code>预览/材料/</code> 的 3 只旧流体 16px 稿（色数/亮部/flow 不合 v5）",
         "注册 5 只流体（+ 5 桶 + blockstate/模型/贴图）；按新名重画"],
        [chip("缺", "bad"), "6 件新物品（碳化钨 / 稀土晶粒细化剂 / 硬质相复合粉 / 人工基岩 / 掺钕激光玻璃棒 / 人工下界之星）",
         "物品注册表（<code>models/item</code>）里 <b>0</b> 个；只有碳化钨 / 人工基岩 2 张旧预览稿", "注册 6 个物品 + 贴图/模型/lang；4 件新物品需新画 16px"],
        [chip("缺配方", "bad"), f"基岩合金装备（实际 {len(equip)} 件：4 甲 + 5 工具）", f"盘上任何配方引用到它们的：<b>{len(equip_hits)}</b> 处 → 这 9 件现在没有配方",
         "新增 9 条 <code>bedrock_forge</code> 机器配方（护甲 + 能力原料：碳化钨/铱/碳-碳/人工基岩）"],
        [chip("门禁", "warn"), "<code>fab_craft_bedrock_alloy_block</code> / <code>bedrock_gold_composite</code>",
         f"归 <b>{esc(blk_owner)}</b> / <b>{esc(comp_owner)}</b>（现在完全不设门禁）",
         "块 → 删（改 <code>spatial_compressor</code> 的 9→1，Q8=A）；复合体 → 归 <code>bedrock_forge</code> 节点"],
        [chip("门禁", "warn"), "<code>fab_craft_quantum_control_core</code> / <code>fab_craft_self_check_shield_module</code>",
         f"门禁 = <b>{esc(qc_owner)}</b> / <b>{esc(sh_owner)}</b>（工作台 3×3）",
         "保留工作台配方，只把门禁改归 <code>bedrock_forge</code>"],
        [chip("缺", "bad"), "三台奇观：超固态物质聚合场 / 分子重组仪 / 空间压缩工厂", "盘上 <b>0</b> 命中",
         "按本方案做成 6 台（保留原名 3 台 + 新增 基岩合金熔铸炉 / 虚空蒸馏塔 / 基岩合金锻造台）"],
        [chip("实时", "ok" if RE_FRONT_OK else "warn"), "稀土前端链（原 <code>rare_earth_concentrate</code> 黑盒）",
         esc(RE_FRONT_STATE),
         "本方案不引用黑盒：只用 P507 下游 <code>lanthanum_oxide</code> / <code>cerium_oxide</code> / <code>neodymium_oxide</code> / <code>rare_earth_phosphor</code>"],
    ]
    why_rows = [
        ["原料来源", "依赖原版 BOSS 掉落：下界之星（凋灵）、龙息（末地龙息瓶）", "人工下界之星（激光玻璃棒 + 钨腔体 + 氢/氩）+ 仿生龙息（稀土荧光粉 + 萤石 + 硫 + 蒸汽）；原版掉落只作 1/4 应急"],
        ["稀土", "笼统的「稀土精矿」当晶粒抑制剂", "氧化镧 + 氧化铈 → <b>稀土晶粒细化剂</b>（晶粒细化 / 烧结助剂）；氧化钕 → 掺钕激光玻璃棒（激光增益）；稀土荧光粉 → 仿生龙息（发光/光谱）；三条 P507 下游全接终局"],
        ["硬质相工序", "4 料一把塞进聚合场（一步成 人工基岩）", "碳化钨烧结 → 配 碳-碳/铱/细化剂 在真空烧结炉预烧成<b>硬质相复合粉</b> → 聚合场再 + <b>钴粘结相</b>（WC-Co 现实依据）+ 液态下界合金（熔渗）+ 氩 → 人工基岩"],
        ["比例", "80/20 是旧大纲的宣称，配方里没有可核对份数", "按每 2 锭炉次落成 <b>8 : 2 份</b>：凝相 WC 2 / C-C 2 / 铱 1 / 钴 1 / 液态下界合金 1000 mB(=2 份)；虚空相 星馏分 500 mB(1 份) / 息馏分 500 mB(1 份) → 精确 80:20"],
        ["魔幻相来源", "液态下界之星 / 龙息浓缩液只有名字，无工序；术语「魔幻相」", "两条工业链 + 多段<b>虚空蒸馏塔</b>（按沸程切馏分：塔顶星馏分 / 侧线息馏分 / 塔底釜残可回炼）；术语 凝相 / 虚空相"],
        ["奇观角色", "三台奇观是「终局展示」，分子重组仪/空间压缩工厂不在主链上", "6 台全在必经链上：聚合场→人工基岩；分子重组仪→人工下界之星（+点石成金/铱）；虚空蒸馏塔→星/息馏分；熔铸炉→液态下界合金 + 基岩合金锭；空间压缩工厂→基岩合金块；锻造台→9 件装备"],
        ["成本 / 节奏", "约 27.3 万 FE/锭；无稀土/钴/激光/造星成本", f"约 {plan_numbers()[2]/2/10000:.1f} 万 FE/锭；瓶颈仍在 聚合(15 s/锭)+熔铸(10 s/锭)，外加造星/稀土/有机链的并行工序"],
    ]
    return f"""
<h2 id="s1">二、为什么重做（旧链路 vs 修订版）</h2>
{flow([("碳化钨 + 碳-碳 + 铱 + 稀土晶粒细化剂", "new"), ("硬质相复合粉（真空烧结炉）", "new"), ("+钴 +液态下界合金 +氩 → 人工基岩（超固态聚合场）", "new"), ("+虚空星馏分 +虚空息馏分 → 基岩合金锭（熔铸炉）", "new"), ("基岩合金块（空间压缩工厂）/ 9 件装备（锻造台）", "new")])}
{flow([("氧化钕 + 熔融石英", "chg"), ("掺钕激光玻璃棒（直拉单晶炉）", "new"), ("+钨锭 +H₂ +Ar → 人工下界之星（分子重组仪）", "new"), ("虚空蒸馏塔 → 虚空星馏分 + 釜残", "new")])}
{flow([("稀土荧光粉 + 萤石粉 + 硫粉 + 蒸汽", "chg"), ("仿生龙息（化学池）", "new"), ("虚空蒸馏塔 → 虚空息馏分 + 釜残", "new"), ("釜残 +蒸汽 → 回炼仿生龙息 25%", "dim")])}
{tbl(["对比项", "旧链路（2026-10-03 大纲 + 上一版）", "修订版（本页）"], why_rows, cls="compact", minw=1150)}
<h3>盘上缺口核实（读盘实时；另一实装 agent 仍在改盘）</h3>
{tbl(["级别", "对象", "盘上现状", "本方案怎么接"], gap_rows, cls="compact", minw=1100)}
<div class="callout {'good' if RE_FRONT_OK else 'warn'}">
  <div class="t">稀土前端链（同步改造，不引用黑盒）：{esc(RE_FRONT_STATE)}</div>
  改造方向：去掉笼统的 <code>rare_earth_concentrate</code>，氟碳铈矿（焙烧 → 酸浸）与独居石（碱分解 → 酸溶）各自出具体中间物与副产（如 <code>rare_earth_leachate</code> + 氢氟酸 / 磷酸盐），再汇合到滤压 → 净化 → 硫酸盐 → P507 萃取下游。
  本方案<b>不引用 <code>rare_earth_concentrate</code></b>，只硬依赖 P507 下游的 4 个具体产物 id：<code>lanthanum_oxide</code>（氧化镧）、<code>cerium_oxide</code>（氧化铈）、<code>neodymium_oxide</code>（氧化钕）、<code>rare_earth_phosphor</code>（稀土荧光粉）。若新前端改了这些下游 id，按新 id 同步即可；上游中间物改名不影响终局侧。
</div>
"""


def build_s2():
    rows = recipe_rows()
    chain_tbl = tbl(
        ["配方 id / 名", "机器", "输入", "产出", "刻数", "总 FE / FE/t", "应力 SU", "热", "归属节点", "注"],
        rows, cls="compact", minw=1500)
    # 份数表
    ratio_rows = [
        ["凝相 · 硬质骨架（80%）", "碳化钨（硬质相）", "2", "1", "2 份", "WC 晶粒：硬度"],
        ["", "碳-碳复合材料", "2", "1", "2 份", "耐高温 + 韧性（防脆）"],
        ["", "铱（高密度相）", "1", "0.5", "1 份", "高密度 + 抗腐蚀"],
        ["", "钴（粘结相）", "1", "0.5", "1 份", "WC-Co 硬质合金的金属粘结相（现实依据）"],
        ["", "液态下界合金（熔渗）", "1000 mB", "500 mB", "2 份（500 mB=1 份）", "高温浸渍成基体"],
        ["", "稀土晶粒细化剂（痕量）", "1 份", "0.5 份", "痕量（不计份）", "La/Ce 复合氧化物：抑制 WC 晶粒长大 + 促烧结"],
        ["虚空相 · 虚空物（20%）", "虚空星馏分", "500 mB", "250 mB", "1 份", "人工下界之星 → 蒸馏塔塔顶轻馏分"],
        ["", "虚空息馏分（龙息浓缩液）", "500 mB", "250 mB", "1 份", "仿生龙息 → 蒸馏塔侧线中馏分（空间稳定）"],
    ]
    ratio_tbl = tbl(["相", "组成", "每炉次（2 锭）", "折每锭", "份数", "作用"], ratio_rows, cls="compact", minw=1000)
    return f"""
<h2 id="s2">三、重做后的终局链（配方总表）</h2>
<div class="panel">
  <h3>每 2 锭炉次的投料份数（凝相 8 份 : 虚空相 2 份 = 80:20）</h3>
  {ratio_tbl}
  <p class="small muted">按「1 件固相 = 1 份；500 mB 液相 = 1 份」折算：凝相 2+2+1+1+2=8 份，虚空相 1+1=2 份 → <b>80:20</b>，可逐项核对；稀土晶粒细化剂为痕量添加剂，不计入份数。</p>
</div>
<h3>全链配方表（新 / 改 / 既有节点新增；机器、刻数、FE、应力、热、归属节点）</h3>
{chain_tbl}
<div class="callout warn">
  <div class="t">占位 <code>fab_chem_bedrock_alloy</code> 怎么换</div>
  删除 <code>fab_chem_bedrock_alloy.json</code>（现属 <code>chemical_engineering</code>，P1 化学池 10 秒搓终局锭）→ 新增 <code>cast_bedrock_alloy.json</code>（<code>type: unit_operations:machine_recipe</code>，<code>machine: bedrock_foundry</code>，归 P4 节点 <code>bedrock_foundry</code>）。<code>SelfTest</code> 第 F7 组对 <code>fab_chem_bedrock_alloy</code> 的断言同步改到 <code>cast_bedrock_alloy</code>。
</div>
<h3>下游怎么接上（锭 → 块 / 装备 / 核心）</h3>
{tbl(["下游产物", "盘上现状", "本方案"], [
    ["<code>bedrock_alloy_block</code>", f"<code>fab_craft_bedrock_alloy_block</code>（3×3 锭）· 归属 <b>{esc(owner_of_recipe('fab_craft_bedrock_alloy_block') or '无门禁')}</b>",
     "删除 3×3 手搓；改由 <code>spatial_compressor</code> 的 <code>spatial_compress_bedrock_alloy_block</code>（9 锭 + 虚空息馏分 100 mB，100 刻 / 36,000 FE）"],
    ["9 件装备（4 甲 + 5 工具）", "盘上 <b>0 条配方</b>", "新增 9 条 <code>bedrock_forge</code> 机器配方；护甲加能力原料（碳化钨 / 铱 / 碳-碳 / 人工基岩）"],
    ["<code>quantum_control_core</code>", f"<code>fab_craft_quantum_control_core</code>（工作台 3×3：钻石×2 + 1μm 芯片 + 基岩合金块×2 + 1μm 控制模块 + 金块×2 + 红石块）· 归属 <b>{esc(owner_of_recipe('fab_craft_quantum_control_core') or '无门禁')}</b>",
     "配方保留；门禁改归 <code>bedrock_forge</code>（原 <code>tier_1um</code> 会在基岩合金链之前解锁）"],
    ["<code>self_check_shield_module</code>", f"<code>fab_craft_self_check_shield_module</code>（工作台 3×3：钻石 + 基岩合金块×2 + 控制电路板 + 1μm 芯片）· 归属 <b>{esc(owner_of_recipe('fab_craft_self_check_shield_module') or '无门禁')}</b>",
     "配方保留；门禁改归 <code>bedrock_forge</code>"],
    ["<code>bedrock_gold_composite</code>", f"<code>bedrock_gold_composite</code>（Create 机械合成：锭 + 金块 + 钕铁硼磁体 + 铂/钯/铑/铱/镍基高温合金）· 归属 <b>{esc(owner_of_recipe('bedrock_gold_composite') or '无门禁')}</b>",
     "配方保留；新增门禁 → <code>bedrock_forge</code>"],
], cls="compact", minw=1100)}
"""


def build_s3():
    """三条工业支线：人工下界之星 / 仿生龙息 / 具体稀土。"""
    star_rows = [
        ["1", "氧化钕 ×1 + 熔融石英 ×2", "<code>crystal_puller</code>（直拉单晶炉，process_station: crystal）", "掺钕激光玻璃棒 ×1", "400 刻 / 25,600 FE / 8 SU"],
        ["2", "掺钕激光玻璃棒 ×1 + 钨锭 ×2 + 氢 2000 mB + 氩 1000 mB", "<code>molecular_reassembler</code>（分子重组仪）", "人工下界之星 ×1", "600 刻 / 480,000 FE / 128 SU / 高温（800 FE/t）"],
        ["3", "人工下界之星 ×1", "<code>void_distillation_tower</code>（虚空蒸馏塔）", "虚空星馏分 2000 mB + 虚空釜残 250 mB", "300 刻 / 48,000 FE / 48 SU / 高温"],
        ["应急", "原版下界之星 ×1（凋灵）", "<code>void_distillation_tower</code>", "虚空星馏分 500 mB + 虚空釜残 50 mB（1/4）", "同 3（效率只有 1/4）"],
    ]
    breath_rows = [
        ["1", "稀土荧光粉 ×1 + 萤石粉 ×2 + 硫粉 ×1 + 蒸汽 1000 mB", "<code>chemistry_pool</code>（化学池）", "仿生龙息 4000 mB", "200 刻 / 8,000 FE / 加热（40 FE/t）"],
        ["2", "仿生龙息 2000 mB", "<code>void_distillation_tower</code>（虚空蒸馏塔）", "虚空息馏分 1000 mB + 虚空釜残 1000 mB", "100 刻 / 16,000 FE / 32 SU / 加热"],
        ["3", "虚空釜残 1000 mB + 蒸汽 1000 mB", "<code>chemistry_pool</code>", "仿生龙息 500 mB（25% 回收）", "100 刻 / 2,000 FE / 加热"],
        ["应急", "原版龙息（瓶）×1（末地龙）", "<code>void_distillation_tower</code>", "虚空息馏分 250 mB + 虚空釜残 100 mB + 玻璃瓶 ×1", "同 2（效率只有 1/4）"],
    ]
    re_rows = [
        ["<code>lanthanum_oxide</code> 氧化镧", "P507 反萃（<code>re_extract_strip</code>，20%）", "化学池：氧化镧×1 + 氧化铈×1 → <b>稀土晶粒细化剂</b>×8", "晶粒细化 / 烧结助剂 → 人工基岩（每 2 锭 1 份）"],
        ["<code>cerium_oxide</code> 氧化铈", "P507 反萃（<code>re_extract_strip</code>，50%）", "同上（+ 既有抛光液用途）", "晶粒细化剂组分之一（Ce 稳定剂）"],
        ["<code>neodymium_oxide</code> 氧化钕", "P507 反萃（<code>re_extract_strip</code>，30%）", "直拉单晶炉：氧化钕×1 + 熔融石英×2 → <b>掺钕激光玻璃棒</b>×1", "激光增益介质（Nd:glass）→ 人工下界之星（每颗 1 棒）"],
        ["<code>rare_earth_phosphor</code> 稀土荧光粉", "P507 磷路径反萃（<code>re_extract_strip_phosphor</code>，100%）", "化学池：荧光粉×1 + 萤石粉×2 + 硫粉×1 + 蒸汽 1000 → <b>仿生龙息</b> 4000 mB", "发光 / 光谱转换 + 蓝粉双色雾 → 仿生龙息（每 2 锭 0.25 个；全套 72 锭 9 个）"],
    ]
    return f"""
<h2 id="s3">四、三条工业支线（人工下界之星 / 仿生龙息 / 具体稀土）</h2>
<div class="grid">
  <div class="card accent-blue">
    <div class="card-head"><h3>支线 A · 人工下界之星</h3>{chip("可自动化", "ok")}{chip("原版掉落 = 1/4 应急", "warn")}</div>
    <p class="small">掺钕激光玻璃棒（Nd:glass 增益介质，直拉单晶炉） + 钨锭（高密度激光腔 / 屏蔽） + 氢（燃料） + 氩（约束/保护）→ 分子重组仪激光约束点火 → 人工下界之星；进虚空蒸馏塔分出星馏分。</p>
    {tbl(["步", "输入", "机器", "产出", "参数"], star_rows, cls="compact", minw=820)}
    <p class="small muted">一整颗人工下界之星 → 2000 mB 星馏分 → 可熔铸 8 锭基岩合金（每 2 锭用 500 mB）。全套 72 锭的造星口径 = 9 颗人工星 = 9 根激光棒 = 9 个氧化钕 + 18 个熔融石英（18 石英块）+ 18 钨锭 + H₂ 18,000 + Ar 9,000（另聚合场每 2 锭用 Ar 1000）。</p>
  </div>
  <div class="card accent-purple">
    <div class="card-head"><h3>支线 B · 仿生龙息</h3>{chip("可自动化", "ok")}{chip("流体 · 非气体物种", "blue")}</div>
    <p class="small">稀土荧光粉（发光/光谱）+ 萤石粉（氟，腐蚀性）+ 硫粉（蓝粉双色）+ 蒸汽载体 → 化学池配成仿生龙息；虚空蒸馏塔 2:1 精制出虚空息馏分（= 旧「龙息浓缩液」），塔底釜残可回炼。</p>
    {tbl(["步", "输入", "机器", "产出", "参数"], breath_rows, cls="compact", minw=820)}
    <p class="small muted">每 2 锭基岩合金需 500 mB 息馏分 ← 1000 mB 仿生龙息 ← 0.25 份配方（荧光粉 0.25 + 萤石粉 0.5 + 硫粉 0.25 + 蒸汽 250 mB）。全套 72 锭 = 9 荧光粉 + 18 萤石粉 + 9 硫粉。</p>
  </div>
  <div class="card accent-teal">
    <div class="card-head"><h3>支线 C · 具体稀土（不再用「稀土精矿」）</h3>{chip("新前端已落盘" if RE_FRONT_OK else "稀土前端同步中", "ok" if RE_FRONT_OK else "warn")}</div>
    <p class="small">终局链只吃 P507 下游的 4 个具体产物，每种的用途不同：</p>
    {tbl(["稀土产物", "来源（P507 下游）", "终局用途", "作用"], re_rows, cls="compact", minw=760)}
    <p class="small muted">注：稀土前端（氟碳铈矿焙烧/酸浸 或 独居石碱分解/酸溶 → rare_earth_leachate → 滤压/净化 → 硫酸盐 → P507）当前状态：{esc(RE_FRONT_STATE)}。终局侧只依赖上面 4 个下游 id。全套 72 锭需：La₂O₃ 4.5、CeO₂ 4.5、Nd₂O₃ 9、稀土荧光粉 9。</p>
  </div>
</div>
"""


def build_s4():
    """虚空蒸馏塔：分馏专项 + 候选名/术语表。"""
    frac_rows = [
        ["<b>人工下界之星</b> ×1（固相进料：塔内熔融 - 汽化）", "塔顶轻馏分：<b>虚空星馏分</b> 2000 mB（冷凝段 150 °C）",
         "塔底：<b>虚空釜残</b> 250 mB（釜温 260 °C）", "高温 · 300 刻（15 s）· 48,000 FE（160 FE/t）· 48 SU"],
        ["<b>仿生龙息</b> 2000 mB（液相进料）", "侧线中馏分：<b>虚空息馏分</b> 1000 mB（侧线 180 °C）",
         "塔底：<b>虚空釜残</b> 1000 mB（釜温 240 °C）", "加热 · 100 刻（5 s）· 16,000 FE（160 FE/t）· 32 SU"],
        ["（应急）原版下界之星 ×1", "虚空星馏分 500 mB", "虚空釜残 50 mB", "同第 1 行（产率 1/4）"],
        ["（应急）原版龙息（瓶）×1", "虚空息馏分 250 mB + 玻璃瓶 ×1", "虚空釜残 100 mB", "同第 2 行（产率 1/4）"],
        ["<b>釜残回炼</b>（化学池，非塔内）：虚空釜残 1000 mB + 蒸汽 1000 mB", "→ 仿生龙息 500 mB（返回进料，回收 25%）", "—", "加热 · 100 刻 · 2,000 FE（20 FE/t）"],
    ]
    cand_rows = []
    for zh_, en_, mid_, node_, why, chosen in TOWER_CANDIDATES:
        cand_rows.append([
            f'<b>{esc(zh_)}</b>' + (' ' + chip('已拍板默认', 'ok') if chosen else ''),
            esc(en_), f'<code>{esc(mid_)}</code>', f'<code>{esc(node_)}</code>', f'<span class="small">{esc(why)}</span>'])
    term_rows = []
    for name, why, chosen in TERM_CANDIDATES:
        term_rows.append([f'<b>{esc(name)}</b>' + (' ' + chip('推荐默认', 'ok') if chosen else ''), esc(why)])
    return f"""
<h2 id="s4">五、虚空蒸馏塔（原「魔幻相萃取塔」）—— 真的分馏 + 命名</h2>
<div class="panel">
  <h3>功能口径：多段蒸馏塔（塔板 + 回流 + 侧线采出 + 塔底釜残）</h3>
  {tbl(["进料", "馏分（塔顶 / 侧线）", "塔底釜残", "温度段（游戏内表示：热档 / FE / 刻数 / 应力）"], frac_rows, cls="compact", minw=1050)}
  <p class="small muted">命名说明：<b>虚空蒸馏塔</b>（已拍板）—— 炼化行业里多馏分裂解常叫「常压蒸馏塔 / 减压蒸馏塔」（如原油常压蒸馏塔一次切出汽油 / 煤油 / 柴油 / 渣油），因此「蒸馏塔」对多馏分塔是规范叫法；「精馏塔」更强调带回流的高纯度精密分离，「分馏塔」更强调按沸程切馏分。三者都能说得通，本页按拍板用 <b>虚空蒸馏塔 / Void Distillation Tower / <code>void_distillation_tower</code></b>，节点 <code>void_distillation</code>。</p>
</div>
<div class="grid">
  <div class="card accent-blue"><div class="card-head"><h3>蒸馏塔候选名（保留参考）</h3></div>
    {tbl(["中文名", "英文名", "机器 id", "节点 id", "理由 / 备注"], cand_rows, cls="compact", minw=900)}
  </div>
  <div class="card accent-purple"><div class="card-head"><h3>术语对照（全套统一「虚空」）</h3></div>
    {tbl(["术语对（旧：物理相 / 魔幻相）", "说明"], term_rows, cls="compact", minw=600)}
    <p class="small muted">全套对应：机器「虚空蒸馏塔」· 节点 <code>void_distillation</code> · 流体 <code>void_star_distillate</code>（虚空星馏分）/ <code>void_breath_distillate</code>（虚空息馏分）/ <code>void_residue</code>（虚空釜残）· 进料 <code>bionic_dragon_breath</code>（仿生龙息）· 物品 <code>artificial_nether_star</code>（人工下界之星）· 手册 / JEI 文案统一用「虚空相 / 虚空物 / 虚空蒸馏塔」。</p>
  </div>
</div>
"""


def build_s5():
    by_id = {r["id"]: r for r in RECIPES}
    ov = []
    for m in MACHINES:
        rec_rows = []
        for rid in m["recipes"] + m.get("extra_recipes", []):
            r = by_id[rid]
            ins = " · ".join(fmt_entry(k, i, n) for k, i, n in r.get("ins", []) + r.get("fins", []) + r.get("gins", []))
            outs = " · ".join(fmt_entry(k, i, n) for k, i, n in r.get("outs", []))
            rec_rows.append([
                f'<code>{esc(rid)}</code>' + ('<br><span class="chip blue">化学池</span>' if r["kind"] != "machine" else '') +
                f'<br><span class="small muted">{esc(r["title"])}</span>',
                f"{ins} → {outs}",
                f'{r["ticks"]} 刻<br><span class="muted small">{r["ticks"]/20:.0f} s</span>',
                f'{r["fe"]:,} FE<br><span class="muted small">{r["fe"]//r["ticks"]} FE/t</span>',
                f'{r["stress"]} SU', esc(r["heat"]),
            ])
        port_txt = " · ".join(f'<code>{r}</code> {esc(p)}' for r, p in m["ports"])
        spec_txt = "；".join(f'<code>v5s_{esc(pid)}</code> {esc(zh_)}' for pid, zh_ in m["specs"])
        rules_html = "<ul>" + "".join(f"<li>{esc(x)}</li>" for x in m["rules"]) + "</ul>"
        rec_tbl = tbl(["配方 id", "投料 → 产出", "刻数", "总 FE", "应力", "热"], rec_rows, cls="compact", minw=950)
        console_txt = " · ".join(f"<code>{esc(i)}</code> {esc(n)}" for i, n in m["console_items"])
        accent = "good" if "必需" in m["tier"] else ("teal" if "装配" in m["tier"] else "purple")
        ov.append(f"""
<div class="card accent-{accent}" id="m_{esc(m['mid'])}">
  <div class="card-head">
    <h3>{esc(m['zh'])} <span class="muted small">(<code>{esc(m['mid'])}</code> · {esc(m['en'])})</span></h3>
    {chip(m['tier'], 'ok' if accent == 'good' else ('teal' if accent == 'teal' else 'purple'))}
    {chip(m['size_txt'], 'blue')}
    {chip('节点 ' + m['node'], 'warn')}
  </div>
  <p class="small">{esc(m['role'])}</p>
  {flow([(m['short'], 'new')])}
  <dl class="kv">
    <dt>尺寸 / 形态</dt><dd>{esc(m['size_txt'])}；{esc(m['finishes'])}</dd>
    <dt>端口</dt><dd>{port_txt}</dd>
    <dt>专属件（v5s_*）</dt><dd>{spec_txt}</dd>
    <dt>运行规则</dt><dd>{rules_html}</dd>
    <dt>研究节点</dt><dd><code>{esc(m['node'])}</code>（P4 · r6 · branch metal）· 蓝图 <code>{esc(m['blueprint'])}</code></dd>
    <dt>中控台配方</dt><dd><code>{esc(m['console'])}</code>（mechanical_crafting，SCS/PHP/MAM）：{console_txt}</dd>
    <dt>贵在哪</dt><dd class="small">{esc(m['cost_note'])}</dd>
  </dl>
  <h4>配方</h4>
  {rec_tbl}
</div>""")
    tri_rows = [
        ["<b>超固态物质聚合场</b>（原大纲：人工基岩合成器）", "保留原名与定位；原料改为 硬质相复合粉 + 钴 + 液态下界合金 + 氩",
         "<b>必需生产</b>；5×5×5；P4 r6 节点 <code>super_solid_aggregation</code>"],
        ["<b>分子重组仪</b>（原大纲：点石成金）", "升级为「人工下界之星合成 + 点石成金 + 铱兜底」；成为必经设备（Q3=A）",
         "<b>必需生产 · 奇观</b>；5×5×5；P4 r6 节点 <code>molecular_reassembly</code>（前置 tier_1um + 直拉炉 + 稀土 Nd₂O₃）"],
        ["<b>空间压缩工厂</b>（原大纲：物流奇观）", "保留原名；改为 9→1 压块 / 解压（基岩合金块独占 + 金/铁块物流）",
         "<b>终局物流 · 奇观</b>；7×4×4；P4 r6 节点 <code>spatial_compressor</code>"],
        ["<b>虚空蒸馏塔</b>（新增，原拟名「魔幻相萃取塔」已弃）", "给 20% 虚空相一个分馏来源：人工星 → 星馏分；仿生龙息 → 息馏分；釜残可回炼；原版掉落 1/4 应急",
         "<b>必需生产 · 奇观</b>；5×6×5；P4 r6 节点 <code>void_distillation</code>"],
        ["<b>基岩合金熔铸炉</b>（新增）", "熔下界合金 + 浸渍熔铸（人工基岩 + 星馏分 + 息馏分 → 基岩合金锭）",
         "<b>必需生产</b>；7×4×4；P4 r6 节点 <code>bedrock_foundry</code>"],
        ["<b>基岩合金锻造台</b>（新增）", "9 件装备配方（能力←原料）+ 收回工作台总装件门禁",
         "<b>终局装配</b>；5×4×4；P4 r6 节点 <code>bedrock_forge</code>"],
    ]
    return f"""
<h2 id="s5">六、奇观群（6 台）—— 每台都在基岩合金必经链上</h2>
<div class="panel">
  <h3>原大纲三台 → 修订后 6 台</h3>
  {tbl(["原大纲 / 机器", "怎么重定位", "本方案（体量 · 端口 · 门禁 · 定位）"], tri_rows, cls="compact", minw=1050)}
  <p class="small muted">必需生产（4）：超固态物质聚合场 / 分子重组仪 / 虚空蒸馏塔 / 基岩合金熔铸炉；终局装配（1）：基岩合金锻造台；终局物流（1，Q8=A 时必需）：空间压缩工厂。任意一台缺失都会断链（Q8=B 时空间压缩工厂降为可选）。</p>
</div>
<div class="grid">{''.join(ov)}</div>
"""


def build_s6():
    by, items, total_batch_fe = plan_numbers()
    per_ingot = total_batch_fe / 2
    fe_rows = [[esc(k), f"{v:,.0f}", f"{t:.0f}"] for k, v, t in items]
    fe_rows.append(["<b>合计 / 2 锭</b>", f"<b>{total_batch_fe:,.0f}</b>", f"<b>{sum(x[2] for x in items):,.0f}</b>"])
    fe_rows.append(["<b>折每锭</b>", f"<b>{per_ingot:,.0f}</b>", f"<b>{sum(x[2] for x in items)/2:,.0f}</b>"])
    fe_tbl = tbl(["环节（每 2 锭炉次）", "FE", "刻数"], fe_rows, aligns=["", "num", "num"], cls="compact", minw=560)

    cap_rows = []
    for r in RECIPES:
        if r["machine"] in ("aggregation_field", "bedrock_foundry", "void_distillation_tower",
                            "bedrock_forge", "molecular_reassembler", "spatial_compressor",
                            "sintering_furnace", "vacuum_arc_furnace", "crystal_puller"):
            per_min = 60.0 / (r["ticks"] / 20.0)
            cap_rows.append([
                f'<code>{esc(r["id"])}</code>', f'<code>{esc(r["machine"])}</code>',
                f'{r["ticks"]/20:.1f} s', f'{per_min:.1f} /min',
                f'{r["fe"]:,}', f'{r["fe"]//r["ticks"]} FE/t', f'{r["stress"]} SU', esc(r["heat"]),
            ])
    cap_tbl = tbl(["配方", "机器", "单批耗时", "满速批/分", "总 FE", "FE/t", "应力", "热"], cap_rows, cls="compact", minw=850)

    need_rows = [
        ["装备 · 4 甲（头盔 5 / 胸甲 8 / 护腿 7 / 靴 4）", "24 锭", "+ 碳化钨 1 · 铱 1 · 碳-碳 1 · 人工基岩 1（能力原料）"],
        ["装备 · 5 工具（剑 2 / 镐 3 / 斧 3 / 锹 1 / 锄 2）", "11 锭", "—"],
        ["<code>quantum_control_core</code>", "18 锭（2 块）", "1μm 芯片 ×1 + 1μm 控制模块 ×1 + 钻石×2 + 金块×2 + 红石块×1"],
        ["<code>self_check_shield_module</code>", "18 锭（2 块）", "控制电路板 ×1 + 钻石×1 + 1μm 芯片 ×1"],
        ["<code>bedrock_gold_composite</code>", "1 锭", "金块 + 钕铁硼磁体 + 铂/钯/铑/铱/镍基高温合金"],
        ["小计（图鉴全 1）", "72 锭", "= 36 炉次；需人工下界之星 9 颗、稀土 La₂O₃ 4.5 / CeO₂ 4.5 / Nd₂O₃ 9 / 荧光粉 9；4 个块由空间压缩工厂压 4 次"],
    ]
    need_tbl = tbl(["最终产物", "基岩合金锭", "其它终端料"], need_rows, cls="compact", minw=760)

    raw_rows = [
        ["钨精矿 <code>tungsten_concentrate</code>", "1.5 个", "WC 1 个 + 造星钨锭 0.25 个（2 钨粉 → 1 钨锭；1 钨粉 ← 1 三氧化钨 ← 1 精矿）"],
        ["煤（电弧炉 4 煤 → 1 石墨粉）", "4 个", "石墨粉 1 个/锭（碳化钨 1:1）"],
        ["碳-碳复合材料 <code>carbon_carbon</code>", "1 个", "= 固化预浸料×2（有机链：煤焦油→沥青→纺丝→预氧化→碳化→预浸料→固化）"],
        ["铱锭 + 贵金属精矿", "0.5 铱 / 1 精矿", "每 2 锭 1 铱 = 2 精矿 + H₂ 2000 → 2 阳极泥 → 2 铜电解（= 10 铜锭/2 锭 = 5 铜锭/锭）+ 硫酸 500 + 氯气 500"],
        ["钴锭 <code>cobalt_ingot</code>", "0.5 个", "refined_cobalt 0.25 + 煤 0.25（浸出槽 + 熔铸炉）"],
        ["液态下界合金", "500 mB", "0.5 远古残骸（或碎片 / 下界合金锭按 1000/1000/5000 mB 换）"],
        ["氧化钕 / 熔融石英 / 钨锭（造星）", "Nd₂O₃ 0.125 / 石英块 0.25 / 钨锭 0.25", "每颗人工星 = 1 激光棒（Nd₂O₃ 1 + 熔融石英 2）+ 钨锭 2 + H₂ 2000 + Ar 1000；每 8 锭用 1 颗星"],
        ["稀土晶粒细化剂", "0.5 份", "每 2 锭 1 份 = 1/8 个细化剂配方 = 0.125 La₂O₃ + 0.125 Ce₂O₃"],
        ["稀土荧光粉 + 萤石粉 + 硫粉 + 蒸汽", "荧光粉 0.125 / 萤石粉 0.25 / 硫粉 0.125 / 蒸汽 125 mB", "仿生龙息：荧光粉 1 + 萤石粉 2 + 硫粉 1 + 蒸汽 1000 → 4000 mB；塔 2:1 → 息馏分"],
        ["氢气 / 氩气", "H₂ ≈ 4,750 mB / Ar ≈ 625 mB", "钨粉氢还原 + 铱还原 + 造星（H₂ 500 + Ar 250）+ 聚合 Ar 500"],
    ]
    raw_tbl = tbl(["上游原料（每锭当量）", "用量", "来源 / 换算"], raw_rows, cls="compact", minw=820)

    return f"""
<h2 id="s6">七、数值与平衡（修订版）</h2>
<div class="grid">
  <div class="card accent-blue"><div class="card-head"><h3>每锭 FE 当量拆分（新）</h3>{chip("≈ "+f"{per_ingot/10000:.1f} 万 FE/锭", "blue")}{chip("旧版 ≈ 27.3 万 → +"+f"{per_ingot/10000-27.3:.1f} 万", "warn")}</div>{fe_tbl}</div>
  <div class="card accent-blue"><div class="card-head"><h3>机器节拍 / 功耗 / 应力</h3>{chip("所有 fe/ticks ≤ 1000", "ok")}</div>{cap_tbl}</div>
</div>
<div class="callout warn">
  <div class="t">两条硬约束（已在方案里避开）</div>
  ① <code>GasMachineBalance.MAX_RECEIVE = 1024 FE/t</code>、<code>ENERGY_CAPACITY = 20,000 FE</code>：任何配方 <code>fe/ticks &gt; 1024</code> 都会永远缺电冻结 → 本方案最高是分子重组铱兜底 1000 FE/t（贴着上限）；造星 800 FE/t。② 机器只有 <b>4 个物品进槽 / 4 个出槽</b>（<code>INPUT_ITEM_SLOTS = 4</code>）：<code>sinter_hard_phase_blend</code> 恰好 4 种物品进料；<code>quantum_control_core</code> 有 6 种投入，所以保留工作台 3×3 配方、只改门禁，不搬进机器。
</div>
<h3>全套终端需求（图鉴全 1）</h3>
{need_tbl}
<div class="callout good">
  <div class="t">时间 / FE 预期（单线）</div>
  聚合场 + 熔铸炉一对：<b>2 锭 / 50 s = 2.4 锭/分</b>；72 锭 ≈ <b>30 分钟</b> 满速运行（若只用这一对）。全部工序单线串行机器占用 ≈ <b>{sum(x[2] for x in items)/2/20:.0f} s/锭 ≈ {sum(x[2] for x in items)/2/20*72/3600:.2f} 小时 / 72 锭</b>（另加稀土 P507 前段：常规反萃约 30~38 次（La 限量，0.2/次）+ 磷路径反萃 9 次（荧光粉），均可用化学池并线）。总 FE ≈ <b>{per_ingot*72/1e6:.1f} 百万 FE</b>（含上游）。首个锭在投料后 ~1 分钟、首件装备再 ~2 分钟落地 —— 比旧版多一层造星/稀土/蒸馏工序，但瓶颈仍是聚合 + 熔铸。
</div>
<h3>上游原料换算（每锭当量）</h3>
{raw_tbl}
<h3>与 L3 / 冶金 / 芯片 / 气体 / 稀土链的衔接</h3>
{flow([("L3 有机化工 → carbon_carbon", "ok"), ("→", "dim"), ("硬质相复合粉 → 人工基岩", "new"), ("→", "dim"), ("熔铸炉 → 基岩合金锭", "new"), ("→", "dim"), ("空间压缩工厂 → 块", "new"), ("→", "dim"), ("锻造台 → 9 件装备", "new")])}
{flow([("tier_1um → 1μm 芯片 / 1μm 控制模块 / 控制电路板", "ok"), ("→", "dim"), ("中控台配方 + quantum_control_core / shield_module 门禁", "new")])}
{flow([("冶金：钨精矿 → 氧化钨 → 钨粉 → 碳化钨；钴矿 → 钴锭；铜电解阳极泥 → 贵金属精矿 → 铱", "ok"), ("→", "dim"), ("凝相 / 造星腔体", "new")])}
{flow([("稀土（P507 下游）：La₂O₃+Ce₂O₃ → 稀土晶粒细化剂；Nd₂O₃ → 掺钕激光玻璃棒；荧光粉 → 仿生龙息", "chg"), ("→", "dim"), ("凝相 / 人工星 / 虚空馏分", "new")])}
{flow([("气体：氢（钨粉/铱/造星）、氩（聚合/造星）、蒸汽（仿生龙息+釜残回炼）", "ok"), ("→", "dim"), ("既有气体管网 + 化学池蒸汽口；0 新气体物种", "ok")])}
<p class="small muted">本方案<b>不新增气体物种</b>（沿用 <code>hydrogen</code> / <code>argon</code> / <code>steam</code>），新增 5 种普通流体（<code>liquid_netherite</code> / <code>bionic_dragon_breath</code> / <code>void_star_distillate</code> / <code>void_breath_distillate</code> / <code>void_residue</code>），走 <code>ModFluids</code> 普通流体线（带桶、可放置方块）。</p>
"""


def build_s7():
    rows = []
    for n in NEW_NODES:
        nrecipes = [r for r in RECIPES if r["node"] == n["id"]]
        cons = [rid for rid, node in CONSOLE_IDS.items() if node == n["id"]]
        extra = 0
        if n["id"] == "bedrock_forge":
            extra = sum(1 for rid, (o, nw, _) in REOWNED.items() if nw == n["id"])
        rows.append([
            f'<code>{esc(n["id"])}</code><br><span class="small muted">{esc(n["title"])}</span>',
            esc(n["branch"]), f'{esc(n["stage"])} · r{n["rank"]}',
            "、".join(f"<code>{esc(p)}</code>" for p in n["prereq"]),
            f'<code>{esc(n["sample"])}</code>',
            "16 卡 / 24,000 FE / 150 s",
            f'{len(nrecipes) + len(cons) + extra} 条',
            f'<span class="small">{esc(n["gate"])}</span>',
            f'<span class="small">{esc(n["desc"])}</span>',
        ])
    node_tbl = tbl(["新节点", "泳道", "阶段·档", "前置（必须全可达）", "样件（节点前可得）", "研究成本", "解锁",
                    "门槛 / 钥匙", "说明"], rows, cls="compact", minw=1500)
    delta_rows = []
    for k, v in sorted(GATE_DELTA.items(), key=lambda kv: (kv[1] > 0, kv[0])):
        if v:
            delta_rows.append([f"<code>{esc(k)}</code>", f"{v:+d}"])
    delta_tbl = tbl(["节点", "门禁变化"], delta_rows, aligns=["", "num"], cls="compact", minw=420)
    return f"""
<h2 id="s7">八、研究树投影（+6 节点，树尾）</h2>
<div class="tiles">
  <div class="tile"><div class="k">盘上基线（读时）</div><div class="v">{len(NODES)} <small>节点</small></div><div class="n">{len(LIVE_GATES)} 门禁 · {LIVE_EDGES} 前置边 · {N_RECIPES} 配方</div></div>
  <div class="tile"><div class="k">投影</div><div class="v">{PROJECTED_NODES} <small>节点</small></div><div class="n">{PROJECTED_GATES} 门禁（{sum(GATE_DELTA.values()):+d}）· {PROJECTED_EDGES} 边（+{PROJECTED_EDGES - LIVE_EDGES}）· {PROJECTED_RECIPES} 配方</div></div>
  <div class="tile"><div class="k">新增节点成本</div><div class="v">96 <small>卡</small></div><div class="n">6 × 16 卡 · 144,000 FE · 900 s 研究机时（r6 沿用现有温度/CPU 规则）</div></div>
  <div class="tile"><div class="k">UI 常量</div><div class="v">43 → 49</div><div class="n"><code>ResearchUiLayout.NODE_COUNT</code>；同步掩码 long 仍够（49 ≤ 64）</div></div>
</div>
<div class="panel">
  <h3>树尾挂法（全部 P4 · rank 6 · branch = metal 现有泳道）</h3>
  {flow([("tier_3um", "ok"), ("→", "dim"), ("tier_1um", "ok"), ("→", "dim"), ("super_solid_aggregation（硬质相）", "new"), ("→", "dim"), ("bedrock_foundry", "new")])}
  {flow([("tier_1um", "ok"), ("→", "dim"), ("molecular_reassembly（造人工星）", "new"), ("→", "dim"), ("void_distillation（分馏）", "new"), ("→", "dim"), ("bedrock_foundry", "new"), ("→", "dim"), ("spatial_compressor", "new"), ("→", "dim"), ("bedrock_forge", "new")])}
  {node_tbl}
  <div class="grid">
    <div class="card accent-blue"><div class="card-head"><h3>各节点门禁变化（相对读时）</h3></div>{delta_tbl}
      <p class="small muted">另需在 <code>research_tree_data.py</code> 加：<code>MACHINE_STAGE</code> / <code>MACHINE_CONSOLE_RID</code> 的 6 个新机器项；<code>CHIP_APPS</code> 把 quantum_control_core / self_check_shield_module 改值到 <code>bedrock_forge</code> 并加入 <code>bedrock_gold_composite</code>；新增映射 <code>ENDGAME_CHEM_TO_NODE = {{'make_bionic_dragon_breath': 'void_distillation', 'reflux_void_residue': 'void_distillation'}}</code>；<code>STATION_TO_NODE['crystal']</code> 已指向 <code>crystal_puller</code>（激光棒自动归属）。</p>
    </div>
    <div class="card accent-blue"><div class="card-head"><h3>可达性 / 自洽检查（设计时点）</h3></div>
      <ul class="small">
        <li><b>样件全部在节点前置内可得</b>：<code>hard_phase_blend</code>（← sintering_furnace 节点；其原料 有机/真空电弧/化学工程 均在链上）、<code>neodymium_oxide</code>（P1 稀土 P507 下游）、<code>rare_earth_phosphor</code>（P1 P507 磷路径）、<code>artificial_bedrock</code>（← super_solid_aggregation 节点）、<code>bedrock_alloy_ingot</code>（← bedrock_foundry 节点）—— 无自举环。</li>
        <li><b>stage / rank 自洽</b>：6 个新节点全部 P4 rank 6，前置最高也是 P4 rank 6（<code>tier_1um</code>）→ 通过「不得早于/便宜于前置」检查。</li>
        <li><b>无环</b>：super_solid / molecular → void_distillation → bedrock_foundry → spatial_compressor → bedrock_forge；molecular 的造星配方只吃 激光棒 + 钨锭 + H₂/Ar（不吃基岩合金）。</li>
        <li><b>门禁归属唯一</b>：删 <code>fab_chem_bedrock_alloy</code>、<code>fab_craft_bedrock_alloy_block</code>；改 CHIP_APPS 3 条；否则 <code>gen_research_tree.py</code> 报“重复归属”。</li>
        <li><b>生成器期望值</b>：<code>gen_research_tree.py</code> 末尾 <code>(gated, uo, console_n, chip_n)</code> 硬断言按新数改；<code>ResearchTree</code> 只允许 rank 1..6（不新增 rank 7）。</li>
        <li><b>UI 风险</b>：6 个新节点都在 metal 泳道 → 行数 +6；<code>ResearchUiLayout</code> 里 <code>maxCol</code> 一类自测要改并实机看布局。</li>
      </ul>
    </div>
  </div>
</div>
"""


def build_s8():
    cards = []
    for key, name, kind, fname, typ, desc, note in MAT_ART:
        if fname is None:
            cards.append(f"""
<div class="card accent-warn">
  <div class="card-head"><h3>{esc(name)}</h3>{chip(kind, 'blue')}{chip('需新画', 'warn')}</div>
  <p class="small">{esc(desc)}</p>
  <div class="texrow"><div class="texitem"><span class="muted small">（无旧稿）</span></div></div>
  <p class="small">{esc(note)}</p>
</div>""")
            continue
        p = MAT_DIR / fname
        st = tex_stats(p)
        inflow = ""
        add_note = note
        if typ == "fluid":
            flow_p = MAT_DIR / fname.replace("_still_", "_flow_")
            if flow_p.exists():
                inflow = (f'<div class="texrow"><div class="texitem">{tex_img(p)}<b>still</b></div>'
                          f'<div class="texitem">{tex_img(flow_p)}<b>flow</b></div></div>')
                if data_uri(flow_p) == data_uri(p):
                    add_note += "；flow 与 still 逐字节相同（占位）"
        else:
            inflow = f'<div class="texrow"><div class="texitem">{tex_img(p)}<b>16px 预览</b></div></div>'
        st_txt = (f"{st['size']} · {st['colors']} 色 · 亮部 max {st['maxch']} · 4 邻同色率 {1-st['iso']:.2f}" if st else "（读不到图）")
        verdict = ""
        if st:
            bad = (st["colors"] > 7) or (st["maxch"] > 238) or (typ == "fluid" and st["iso"] > 0)
            verdict = chip("不合 v5（需返工）", "bad") if bad else chip("色数/亮度合 v5", "ok")
        cards.append(f"""
<div class="card accent-{'bad' if '不合' in verdict else 'good'}">
  <div class="card-head"><h3>{esc(name)}</h3>{chip(kind, 'blue')}{verdict}</div>
  <p class="small">{esc(desc)}</p>
  {inflow}
  <p class="small muted">{esc(st_txt)}</p>
  <p class="small">{esc(add_note)}</p>
</div>""")

    asset_rows = [
        ["物品贴图 / 模型（6 新物品）",
         "<code>tungsten_carbide</code>（有旧稿）· <code>artificial_bedrock</code>（有旧稿）· <code>artificial_nether_star</code>（新画）· <code>nd_laser_rod</code>（新画）· <code>re_grain_refiner</code>（新画）· <code>hard_phase_blend</code>（新画）",
         "6 张 16×16（2 张从 预览/材料 返工拷入 + 4 张新画）+ 6 item model + lang（zh/en）",
         "新画 4 件：人工下界之星（黄白星核+冷青环+暗底）、掺钕激光玻璃棒（冷青/蓝紫棒+钕紫芯+高光）、稀土晶粒细化剂（浅灰紫/奶白粉堆或试剂瓶）、硬质相复合粉（灰白+黑编织粉混合堆）；≤7 色 / ≤238"],
        ["流体（5 只）",
         "<code>liquid_netherite</code> · <code>bionic_dragon_breath</code> · <code>void_star_distillate</code> · <code>void_breath_distillate</code> · <code>void_residue</code>",
         "每只：still + flow（16×16）+ .mcmeta + blockstate + block model + 桶物品贴图/模型 + lang（fluid_type / block / item.*_bucket）",
         "全部按 v5 重画：≤7 色 / 亮部 ≤238 / 无孤立像素 / 真 flow / 跨块可平铺。复用旧色相：暗棕金 / 蓝+粉（旧龙息）/ 黄白+冷青（旧星，需压 255→≤238）/ 蓝+粉（新仿生龙息）/ 暗紫灰（釜残）"],
        ["v5s 专属件（6 台 × 3~4 件 = 21 件）",
         "聚合场 4（as_chamber / as_anvil / as_coil / as_capbank）· 分子重组仪 3（mr_resonance_chamber / mr_field_ring / mr_focus_lens）· 虚空蒸馏塔 4（vd_tray_column / vd_reboiler / vd_condenser / vd_reflux）· 熔铸炉 4（bf_infusion_chamber / bf_mold_tray / bf_launder / bf_heater）· 空间压缩工厂 3（sc_compression_chamber / sc_fold_ring / sc_cargo_dock）· 锻造台 3（bfg_anvil / bfg_quench / bfg_rack）",
         "每件 6 面逐面 16×16 手绘 + 连纹 mask 变体；模型 3~7 个轴对齐盒；blockstate / item model / loot table / craft 配方 / lang",
         "每件 ≈ 27 文件 × 21 ≈ 570 文件（脚本生成）；底线 3~7 色 / ≤238 / 无孤立 / conn 合并 / 六面不雷同 / 不拉伸镜像"],
        ["中控台（6 个）", "<code>machine_console_aggregation_field</code> 等 6 个",
         "沿用 <code>machine_console_{neutral,clean,steel}</code> 既有模型；每台 blockstate（12 变体）/ item model / loot / pickaxe tag / lang / craft 配方",
         "零新贴图（走现有 3 调色板模型）"],
        ["蓝图（6 张）", "超固态物质聚合场 / 分子重组仪 / 虚空蒸馏塔 / 基岩合金熔铸炉 / 空间压缩工厂 / 基岩合金锻造台 蓝图.nbt",
         "<code>schematics/*.nbt</code> + <code>BlueprintInstaller.BLUEPRINTS</code> 追加 6 行 + 新 <code>WonderMachineSpecs.java</code> 解析",
         "蓝图随包 = Create 蓝图桌里直接看到（懒人一键搭建）；同名覆盖由 BlueprintInstaller 负责"],
        ["手册 / JEI / 语言", "6 页手册 + 6 条 JEI 信息页 + zh/en 全键 + 虚空蒸馏塔分馏说明段",
         "ManualScreen.MACHINE_KEYS / ManualLayout.MACHINE_CONTENT_KEYS 追加 6 项；<code>gui.unit_operations.manual.machine.&lt;mid&gt;</code>；JEI info；<code>gui.unit_operations.research_node.&lt;id&gt;.{title,sub,desc}</code>",
         "仿 <code>gen_metallurgy_lang.py</code> 写 <code>gen_wonder_lang.py</code> 只插缺键；手册写清蒸馏塔的温度段/馏分/回流"],
    ]
    asset_tbl = tbl(["资产类别", "对象", "要生成的文件", "口径 / 备注"], asset_rows, cls="compact", minw=1250)
    return f"""
<h2 id="s8">九、物品 / 流体 / 机器美术与资产清单</h2>
<div class="callout warn">
  <div class="t">先看结论：旧预览美术不能原样进游戏</div>
  <ul>
    <li><b>旧固体稿</b>（钨 / 碳-碳 / 铱 / 人工基岩 / 稀土精矿）：色数 4~7、亮部 ≤226 —— 色数/亮度合 v5；物品图标（斜锭）孤立像素豁免。稀土精矿旧稿已不用于终局链（前端：{esc(RE_FRONT_STATE[:26])}…）。</li>
    <li><b>旧 3 只流体 8~9 色</b>（&gt;7）；旧 <code>liquid_nether_star</code> 亮部 <b>255</b>（超 ≤238）；<code>flow</code> 是「still 旋转 0°」占位；方块贴图还要求 4 邻同色、无孤立像素、可平铺 → 全部重画并按新名改名。</li>
    <li><b>6 件新物品里 4 件要新画</b>（人工下界之星 / 掺钕激光玻璃棒 / 稀土晶粒细化剂 / 硬质相复合粉）；<b>5 只流体里 2 只是全新</b>（仿生龙息 / 虚空釜残）。</li>
    <li><b>旧预览 <code>liquid_nether_star</code> / <code>dragon_breath_concentrate</code> 只作色相参考</b>：分别对应新 <code>void_star_distillate</code>（虚空星馏分）/ <code>void_breath_distillate</code>（虚空息馏分）。</li>
  </ul>
</div>
<div class="grid">{''.join(cards)}</div>
<h3>要生成 / 修改的资产清单</h3>
{asset_tbl}
"""


def build_s9():
    phases = [
        ("P1", "材料链（物品 / 流体 / 上游配方 / 门禁）", "中", "mile", """
<ul>
  <li><b>Java</b>：<code>ModItems</code>（或 <code>ModAdvancedMaterials</code>）注册 6 件新物品；<code>ModFluids</code> 注册 5 只流体（<code>FLUID_TYPES</code> / <code>FLUIDS</code> / <code>FLUID_BLOCKS</code> / <code>CLIENT_TYPES</code> / <code>props*</code>）+ 5 个 <code>*_bucket</code>；<code>ModCreativeTabs</code> 追加。</li>
  <li><b>数据</b>：新增 30 张 machine_recipe + 3 张 chemistry_pool + 1 张 process_station（共 34）+ 6 张中控台 craft；删除 <code>fab_chem_bedrock_alloy.json</code>、<code>fab_craft_bedrock_alloy_block.json</code>；<code>CHIP_APPS</code> 改 3 条归属。</li>
  <li><b>门禁归属</b>：<code>research_tree_data.py</code> 加 6 个节点 + <code>MACHINE_STAGE</code> / <code>MACHINE_CONSOLE_RID</code> / <code>ENDGAME_CHEM_TO_NODE</code> / <code>CHIP_APPS</code>；<code>gen_research_tree.py</code> 期望统计改数（并加 <code>ENDGAME_CHEM_TO_NODE</code> 的 assign 循环，仿 <code>ORGANIC_CHEM_TO_NODE</code>）；<code>research_tree.json</code> 重生成。</li>
  <li><b>配方归属/可达</b>：<code>sinter_tungsten_carbide</code> / <code>sinter_hard_phase_blend</code> 自动归 <code>sintering_furnace</code>；<code>metal_iridium_reduce</code> 归 <code>vacuum_arc_furnace</code>；<code>pull_nd_laser_rod</code> 归 <code>crystal_puller</code>；<code>make_re_grain_refiner</code> 归 <code>chemical_engineering</code>（化学池默认归属）。</li>
  <li><b>自测 / 审计</b>：<code>UnitOperationsSelfTest</code>（F7 改 <code>cast_bedrock_alloy</code>；44/43/296/15 等硬数全改）；<code>reachability.py</code>、<code>audit.py</code> 重跑；<code>check_energy_sink.py</code> / <code>check_lang_keys.py</code> 过。</li>
</ul>"""),
        ("P2", "6 台机器（布局 / 方块 / BE 扩展 / 蓝图）", "重", "risk", """
<ul>
  <li><b>设计源</b>：新建 <code>预览/新一系-终局-20261228/_shared/kit.py</code> + <code>_work/&lt;mid&gt;/{machine.json,parts.py}</code>（6 台；21 件专属件）。</li>
  <li><b>生成器</b>：<code>gen_v5_machine_specs.py</code> + <code>WonderMachineSpecs.java</code>（6 台）；<code>v5_textures.py</code> 追加 <code>SPECIAL_BASES</code>；<code>gen_v5_blocks_assets.py</code>（166 → 166+21 件，常量改）；<code>gen_v5_recipes.py</code>（<code>KEY_ITEMS</code> 加终局料字母 + 21 条专属件配方，<code>EXPECTED_SPECIAL</code> 改）；<code>v5_shapes.py</code> / <code>ModV5Blocks.java</code> / <code>V5Shapes.java</code> 注册 21 个 <code>v5s_*</code>。</li>
  <li><b>Java（关键改动）</b>：<code>ModGasMachines</code> 追加 6 个中控台（blocks/items/BE 列表 15 → 21）；<code>GasMachineBalance.KNOWN_MACHINES</code> 15 → 21 + 常量 + <code>machineIdForBlockPath</code> / 反查表 + <code>inputFluidTanksFor</code> / <code>outputFluidTanksFor</code>；<b><code>GasMachineBlockEntity</code> 补 fluid output</b>（<code>outputFluid[]</code> 罐、<code>runtimeValid</code> 放行带 FLUID_OUT 的配方、<code>tryDeliver</code> 写入出液罐 + 容量判定、<code>FluidPortHandler.drain</code> 从出液罐抽、按机种 1~2 只进液罐 / 1~2 只出液罐）；<code>ModBlockCapabilities</code> 传端口方向（进/出）给 handler。</li>
  <li><b>蓝图</b>：<code>gen_blueprint_gas.py</code>（或新 <code>gen_blueprint_wonder.py</code>）解析 <code>WonderMachineSpecs.java</code> 写出 6 张 <code>*蓝图.nbt</code>；<code>BlueprintInstaller.BLUEPRINTS</code> 追加 6 行；<code>gen_blueprint_preview.py</code> 计数更新。</li>
  <li><b>研究树 / 自测</b>：<code>ResearchUiLayout.NODE_COUNT</code> 43 → 49；<code>UnitOperationsSelfTest</code> 树/机器/已知机/端口/蓝图/结构断言补 6 台；<code>reachability.py</code> 解析 <code>WonderMachineSpecs.java</code>；<code>audit.py</code> 重跑。</li>
</ul>"""),
        ("P3", "美术 / 手册 / JEI / 示例蓝图 / 审计收口", "中", "mile", """
<ul>
  <li><b>21 件专属件逐面手绘</b>（16×16 × 6 面 × 连纹 mask；3~7 色 / ≤238 / 无孤立 / 连纹合并 / 六面不雷同 / 不拉伸镜像）；每件 3~7 个盒子；<code>render.py</code> 自检通过。</li>
  <li><b>6 物品 + 5 流体贴图</b>：<code>gen_endgame_assets.py</code>（新画 4 物品 + 5 液体 still/flow/mcmeta + 5 桶 + blockstate/model）；2 张旧物品稿返工拷入。</li>
  <li><b>中控台</b>：<code>gen_wonder_console_assets.py</code>（照 <code>gen_metallurgy_console_assets.py</code>）：6 × blockstate / item model / loot / lang / pickaxe tag。</li>
  <li><b>手册</b>：<code>ManualScreen.MACHINE_KEYS</code> / <code>ManualLayout.MACHINE_CONTENT_KEYS</code> 追加 6 页（每页讲尺寸、端口、配方、蒸馏塔温度段 / 馏分 / 釜残回炼、蓝图名、停机保留进度）；zh/en lang。</li>
  <li><b>JEI</b>：6 条信息页（<code>UnitOperationsJeiPlugin</code>）；机器配方 JEI 展示按现有 machine_recipe 分类自动出（需实机确认）。</li>
  <li><b>收口</b>：<code>audit_recipes_20261227</code> 全套重跑；<code>check_src_jar_sync.py</code>；构建自测；真实客户端走查（§风险）。稀土前端若改了下游 id 则同步。</li>
</ul>"""),
    ]
    tl = [f'<div class="tl {cls}"><div class="stage-k">{esc(k)} · 工作量：{esc(w)}</div>'
          f'<div class="stage-t">{esc(t)}</div><div class="card">{body}</div></div>' for k, t, w, cls, body in phases]
    risk_rows = [
        ["性能", "6 台 5×5×5 级多方块（125~150 格）+ 大 FE 吞吐（最高 400 FE/t 常驻；造星 800、铱兜底 1000）",
         "沿用 GasMachineBlockEntity 的 watchdog 校验（不每 tick 扫结构）；1 台机器≈1 BE；聚合场/熔铸炉/造星一次 1 炉（30 s / 20 s / 30 s）；实机看 TPS；必要时限并行台数。"],
        ["配方环", "分子重组仪造星、点石成金、铱兜底；釜残回炼；空间压缩 9↔1",
         "造星只吃 激光棒+钨锭+H₂/Ar（不吃基岩合金）；点石成金产物金锭不回灌；铱兜底不回灌；9↔1 对称；釜残回炼 25% 且耗蒸汽+FE（非增殖环）。audit 里加“终局链无环”检查。"],
        ["可达性", "新节点样件 / 前置可能倒挂；主机可造性；稀土前端改造",
         "6 节点全 P4 r6；样件依次为 hard_phase_blend（sintering_furnace 节点）、neodymium_oxide / rare_earth_phosphor（P1 P507 下游）、artificial_bedrock（super_solid 节点）、bedrock_alloy_ingot（bedrock_foundry 节点）；<code>reachability.py</code> 需加 WonderMachineSpecs 外壳解析。<b>稀土前端改造中</b>：本方案只依赖 P507 下游 4 个 id；若新前端改了 id 需同步。"],
        ["存档兼容", "删 <code>fab_chem_bedrock_alloy</code> / <code>fab_craft_bedrock_alloy_block</code>；新方块/流体 id",
         "旧存档已合成的基岩合金锭/块不受影响；<code>BlueprintInstaller</code> 同名覆盖；无需迁移数据。"],
        ["BE 改动", "fluidOutputs / 2 进液罐 / 2 出液罐 / 端口方向",
         "最大风险点：<code>runtimeValid</code> 现直接拒带 <code>fluidOutputs</code> 的配方；<code>FluidPortHandler.drain</code> 现恒空；<code>ModBlockCapabilities.fluidHandlerOfMachineFluidPort</code> 不区分 FLUID_IN / FLUID_OUT 两角色 → 改完补自测：出液罐满冻结、出液口抽取、双进液罐同时有星馏分+息馏分才起炉、釜残+息馏分双出液。"],
        ["机器槽位", "机器只有 4 进 / 4 出物品槽",
         "已按此约束设计（sinter_hard_phase_blend 恰好 4 种物品进；quantum_control_core 保留工作台 3×3）；别再加第 5 种物品原料。"],
        ["FE 上限", "MAX_RECEIVE = 1024 FE/t、ENERGY_CAPACITY = 20,000 FE",
         "全部配方 fe/ticks ≤ 1000（铱兜底 1000 贴线；造星 800）；若后续加更高功耗配方必须先提 MAX_RECEIVE。"],
        ["旧美术", "预览/材料 与现行 v5 规范不一致（流体色数/亮度/flow 占位、晶粒伪随机、命名旧）",
         "见 §九：5 只流体全部按新名重画；4 件新物品新画；旧固体稿返工（有序抖动/编织纹）。"],
        ["自测硬数", "44 节点 / 43 NODE_COUNT / 296 门禁 / KNOWN_MACHINES==15 / 15 台中控台 / 44 张蓝图等",
         "全部需要同步改（grep 可得），是本方案最大的“非功能工作量”；建议一次改完跑 <code>UnitOperationsSelfTest</code>。"],
        ["稀土前端并行", "实装 agent 同步重做稀土链前端（去 rare_earth_concentrate 黑盒）",
         "终局只引用 P507 下游 4 个具体产物；若新前端改动 <code>re_extract_strip</code> / <code>re_extract_strip_phosphor</code> 的输出 id（lanthanum_oxide / cerium_oxide / neodymium_oxide / rare_earth_phosphor），同步改 <code>make_re_grain_refiner</code> / <code>pull_nd_laser_rod</code> / <code>make_bionic_dragon_breath</code> 三张配方即可。当前盘上状态：" + RE_FRONT_STATE + "。"],
    ]
    risk_tbl = tbl(["风险", "触发点", "对策 / 现状"], risk_rows, cls="compact", minw=1150)
    return f"""
<h2 id="s9">十、实装拆解、工作量与风险</h2>
<div class="timeline">{''.join(tl)}</div>
<h3>风险清单</h3>
{risk_tbl}
<h3>改动文件估量（只读盘上目录结构推算）</h3>
{tbl(["类别", "新增", "修改 / 删除"], [
    ["Java", "2~3 个（WonderMachineSpecs 生成；可选新 BE 辅助类）", "ModGasMachines、GasMachineBalance、GasMachineBlockEntity、ModBlockCapabilities、ModFluids、ModItems、ModV5Blocks、V5Shapes、ModCreativeTabs、UnitOperationsJeiPlugin、ManualScreen、ManualLayout、BlueprintInstaller、ResearchUiLayout、UnitOperationsSelfTest"],
    ["资源（机器）", "21 个 v5s 方块（贴图 ~380 张 / 模型 ~105 个 / blockstate 21 / item 21 / loot 21 / 配方 21）；6 个中控台（blockstate 6 / item 6 / loot 6 / 配方 6）；6 张蓝图；6 物品贴图+模型；5 流体（still/flow/mcmeta/blockstate/block model/桶贴图+模型）",
     "语言两份（zh_cn / en_us）追加；pickaxe tag；<code>research_tree.json</code> 重生成"],
    ["资源（配方）", "34 张配方 JSON（30 machine_recipe + 3 chemistry_pool + 1 process_station）+ 6 张 craft_machine_console_&lt;mid&gt;（共 40 个新 JSON）",
     "删 2 张（<code>fab_chem_bedrock_alloy.json</code> / <code>fab_craft_bedrock_alloy_block.json</code>）；<code>research_tree_data.py</code> / <code>gen_research_tree.py</code> / <code>gen_v5_*.py</code> / <code>gen_blueprint_gas.py</code> / <code>reachability.py</code> 改"],
    ["工具脚本", "新 <code>gen_wonder_console_assets.py</code> / <code>gen_wonder_lang.py</code> / <code>gen_endgame_assets.py</code>（仿 metallurgy 三件套）", "既有 <code>gen_v5_machine_specs.py</code> / <code>v5_textures.py</code> / <code>gen_v5_blocks_assets.py</code> / <code>gen_v5_recipes.py</code> / <code>gen_v5_shapes.py</code> / <code>gen_blueprint_preview.py</code> / <code>research_tree_data.py</code> / <code>gen_research_tree.py</code> / <code>reachability.py</code>"],
], cls="compact", minw=1100)}
"""


def build_s10():
    return """
<h2 id="s10">十一、后续扩展接口（奇观怎么继续长）</h2>
<div class="grid">
  <div class="card accent-teal"><div class="card-head"><h3>数据驱动挂载点（加一台奇观）</h3></div>
    <ol class="small">
      <li><code>预览/新一系-终局-&lt;日期&gt;/_work/&lt;mid&gt;/{machine.json, parts.py}</code>：尺寸 + 层图 token + 3~4 件 <code>v5s_*</code>；</li>
      <li><code>gen_v5_machine_specs.py</code> → <code>WonderMachineSpecs.java</code>；<code>v5_textures.py</code> / <code>gen_v5_blocks_assets.py</code> / <code>gen_v5_recipes.py</code> → 资产与专属件配方；</li>
      <li><code>gen_blueprint_gas.py</code> → <code>*蓝图.nbt</code> + <code>BlueprintInstaller.BLUEPRINTS</code>；</li>
      <li><code>GasMachineBalance.KNOWN_MACHINES</code> / <code>ModGasMachines</code> 中控台；</li>
      <li>配 <code>unit_operations:machine_recipe</code> JSON（物品/流体/气体/热/FE/应力全有；仅 <code>fluids_out</code> 等 P2 补完 BE 后可用）；</li>
      <li><code>research_tree_data.py</code>：P4 · rank 6 · branch <code>metal</code> · 前置含 <code>tier_1um</code> / 基岩链节点；样本取前一节点可产物。</li>
    </ol>
    <p class="small muted">可写进审计的约定：<b>奇观节点 = stage P4 + rank 6 + prereq 含 tier_1um</b>；<b>每台奇观至少有 1 件专属件吃终局料</b>；<b>中控台配方吃 control_pcb + 1 件终局料</b>。</p>
  </div>
  <div class="card accent-teal"><div class="card-head"><h3>超频 / 多级分馏（零 Java 纯数据扩展）</h3></div>
    <p class="small">BE 选配方按「输入条目数多者优先」⇒ 只加数据就能扩展：</p>
    <pre class="small muted" style="white-space:pre-wrap">超频（示例 · 虚空蒸馏塔）：
  inputs: artificial_nether_star ×1 + bionic_dragon_breath 1000 mB（多喂一份进料）
  outputs: void_star_distillate 2000, void_breath_distillate 500, void_residue 600
  ticks: 200（×0.67）· fe: 64000（×1.33）· stress: 64 · heat: 高温
  → 同塔多进料同时分馏（塔顶/侧线/塔底三馏分）</pre>
    <p class="small muted">注意 MAX_RECEIVE 1024：FE/t 超限前先提 BE 受电上限或摊长刻数。</p>
  </div>
  <div class="card accent-purple"><div class="card-head"><h3>周目目标 / 里程碑</h3></div>
    <ul class="small">
      <li>研究全树 50 节点（+6）完成；</li>
      <li>6 台奇观全部首次运行（advancements 挂在 machine_recipe 首次产出物品上）；</li>
      <li>集齐 9 件装备 + 2 核心 + 1 复合体（全套 72 锭 = 9 颗人工下界之星）；</li>
      <li>「虚空产线」全自动通关：稀土 P507 → 激光棒 → 人工星 → 蒸馏塔 → 基岩合金 → 装备，一条线不停机。</li>
    </ul>
  </div>
  <div class="card accent-warn"><div class="card-head"><h3>更多奇观的候选挂点（P3+）</h3></div>
    <ul class="small">
      <li><b>星辉能量核心</b>（发大 FE）：⚠ 本模组 FE 蓄电 <code>maxExtract = 0</code>（纯汇政策，<code>check_energy_sink.py</code> 钉死）—— 发电必须另设 BE / 走创想附加发电机；</li>
      <li><b>空间投送 / 跨基地物流</b>：在空间压缩工厂上加「投送频道」；需新 BE 同步；</li>
      <li><b>基岩采掘 / 基岩合金工具挖基岩</b>：碳化钨比基岩硬；需 mixin 改 <code>minecraft:bedrock</code>，属独立工程；</li>
      <li><b>稀土深加工扩展</b>：氧化钇（抗高温氧化）/ 氧化镝（高矫顽力磁体）—— 新前端若产出，可挂到 NdFeB / 激光棒变体；</li>
      <li><b>更多硬化相变体</b>：碳化钨-钴硬质合金、碳化钛-碳化钨固溶体、碳化钽铪 —— 只需新增配方 + 物品，不新增机器。</li>
    </ul>
  </div>
</div>
"""


def build_s11():
    items = []
    for qid, q, opts in QUESTIONS:
        btns = []
        for v, text, rec in opts:
            rc = '<span class="rec">建议</span>' if rec else ""
            btns.append(
                f'<button class="opt" type="button" data-q="{esc(qid)}" data-v="{esc(v)}">'
                f'<b>{esc(qid)}={esc(v)}</b><span>{esc(text)}</span>{rc}</button>')
        items.append(f'<div class="decision" style="margin:12px 0 4px"><div><b>{esc(qid)} · {esc(q)}</b></div>'
                     f'<div>{"".join(btns)}</div></div>')
    return f"""
<h2 id="s11">十二、待拍板清单（本版重新编号 Q1~Q20；可直接回：Q1=A、Q2=A …）</h2>
<div class="panel">
  <p class="small muted">点选项会记在本机浏览器里；底部汇总条可以复制答案。没点也会按“我的建议”走，但默认不替你选。上一版 Q1~Q15 已按本次修订重写；命名已由用户拍板（虚空蒸馏塔），不再作为题目，只留 §五 候选表供参考。</p>
  {''.join(items)}
  <div class="verdict">
    <div class="vrow">
      <div class="vtext" id="vtext">（还没选；点上面的选项，或直接回：Q1=A、Q2=A）</div>
      <button class="btn primary" id="vcopy" type="button">复制答案</button>
      <button class="btn" id="vclear" type="button">清空</button>
    </div>
  </div>
</div>
"""


def build_foot():
    return f"""
<div class="foot">
  数据来源：<code>src/main/resources/data/unit_operations/research_tree.json</code>（mtime {esc(_tree_mtime)}）·
  <code>src/main/resources/data/unit_operations/recipe/*.json</code>（{N_RECIPES} 条，读时）·
  <code>src/main/resources/assets/unit_operations/lang/*.json</code> · <code>models/item/*.json</code> / <code>blockstates/*.json</code> ·
  <code>ModFluids.java</code> · <code>GasMachineBalance.java</code> · <code>MachineSpecs*.java</code> · <code>GasMachineBlockEntity.java</code> ·
  <code>BlueprintInstaller.java</code> · <code>ResearchUiLayout.java</code> · <code>StationBalance.java</code> · <code>预览/材料/*.png</code> ·
  <code>工具/gen_v5_*.py</code> / <code>gen_research_tree.py</code> / <code>research_tree_data.py</code> / <code>gen_materials.py</code> ·
  <code>思路-重写总纲.md</code> §3.1/§3.2④/§六 · <code>预览/前期线路与后续-20261228/index.html</code> L1/L2。
  <br>本页由 <code>预览/终局材料与奇观-20261228/gen_preview.py</code>（第 2 版）生成（幂等；只读工程数据，只写本目录）。所有本方案的 id / 数值均为<b>提案</b>，未进 <code>src/</code>。
  <br>盘上实时：配方 {N_RECIPES} · 研究树 {len(NODES)} 节点 / {len(LIVE_GATES)} 门禁 / {LIVE_EDGES} 边 · known_machines {len(KNOWN_MACHINES)} · 稀土前端：{esc(RE_FRONT_STATE)} · 提案自检错误 {len(PROPOSAL_ERRORS)} 条。
</div>
"""


def build_html():
    err_html = ""
    if PROPOSAL_ERRORS:
        err_html = ('<div class="callout bad"><div class="t">方案自检失败（生成器会非零退出）</div><ul>'
                    + "".join(f"<li>{esc(e)}</li>" for e in PROPOSAL_ERRORS) + "</ul></div>")
    toc = """
<nav class="toc wrap">
  <a href="#s0">一、结论</a><a href="#s1">二、为什么改</a><a href="#s2">三、配方总表</a>
  <a href="#s3">四、三条支线</a><a href="#s4">五、虚空蒸馏塔</a><a href="#s5">六、奇观群</a>
  <a href="#s6">七、数值</a><a href="#s7">八、研究树</a><a href="#s8">九、美术资产</a>
  <a href="#s9">十、实装/风险</a><a href="#s10">十一、扩展接口</a><a href="#s11">十二、待拍板</a>
</nav>"""
    return f"""<!doctype html>
<html lang="zh-CN" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>机械动力：工法 · 终局材料线（人工基岩/基岩合金）+ 奇观群 · 设计方案（修订第 2 版 · 2026-12-28）</title>
<style>{CSS}</style>
</head>
<body>
{build_header()}
{toc}
<div class="wrap">
{err_html}
{build_s0()}
{build_s1()}
{build_s2()}
{build_s3()}
{build_s4()}
{build_s5()}
{build_s6()}
{build_s7()}
{build_s8()}
{build_s9()}
{build_s10()}
{build_s11()}
{build_foot()}
</div>
<script>{JS}</script>
</body>
</html>
"""


def main():
    if PROPOSAL_ERRORS:
        print("✗ 方案自检失败：")
        for e in PROPOSAL_ERRORS:
            print("  -", e)
        raise SystemExit(1)
    html_text = build_html()
    old = OUT.read_text(encoding="utf-8") if OUT.exists() else None
    if old == html_text:
        print("= 内容未变，不重写：", OUT)
    else:
        OUT.write_text(html_text, encoding="utf-8", newline="\n")
        print("✓ 已写：", OUT)
    ln = live_note()
    print(f"  盘上：配方 {ln['recipes']} · 研究树 {ln['nodes']} 节点 / {ln['gates']} 门禁 / {ln['edges']} 边 · known_machines {ln['machines']}")
    print(f"  投影：{PROJECTED_NODES} 节点 / {PROJECTED_GATES} 门禁 / {PROJECTED_EDGES} 边 / {PROJECTED_RECIPES} 配方")
    print(f"  新配方 {len(RECIPES)} + 中控台 {len(CONSOLE_IDS)}；删 {len(REMOVED_RECIPES)}；改归属 {len(REOWNED)}；新节点 {len(NEW_NODES)}；机器 {len(MACHINES)}")
    print(f"  方案自检：{len(PROPOSAL_ERRORS)} 条错误")


if __name__ == "__main__":
    main()
