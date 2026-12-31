#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具/gen_machine_gui_art.py —— 把已拍板的「定制化 GUI 预览」（gen_machine_gui_preview.py）
里 19 个 ProcessStation 工位的**静态美术**导出成 Java 数据文件：

    src/main/java/com/rog/unit_operations/client/gui/StationGuiArt.java

口径（2026-12-26 拍板）：
  · 只导出「静态装饰」：搪瓷底板 / 标题铭牌 / 动力徽标 / 签名仪表窗与静态机构 / 静态标签。
  · **不导出**：示例物品图标、示例数值、槽位井（运行时按真实菜单槽位画）、动态读条 / 液罐
    （运行时按 ContainerData 真实值画）、状态行 / 故障 chips / 底部按钮（按真实运行状态画）。
  · 文本全部走语言键（op 文本以 '@' 开头 = Component.translatable）；纯 ASCII 装饰字（如
    "ARC FURNACE" / "—"）保留字面量。生成器会校验所有语言键在 zh_cn.json / en_us.json 中都存在。
  · 幂等：同样的预览生成器 ⇒ 同样的 StationGuiArt.java（无时间戳）。

跑法：python 工具/gen_machine_gui_art.py
"""
from __future__ import annotations

import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

import gen_machine_gui_preview as P  # noqa: E402

OUT_PATH = os.path.join(ROOT, "src", "main", "java", "com", "rog", "unit_operations",
                        "client", "gui", "StationGuiArt.java")
LANG_DIR = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations", "lang")

STATIONS19 = [
    "zone_refiner", "crystal_puller", "arc_furnace", "wafer_saw", "polisher", "clean_station",
    "furnace_station", "spin_coater", "develop_station", "etch_station", "strip_station",
    "inspect_station", "mask_writer", "sputter_station", "pellicle_station", "die_attacher",
    "wire_bonder", "package_station", "tester",
]

# 20 宽 = 200，其余 208（与预览 DESIGN.uw 逐台一致）
PREFIX = "gui.unit_operations.process_station.art."

# 新增语言键（zh / en）—— 生成前校验两份 lang 都含这些键；缺键直接失败。
NEW_ZH = {
    "slots.input": "输入 6", "slots.output": "输出 2",
    "power.stress": "应力", "power.fe": "FE 电力", "power.hybrid": "FE+应力",
    "status.running": "运行中", "status.stopped": "已停机", "status.no_structure": "结构不完整",
    "zone.heat_path": "五段热路",
    "zone.seg.feed": "进料", "zone.seg.preheat": "预热", "zone.seg.melt": "熔区",
    "zone.seg.anneal": "缓冷", "zone.seg.out": "出料",
    "zone.zone": "熔区", "zone.purity": "纯度", "zone.maint": "维护",
    "crystal.len": "晶长", "crystal.quality": "品质", "crystal.maint": "维护",
    "arc.title": "ARC FURNACE", "arc.temp": "炉温",
    "saw.title": "切锭 · 划片", "saw.tier_title": "档位 → 裸片",
    "saw.cassette_a": "片盒 A", "saw.cassette_b": "片盒 B",
    "saw.dies4": "4 片", "saw.dies6": "6 片", "saw.dies8": "8 片", "saw.dies12": "12 片",
    "polish.title": "湿法抛光 · 抛盘", "polish.water": "水", "polish.per_batch": "每批 250",
    "polish.note1": "浆料泵 / 水阀", "polish.note2": "载具加压 / 控制",
    "clean.title": "湿法清洗 · 双槽", "clean.water": "水", "clean.hf": "HF",
    "clean.ultrasonic": "超声",
    "furnace.title": "氧化 · 200t", "furnace.o2": "O₂",
    "furnace.cap1": "氧化 200 tick = 10 s",
    "furnace.cap2": "O₂ 250 mB/批 · 炉温 —",
    "spin.title": "旋涂 · 转速",
    "develop.no_fe": "无 FE", "develop.stress_only": "只吃应力",
    "develop.cap0": "NaOH 250 mB/批 · 无 FE 缓冲",
    "develop.title": "显影 · NaOH", "develop.per_batch": "每批 250",
    "develop.no_fluid": "缺液停", "develop.cap1": "应力驱动喷淋泵 / 槽内摆动",
    "etch.title": "刻蚀 · RF 13.56 MHz", "etch.cl2": "Cl₂",
    "etch.cap1": "氯等离子 · 缺氯气熄灭",
    "etch.cap2": "Cl₂ 250 mB/批 · 120t = 6 s",
    "etch.cap3": "FE 64/t · 应力为装载门占位",
    "strip.title": "去胶 · O₂ 灰化",
    "strip.cap1": "O₂ 等离子 · 灰化功率 —",
    "strip.cap2": "O₂ 250 mB/批 · 120t = 6 s",
    "strip.cap3": "FE 64/t · 良品率按配方 92–98%",
    "inspect.scan": "OPTICAL SCAN", "inspect.tier": "当前档位",
    "inspect.defect": "缺陷 —", "inspect.progress": "进度", "inspect.yield": "良品率",
    "chip.label": "芯片槽 · 可交互",
    "chip.note1": "每块掩模扣 1 点耐久", "chip.note2": "空槽可写 10μm 不扣",
    "sputter.title": "溅射 · 真空/靶位", "sputter.vacuum": "腔体真空",
    "sputter.t1": "铬", "sputter.t2": "氧铬", "sputter.t3": "铜",
    "pellicle.title": "薄膜贴装",
    "pellicle.cap1": "膜 → reticle · 100t = 5 s",
    "pellicle.cap2": "供膜臂 / 压框由应力驱动",
    "die.title": "龙门取放 · 双缓存", "die.table": "晶圆台 W",
    "wire.title": "引线键合 · 毛细管", "wire.gold": "金线 —", "wire.stage": "热台 — · 金线断线停",
    "package.title": "塑封 · 双缸合模", "package.cyl": "双缸 —",
    "package.hot": "热板 — · 合模压力 —", "package.hopper": "料斗 —",
    "tester.title": "PROBE TEST", "tester.cap": "当前档位 — · 良品率 —",
    "bar.fe": "FE", "bar.fe_buf": "FE 缓冲", "bar.stress": "应力",
    "bar.progress": "进度", "bar.yield": "良品率",
    "chip.reason.nomaterial": "缺料", "chip.reason.nopower": "缺电",
    "chip.reason.nostress": "缺应力", "chip.reason.nofluid": "缺液",
    "chip.reason.nowater": "缺水", "chip.reason.nooxygen": "缺氧气",
    "chip.reason.nochlorine": "缺氯气", "chip.reason.noresist": "缺胶",
    "chip.reason.nofilm": "缺膜", "chip.reason.outfull": "输出满",
    "chip.reason.cassettefull": "片盒满", "chip.reason.incomplete": "结构不完整",
    "chip.reason.stress_design": "应力不足（设计）", "chip.reason.tierlocked": "档位未解锁",
    "chip.reason.nozzle": "吸嘴堵塞", "chip.reason.wirebroken": "金线断线",
    "chip.reason.stage_hot": "热台超温", "chip.reason.plate_hot": "加热板超温",
    "chip.reason.hydraulic": "液压不足",
    "furnace.line_rpm": "转速 %s · 状态 %s",
    "furnace.line_pass_rpm": "道次 %s/%s · 转速 %s · %s",
    "furnace.line_fe": "FE %s/%s · %s",
    "crystal.line_rpm": "转速 %s · 绿区 %s–%s",
    "crystal.line_melt": "熔体 %s 格 · 状态 %s",
    "tank_batch_fmt": "%s / %s mB · %s/批",
    "spin.sub_fmt": "RPM · 最低 %s",
    "foot.start": "启动", "foot.stop": "停止", "foot.pause": "暂停", "foot.output": "输出",
    "foot.reset": "复位", "foot.clear_zone": "清空熔区记录", "foot.finish": "收尾",
    "foot.clear_crucible": "清空坩埚", "foot.clear_electrode": "清空电极记录",
    "foot.switch_tier": "切换档位", "foot.sort_cassette": "片盒分选",
    "foot.switch_recipe": "切换配方", "foot.slurry": "补浆", "foot.liquid": "补液",
    "foot.gas": "补气", "foot.resist": "补胶", "foot.target": "换靶",
    "foot.pump_vacuum": "抽真空", "foot.vent": "放气", "foot.take": "取出产物",
    "foot.feed": "补料",
}
NEW_EN = {
    "slots.input": "Input 6", "slots.output": "Output 2",
    "power.stress": "Stress", "power.fe": "FE Power", "power.hybrid": "FE+Stress",
    "status.running": "Running", "status.stopped": "Stopped", "status.no_structure": "Incomplete structure",
    "zone.heat_path": "5-STAGE HEAT PATH",
    "zone.seg.feed": "Feed", "zone.seg.preheat": "Preheat", "zone.seg.melt": "Melt",
    "zone.seg.anneal": "Anneal", "zone.seg.out": "Out",
    "zone.zone": "Zone", "zone.purity": "Purity", "zone.maint": "Maint",
    "crystal.len": "Length", "crystal.quality": "Quality", "crystal.maint": "Maint",
    "arc.title": "ARC FURNACE", "arc.temp": "Temp",
    "saw.title": "INGOT SLICING", "saw.tier_title": "Tier -> dies",
    "saw.cassette_a": "Cassette A", "saw.cassette_b": "Cassette B",
    "saw.dies4": "4 dies", "saw.dies6": "6 dies", "saw.dies8": "8 dies", "saw.dies12": "12 dies",
    "polish.title": "WET POLISH", "polish.water": "Water", "polish.per_batch": "250 / batch",
    "polish.note1": "Slurry pump / valve", "polish.note2": "Carrier press / control",
    "clean.title": "WET CLEAN", "clean.water": "Water", "clean.hf": "HF",
    "clean.ultrasonic": "Ultrasonic",
    "furnace.title": "OXIDATION · 200t", "furnace.o2": "O₂",
    "furnace.cap1": "Oxidation 200 ticks = 10 s",
    "furnace.cap2": "O₂ 250 mB/batch · Temp —",
    "spin.title": "SPIN COAT",
    "develop.no_fe": "No FE", "develop.stress_only": "Stress only",
    "develop.cap0": "NaOH 250 mB/batch · no FE buffer",
    "develop.title": "DEVELOP · NaOH", "develop.per_batch": "250 / batch",
    "develop.no_fluid": "Stops when dry", "develop.cap1": "Stress drives spray pump / swing",
    "etch.title": "ETCH · RF 13.56 MHz", "etch.cl2": "Cl₂",
    "etch.cap1": "Cl plasma · off without Cl₂",
    "etch.cap2": "Cl₂ 250 mB/batch · 120t = 6 s",
    "etch.cap3": "FE 64/t · stress is load-gate placeholder",
    "strip.title": "STRIP · O₂ ash",
    "strip.cap1": "O₂ plasma · ash power —",
    "strip.cap2": "O₂ 250 mB/batch · 120t = 6 s",
    "strip.cap3": "FE 64/t · yield 92–98% by recipe",
    "inspect.scan": "OPTICAL SCAN", "inspect.tier": "Tier",
    "inspect.defect": "Defects —", "inspect.progress": "Progress", "inspect.yield": "Yield",
    "chip.label": "Chip slot · interactive",
    "chip.note1": "-1 durability per reticle", "chip.note2": "Empty slot writes 10μm free",
    "sputter.title": "SPUTTER · vacuum/targets", "sputter.vacuum": "Chamber vacuum",
    "sputter.t1": "Cr", "sputter.t2": "CrO", "sputter.t3": "Cu",
    "pellicle.title": "FILM MOUNTING",
    "pellicle.cap1": "Film -> reticle · 100t = 5 s",
    "pellicle.cap2": "Supply arm / frame driven by stress",
    "die.title": "GANTRY PICK · dual buffer", "die.table": "Wafer table W",
    "wire.title": "WIRE BOND · capillary", "wire.gold": "Wire —", "wire.stage": "Stage — · stops on wire break",
    "package.title": "PACKAGE · dual-cylinder", "package.cyl": "Cylinders —",
    "package.hot": "Plate — · clamp —", "package.hopper": "Hopper —",
    "tester.title": "PROBE TEST", "tester.cap": "Tier — · yield —",
    "bar.fe": "FE", "bar.fe_buf": "FE Buffer", "bar.stress": "Stress",
    "bar.progress": "Progress", "bar.yield": "Yield",
    "chip.reason.nomaterial": "No material", "chip.reason.nopower": "No power",
    "chip.reason.nostress": "No stress", "chip.reason.nofluid": "No fluid",
    "chip.reason.nowater": "No water", "chip.reason.nooxygen": "No oxygen",
    "chip.reason.nochlorine": "No chlorine", "chip.reason.noresist": "No resist",
    "chip.reason.nofilm": "No film", "chip.reason.outfull": "Output full",
    "chip.reason.cassettefull": "Cassette full", "chip.reason.incomplete": "Incomplete structure",
    "chip.reason.stress_design": "Stress insufficient (design)", "chip.reason.tierlocked": "Tier locked",
    "chip.reason.nozzle": "Nozzle clogged", "chip.reason.wirebroken": "Wire broken",
    "chip.reason.stage_hot": "Stage overheat", "chip.reason.plate_hot": "Plate overheat",
    "chip.reason.hydraulic": "Hydraulic low",
    "furnace.line_rpm": "RPM %s · %s",
    "furnace.line_pass_rpm": "Pass %s/%s · RPM %s · %s",
    "furnace.line_fe": "FE %s/%s · %s",
    "crystal.line_rpm": "RPM %s · band %s–%s",
    "crystal.line_melt": "Melt %s · %s",
    "tank_batch_fmt": "%s / %s mB · %s/batch",
    "spin.sub_fmt": "RPM · min %s",
    "foot.start": "Start", "foot.stop": "Stop", "foot.pause": "Pause", "foot.output": "Output",
    "foot.reset": "Reset", "foot.clear_zone": "Clear zone log", "foot.finish": "Finish",
    "foot.clear_crucible": "Clear crucible", "foot.clear_electrode": "Clear electrode log",
    "foot.switch_tier": "Switch tier", "foot.sort_cassette": "Sort cassette",
    "foot.switch_recipe": "Switch recipe", "foot.slurry": "Add slurry", "foot.liquid": "Add fluid",
    "foot.gas": "Add gas", "foot.resist": "Add resist", "foot.target": "Change target",
    "foot.pump_vacuum": "Pump vacuum", "foot.vent": "Vent", "foot.take": "Take output",
    "foot.feed": "Feed",
}
# 现有语言键直接复用（不重复造）
EXISTING_KEYS = {
    "control.heat": "gui.unit_operations.process_station.control.heat",
    "control.cool": "gui.unit_operations.process_station.control.cool",
    "control.faster": "gui.unit_operations.process_station.control.faster",
    "control.slower": "gui.unit_operations.process_station.control.slower",
    "control.mode.auto": "gui.unit_operations.process_station.control.mode.auto",
    "take_output": "gui.unit_operations.process_station.button.take_output",
    "structure.pending": "gui.unit_operations.process_station.control.structure.pending",
    "structure.formed": "gui.unit_operations.process_station.control.structure.formed",
    "structure.missing": "gui.unit_operations.process_station.control.structure.missing",
}

# 预览 foot 文案 → 语言键
FOOT_KEY = {
    "启动": "foot.start", "停止": "foot.stop", "暂停": "foot.pause", "输出": "foot.output",
    "复位": "foot.reset", "清空熔区记录": "foot.clear_zone", "收尾": "foot.finish",
    "清空坩埚": "foot.clear_crucible", "清空电极记录": "foot.clear_electrode",
    "切换档位": "foot.switch_tier", "片盒分选": "foot.sort_cassette",
    "切换配方": "foot.switch_recipe", "补浆": "foot.slurry", "补液": "foot.liquid",
    "补气": "foot.gas", "补胶": "foot.resist", "换靶": "foot.target",
    "抽真空": "foot.pump_vacuum", "放气": "foot.vent", "取出产物": "foot.take",
    "补料": "foot.feed",
}
# 预览 chips 文案 → 语言键
CHIP_KEY = {
    "缺料": "chip.reason.nomaterial", "缺电": "chip.reason.nopower",
    "缺应力": "chip.reason.nostress", "缺液": "chip.reason.nofluid",
    "缺水": "chip.reason.nowater", "缺氧气": "chip.reason.nooxygen",
    "缺氯气": "chip.reason.nochlorine", "缺胶": "chip.reason.noresist",
    "缺膜": "chip.reason.nofilm", "输出满": "chip.reason.outfull",
    "片盒满": "chip.reason.cassettefull", "结构不完整": "chip.reason.incomplete",
    "应力不足（设计）": "chip.reason.stress_design", "档位未解锁": "chip.reason.tierlocked",
    "吸嘴堵塞": "chip.reason.nozzle", "金线断线": "chip.reason.wirebroken",
    "热台超温": "chip.reason.stage_hot", "加热板超温": "chip.reason.plate_hot",
    "液压不足": "chip.reason.hydraulic",
}
# 芯片/档位/状态运行期语言键（Java 屏直接用的，不在美术里）
RUNTIME_KEYS = {
    "chip.durability_fmt": ("耐久 %s/%s", "Durability %s/%s"),
    "chip.unlocked_fmt": ("已解锁 %s 档", "Unlocked %s"),
    "chip.empty": ("耐久 —", "Durability —"),
    "tank_fmt": ("%s / %s mB", "%s / %s mB"),
    "state.furnace_ready_zone": ("待切端", "Ready to cut"),
    "state.furnace_ready_crystal": ("待收获", "Ready to harvest"),
    "state.no_axis": ("缺轴（需 ≥32 RPM）", "No shaft (needs ≥32 RPM)"),
    "state.no_power": ("缺电（需 %s FE/t）", "No power (needs %s FE/t)"),
    "state.no_axis_power": ("缺轴 + 缺电", "No shaft + no power"),
    "state.no_seed": ("缺籽晶", "No seed"),
    "state.no_melt": ("缺熔料", "No melt"),
    "state.heating": ("加热中", "Heating"),
    "state.growing": ("生长中", "Growing"),
    "state.idle": ("缺料", "No material"),
}

KEY_NAME = {
    "zone_refiner": "station.unit_operations.zone", "crystal_puller": "station.unit_operations.crystal",
    "arc_furnace": "station.unit_operations.arc", "wafer_saw": "station.unit_operations.saw",
    "polisher": "station.unit_operations.polish", "clean_station": "station.unit_operations.clean",
    "furnace_station": "station.unit_operations.furnace", "spin_coater": "station.unit_operations.spin",
    "develop_station": "station.unit_operations.develop", "etch_station": "station.unit_operations.etch",
    "strip_station": "station.unit_operations.strip", "inspect_station": "station.unit_operations.inspect",
    "mask_writer": "station.unit_operations.ebeam", "sputter_station": "station.unit_operations.sputter",
    "pellicle_station": "station.unit_operations.pellicle", "die_attacher": "station.unit_operations.die_attach",
    "wire_bonder": "station.unit_operations.wire_bond", "package_station": "station.unit_operations.mold",
    "tester": "station.unit_operations.test",
}


def K(sub):
    """相对语言键（art.* 或复用现有键）。"""
    if sub in EXISTING_KEYS:
        return EXISTING_KEYS[sub]
    return PREFIX + sub


def let(k, x, y, s, c, size=5, align="l", bold=False, mono=False):
    """字面量文本（纯 ASCII 装饰字 / 占位 '—'）。"""
    k.t(x, y, s, c, size, align, bold, mono)


def tr(k, x, y, sub, c, size=5, align="l", bold=False, mono=False, prefix=None):
    """翻译文本：emit '@' + 完整语言键。"""
    key = (prefix + sub) if prefix else K(sub)
    k.t(x, y, "@" + key, c, size, align, bold, mono)


def plate(k, x, y, w, h, fill, out, hi, lo, cut=2):
    P.plate(k, x, y, w, h, fill, out, hi, lo, cut)


def console_btn(k, x, y, w, h, key_sub, fin_name):
    fn = P.FIN[fin_name]
    plate(k, x, y, w, h, fn["l"], fn["e"], fn["h"], fn["d"], cut=1)
    tr(k, x + w / 2.0, y + (h - 5) // 2, key_sub, P.INK, 5, "c", bold=True)


def badge(k, x, y, w, h, power):
    k.r(x, y, w, h, P.INK)
    k.r(x + 1, y + 1, w - 2, h - 2, P.POWER[power])
    k.r(x + 1, y + 1, w - 2, 1, P.INK)
    k.r(x + 1, y + 1, 1, h - 2, P.INK)
    k.r(x + 1, y + h - 2, w - 2, 1, P.CREAM["l"])
    k.r(x + w - 2, y + 1, 1, h - 2, P.CREAM["l"])
    tr(k, x + w / 2.0, y + 3, "power." + power, P.CREAM_HI, 6, "c", bold=True)


def slot_labels(k):
    tr(k, 7, 23, "slots.input", P.INK, 6, "l", bold=True)
    tr(k, 67, 23, "slots.output", P.INK, 6, "l", bold=True)


def base_art(m, d):
    """搪瓷底板（不含强调条，运行时按动力色画 3px）+ 标题铭牌 + 动力徽标。"""
    uw = d["uw"]
    fin = P.FIN[d["fin"]]
    k = P.Kit(uw, P.PANEL_H)
    plate(k, 0, 0, uw, P.PANEL_H, fin["k"], fin["e"], fin["h"], fin["d"], cut=3)
    # 编号铭牌（黄铜）
    plate(k, 5, 4, uw - 10, 17, fin["l"], fin["e"], fin["h"], fin["d"], cut=2)
    plate(k, 8, 6, 15, 13, P.BRASS["l"], P.BRASS["e"], P.BRASS["h"], P.BRASS["m"], cut=1)
    k.t(15.5, 8, m["no"], P.INK, 7, "c", bold=True, mono=True)
    # 中文名（现有 station.* 键）+ 英文副标
    name_key = KEY_NAME[m["id"]]
    k.t(27, 5, "@" + name_key, P.INK, 9, "l", bold=True)
    zh_name = ZH_NAMES.get(name_key, m["name"])
    ex = 27 + P.tw(zh_name, 9) + 3
    k.t(ex, 10, m["en"], P.INK_SUB, 5, "l", mono=True)
    # 动力徽标
    badge(k, uw - 8 - 36, 6, 36, 13, d["power"])
    return k, fin, uw


ZH_NAMES = {}


def load_lang_names():
    with open(os.path.join(LANG_DIR, "zh_cn.json"), encoding="utf-8") as f:
        zh = json.load(f)
    for kk in KEY_NAME.values():
        ZH_NAMES[kk] = zh.get(kk, "")


# ═══════════════════════════════════════════════════════════════════════════
# 逐台静态美术（只画静态装饰；槽位 / 读条 / 液罐 / 状态 / 按钮由运行期画）
# ═══════════════════════════════════════════════════════════════════════════

def art_zone_refiner(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    # 左下列：三根横读条（band / 纯度 / 维护）由运行期画（真实 getter）
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 32)
    tr(k, ix + 1, iy + 1, "zone.heat_path", P.SCR["A"], 4.5, "l", bold=True)
    let(k, ix + iw - 1, iy + 1, "—", P.SCR["A"], 4.5, "r", mono=True)   # 炉温待补数据槽
    segs = [("zone.seg.feed", P.GRAPHITE["l"], P.GRAPHITE["h"], P.GRAPHITE["m"], P.INK),
            ("zone.seg.preheat", P.COPPER["m"], P.COPPER["l"], P.COPPER["e"], P.CREAM_HI),
            ("zone.seg.melt", P.HOT["3"], P.HOT["4"], P.HOT["2"], P.INK),
            ("zone.seg.anneal", P.GBLUE["m"], P.GBLUE["l"], P.GBLUE["d"], P.CREAM_HI),
            ("zone.seg.out", P.GRAPHITE["l"], P.GRAPHITE["h"], P.GRAPHITE["m"], P.INK)]
    for i, (lab, face, hi, lo, tc) in enumerate(segs):
        bx = ix + i * 14
        k.r(bx, iy + 6, 12, 10, P.INK)
        k.r(bx + 1, iy + 7, 10, 8, face)
        k.r(bx + 1, iy + 7, 10, 1, hi)
        k.r(bx + 1, iy + 14, 10, 1, lo)
        tr(k, bx + 6, iy + 9, lab, tc, 4, "c", bold=(i == 2))
    # 9 格熔区轨道 + 移动指针由运行期画（← DATA_CONTROL / RPM）
    console_btn(k, 127, 56, 35, 12, "control.heat", d["fin"])
    console_btn(k, 166, 56, 35, 12, "control.cool", d["fin"])
    console_btn(k, 127, 70, 74, 12, "control.mode.auto", d["fin"])
    # 转速 / 状态 / FE / 结构 行由运行期画（127,84 / 127,89）
    return k


def art_crystal_puller(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    # 中列控制台读条 / 按钮 / 状态行由运行期画
    console_btn(k, 91, 49, 27, 12, "control.faster", d["fin"])
    console_btn(k, 122, 49, 27, 12, "control.slower", d["fin"])
    console_btn(k, 91, 63, 58, 12, "control.mode.auto", d["fin"])
    # 右：生长窗（刻度 / 坩埚静态；晶棒 / 籽晶 / 数值运行期画）
    ix, iy, iw, ih = P.window(k, 155, 23, 46, 70)
    let(k, ix + 1, iy + 2, "GROWTH", P.SCR["A"], 5, "l", bold=True, mono=True)
    for v in (80, 60, 40, 20, 0):
        yy = 34 + (80 - v) * 46 // 80
        let(k, ix, yy - 2, str(v), P.GRAPHITE["l"], 4.5, "l", mono=True)
        k.r(ix + 11, yy, 3, 1, P.GRAPHITE["l"])
    k.r(ix + 12, 34, 1, 47, P.GRAPHITE["d"])
    # 坩埚 + 熔硅液位（静态图形；液位读数待补数据槽）
    k.r(ix + 15, 78, 22, 10, P.INK)
    k.r(ix + 16, 79, 20, 8, P.GRAPHITE["l"])
    k.r(ix + 18, 81, 16, 5, P.HOT["3"])
    k.r(ix + 18, 81, 16, 1, P.HOT["4"])
    return k


def art_arc_furnace(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 66, 70)
    let(k, ix + 1, iy + 2, "ARC FURNACE", P.SCR["A"], 5, "l", bold=True, mono=True)
    for cx in (ix + 14, ix + 29, ix + 44):
        k.r(cx - 3, iy + 10, 7, 15, P.INK)
        k.r(cx - 2, iy + 11, 5, 13, P.GRAPHITE["l"])
        k.r(cx - 2, iy + 11, 1, 13, P.GRAPHITE["h"])
        pts = [(cx, iy + 24), (cx - 2, iy + 27), (cx + 1, iy + 30), (cx - 1, iy + 33), (cx, iy + 36)]
        for a, b in zip(pts, pts[1:]):
            P.px_line(k, a[0], a[1], b[0], b[1], P.SCR["A"], 1)
        k.r(cx - 1, iy + 35, 3, 2, P.HOT["4"])
    k.r(ix + 4, iy + 38, 52, 9, P.INK)
    k.r(ix + 5, iy + 39, 50, 7, P.HOT["2"])
    k.r(ix + 5, iy + 39, 50, 2, P.HOT["3"])
    k.r(ix + 9, iy + 42, 42, 2, P.HOT["4"])
    let(k, ix + iw // 2, iy + 48, "—", P.SCR["A"], 9, "c", bold=True)   # 炉温待补数据槽
    # 炉温条 (ix+2, iy+57, iw-4, 7) 由运行期画（数值 —）
    return k


def art_wafer_saw(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 70)
    tr(k, ix + 1, iy + 2, "saw.title", P.SCR["A"], 5, "l", bold=True)
    # 硅锭（静态）
    k.r(ix + 30, iy + 8, 36, 12, P.INK)
    k.r(ix + 31, iy + 9, 34, 10, P.GBLUE["k"])
    k.r(ix + 31, iy + 9, 34, 2, P.GBLUE["l"])
    for gx in range(ix + 36, ix + 64, 5):
        k.r(gx, iy + 9, 1, 10, P.GBLUE["d"])
    # 4 档切深
    tr(k, ix + 1, iy + 27, "saw.tier_title", P.GRAPHITE["l"], 4.5)
    tiers = [("10μm", "saw.dies4"), ("6μm", "saw.dies6"), ("3μm", "saw.dies8"), ("1μm", "saw.dies12")]
    for i, (t1, t2) in enumerate(tiers):
        bx = ix + 1 + i * 17
        plate(k, bx, iy + 34, 15, 14, P.CREAM["l"], P.GRAPHITE["e"], P.CREAM["h"], P.CREAM["d"], cut=1)
        let(k, bx + 7.5, iy + 35, t1, P.INK, 4.5, "c", bold=True)
        tr(k, bx + 7.5, iy + 42, t2, P.INK_SUB, 4.5, "c")
    # 片盒 A / B 条由运行期画（无数据槽 → 数值 —）
    return k


def art_polisher(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 70)
    tr(k, ix + 1, iy + 2, "polish.title", P.SCR["A"], 5, "l", bold=True)
    P.px_arc(k, ix + 19, iy + 31, 22, 250, 320, P.SCR["C"], 1)
    # 抛盘由运行期画（← RPM）
    tr(k, ix + 54, iy + 3, "polish.water", P.CREAM_HI, 5, "c", bold=True)
    tr(k, ix + 1, iy + 52, "polish.note1", P.GRAPHITE["l"], 4.5)
    tr(k, ix + 1, iy + 58, "polish.note2", P.GRAPHITE["l"], 4.5)
    tr(k, ix + 54, iy + 60, "polish.per_batch", P.GRAPHITE["l"], 4.5, "c")
    # 水罐 (ix+46, iy+14, 16, 38) + 下方数值由运行期画（DATA_TANK）
    return k


def art_clean_station(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 70)
    tr(k, ix + 1, iy + 2, "clean.title", P.SCR["A"], 5, "l", bold=True)
    tr(k, ix + 12, iy + 10, "clean.water", P.CREAM_HI, 5, "c", bold=True)
    tr(k, ix + 36, iy + 10, "clean.hf", P.CYAN["c"], 5, "c", bold=True)
    # 双罐 (ix+4 / ix+28, iy+17, 18, 34) 由运行期画（真实 DATA_TANK）
    for yy in (iy + 54, iy + 57):
        for xx in range(ix + 5, ix + 45, 6):
            k.r(xx, yy, 3, 1, P.CYAN["c"])
            k.r(xx + 3, yy + 1, 3, 1, P.CYAN["c"])
    k.r(ix + 3, iy + 53, 44, 1, P.STEEL["l"])
    tr(k, ix + iw - 1, iy + 2, "clean.ultrasonic", P.CYAN["c"], 4.5, "r")
    # 液量文本 (ix+1, iy+60) 由运行期画
    return k


def art_furnace_station(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 70)
    tr(k, ix + 1, iy + 2, "furnace.title", P.SCR["A"], 5, "l", bold=True)
    k.r(ix + 3, iy + 14, 44, 18, P.INK)
    k.r(ix + 4, iy + 15, 42, 16, P.QUARTZ["m"])
    k.r(ix + 4, iy + 15, 42, 2, P.HOT["2"])
    k.r(ix + 4, iy + 29, 42, 2, P.HOT["3"])
    k.r(ix + 5, iy + 17, 40, 12, P.QUARTZ["l"])
    for wx in range(ix + 14, ix + 38, 7):
        k.r(wx, iy + 19, 2, 8, P.GBLUE["k"])
        k.r(wx, iy + 19, 2, 1, P.GBLUE["l"])
    tr(k, ix + 59, iy + 2, "furnace.o2", P.CREAM_HI, 5, "c", bold=True)
    let(k, ix + 1, iy + 38, "—", P.SCR["A"], 9, "l", bold=True)   # 炉温待补数据槽
    tr(k, ix + 1, iy + 55, "furnace.cap1", P.GRAPHITE["l"], 4.5)
    tr(k, ix + 1, iy + 60, "furnace.cap2", P.GRAPHITE["l"], 4.5)
    # O₂ 罐 (ix+52, iy+11, 14, 38) + 数值由运行期画（DATA_TANK）
    return k


def art_spin_coater(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 70)
    tr(k, ix + 1, iy + 2, "spin.title", P.SCR["A"], 5, "l", bold=True)
    # 表盘 / 绿区 / 指针由运行期画（← RPM，限位 DATA_BAND_MIN/MAX）
    return k


def art_develop_station(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    plate(k, 92, 40, 30, 24, P.BRASS["l"], P.COPPER["d"], P.BRASS["h"], P.BRASS["m"], cut=1)
    tr(k, 107, 44, "develop.no_fe", P.INK, 6, "c", bold=True)
    tr(k, 107, 53, "develop.stress_only", P.INK_SUB, 5, "c")
    tr(k, 7, 84, "develop.cap0", P.GRAPHITE["d"], 5)
    ix, iy, iw, ih = P.window(k, 127, 23, 66, 70)
    tr(k, ix + 1, iy + 2, "develop.title", P.SCR["A"], 5, "l", bold=True)
    let(k, ix + 1, iy + 9, "NaOH", P.CYAN["c"], 4.5, "l", bold=True, mono=True)
    k.r(ix + 11, iy + 8, 9, 2, P.STEEL["l"])
    k.r(ix + 14, iy + 10, 3, 3, P.STEEL["h"])
    k.r(ix + 15, iy + 13, 1, 2, P.CYAN["C"])
    # NaOH 罐 (ix+5, iy+17, 20, 38) + 数值由运行期画（DATA_TANK）
    tr(k, ix + 33, iy + 31, "develop.per_batch", P.GRAPHITE["l"], 4.5)
    tr(k, ix + 33, iy + 38, "develop.no_fluid", P.GRAPHITE["l"], 4.5)
    tr(k, ix + 1, iy + 57, "develop.cap1", P.GRAPHITE["l"], 4.5)
    return k


def art_etch_station(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 70)
    tr(k, ix + 1, iy + 2, "etch.title", P.SCR["A"], 5, "l", bold=True)
    P._plasma_chamber(k, ix, iy, [P.LCHEM["l"], P.LCHEM["h"], P.LCHEM["k"], P.SCR["A"]], "plates")
    tr(k, ix + 58, iy + 2, "etch.cl2", P.CREAM_HI, 5, "c", bold=True)
    tr(k, ix + 1, iy + 48, "etch.cap1", P.GRAPHITE["l"], 4.5)
    tr(k, ix + 1, iy + 54, "etch.cap2", P.GRAPHITE["l"], 4.5)
    tr(k, ix + 1, iy + 60, "etch.cap3", P.GRAPHITE["l"], 4.5)
    # Cl₂ 罐 (ix+51, iy+12, 14, 36) + 数值由运行期画（DATA_TANK）
    return k


def art_strip_station(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 70)
    tr(k, ix + 1, iy + 2, "strip.title", P.SCR["A"], 5, "l", bold=True)
    P._plasma_chamber(k, ix, iy, [P.CYAN["C"], P.CYAN["c"], P.GBLUE["l"], P.SCR["C"]], "shower")
    tr(k, ix + 58, iy + 2, "furnace.o2", P.CREAM_HI, 5, "c", bold=True)
    tr(k, ix + 1, iy + 48, "strip.cap1", P.GRAPHITE["l"], 4.5)
    tr(k, ix + 1, iy + 54, "strip.cap2", P.GRAPHITE["l"], 4.5)
    tr(k, ix + 1, iy + 60, "strip.cap3", P.GRAPHITE["l"], 4.5)
    # O₂ 罐 (ix+51, iy+12, 14, 36) + 数值由运行期画（DATA_TANK）
    return k


def art_inspect_station(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 70)
    tr(k, ix + 1, iy + 2, "inspect.scan", P.SCR["A"], 5, "l", bold=True)
    cx, cy = ix + 17, iy + 25
    P.disc(k, cx, cy, 16, P.INK)
    P.disc(k, cx, cy, 15, P.GBLUE["m"])
    P.ring(k, cx, cy, 15, P.GBLUE["l"], 1)
    for dy in range(-12, 13, 4):
        for dx in range(-12, 13, 4):
            if dx * dx + dy * dy <= 11 * 11:
                c = P.GBLUE["l"]
                if dx == 3 and dy == -1:
                    c = P.ALARM
                k.r(cx + dx, cy + dy, 3, 3, c)
    # 扫描线由运行期画（← 进度相位）
    k.r(ix + 17, iy + 9, 2, 4, P.COPPER["m"])
    k.r(ix + 35, iy + 8, 1, 44, P.GRAPHITE["d"])
    k.r(ix + 38, iy + 10, 3, 3, P.SCR["A"])
    let(k, ix + 43, iy + 9, "—", P.SCR["A"], 6, "l", bold=True, mono=True)   # 当前档位待补
    tr(k, ix + 38, iy + 19, "inspect.tier", P.GRAPHITE["l"], 4.5)
    tr(k, ix + 38, iy + 26, "inspect.defect", P.GRAPHITE["l"], 4.5)
    let(k, ix + 38, iy + 33, "10/6/3/1μm", P.GRAPHITE["l"], 4.5, mono=True)
    k.r(ix + 1, iy + 41, 66, 1, P.GRAPHITE["d"])
    k.r(ix + 35, iy + 44, 1, 20, P.GRAPHITE["d"])
    tr(k, ix + 2, iy + 45, "inspect.progress", P.CREAM_HI, 5, "l", bold=True)
    tr(k, ix + 39, iy + 45, "inspect.yield", P.CREAM_HI, 5, "l", bold=True)
    # 两条分栏读数条 (ix+2 / ix+39, iy+52, 28, 7) 由运行期画
    return k


def art_mask_writer(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    tr(k, 128, 23, "chip.label", P.COPPER["d"], 5, "l", bold=True)
    k.r(125, 28, 2, 4, P.COPPER["m"])
    # 芯片槽 (128, 30) 由运行期画（可交互黄铜亮框）
    # 耐久条 (152, 30, 49, 7) 与文本由运行期画（芯片物品耐久）
    ex, ey, ew, eh = P.window(k, 127, 46, 74, 22)
    let(k, ex + 1, ey + 1, "E-BEAM", P.SCR["A"], 4.5, "l", bold=True, mono=True)
    k.r(ex + 7, ey + 5, 6, 4, P.STEEL["h"])
    k.r(ex + 9, ey + 9, 2, 2, P.BRASS["l"])
    k.r(ex + 3, ey + 14, 16, 2, P.QUARTZ["l"])
    let(k, ex + ew - 1, ey + 4, "200 tick = 10 s", P.CREAM_HI, 4.5, "r", mono=True)
    let(k, ex + ew - 1, ey + 10, "64 FE/t · 12800", P.GRAPHITE["l"], 4.5, "r")
    # 电子束由运行期画（← PROGRESS 相位）
    tr(k, 131, 69, "chip.note1", P.GRAPHITE["d"], 5)
    tr(k, 131, 76, "chip.note2", P.GRAPHITE["d"], 5)
    # 4 档位按钮 (7 + i*29, 70, 27, 12) 由运行期自绘按钮
    return k


def art_sputter_station(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 66, 70)
    tr(k, ix + 1, iy + 2, "sputter.title", P.SCR["A"], 5, "l", bold=True)
    cx, cy, r = ix + 30, iy + 25, 17
    P.px_arc(k, cx, cy, r, 225, 495, P.STEEL["l"], 2)
    for v in range(0, 101, 20):
        import math
        a = math.radians(225 + v * 270.0 / 100.0)
        P.px_line(k, int(round(cx + (r - 3) * math.sin(a))), int(round(cy - (r - 3) * math.cos(a))),
                  int(round(cx + r * math.sin(a))), int(round(cy - r * math.cos(a))), P.CREAM_HI, 1)
    import math
    a = math.radians(225 + 8 * 270.0 / 100.0)
    P.px_line(k, cx, cy, int(round(cx + 13 * math.sin(a))), int(round(cy - 13 * math.cos(a))), P.SCR["A"], 2)
    P.disc(k, cx, cy, 3, P.INK)
    P.disc(k, cx, cy, 2, P.COPPER["l"])
    let(k, ix + 30, iy + 36, "—", P.SCR["A"], 6, "c", bold=True, mono=True)   # 真空待补数据槽
    tr(k, ix + 30, iy + 42, "sputter.vacuum", P.GRAPHITE["l"], 4.5, "c")
    k.r(ix + 8, iy + 51, 44, 1, P.GRAPHITE["d"])
    # 三靶位转盘圆盘 / 标签由运行期画（← RPM）
    return k


def art_pellicle_station(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 70)
    tr(k, ix + 1, iy + 2, "pellicle.title", P.SCR["A"], 5, "l", bold=True)
    # 薄膜带（静态）
    k.r(ix + 25, iy + 30, 20, 2, P.CREAM["l"])
    k.r(ix + 25, iy + 30, 20, 1, P.CREAM["h"])
    k.r(ix + 34, iy + 32, 2, 9, P.CREAM["l"])
    # 压框 + 掩模
    k.r(ix + 22, iy + 41, 28, 13, P.INK)
    k.r(ix + 23, iy + 42, 26, 11, P.QUARTZ["l"])
    k.r(ix + 26, iy + 44, 20, 7, P.GBLUE["d"])
    P.px_poly(k, [(ix + 23, iy + 41), (ix + 27, iy + 41), (ix + 23, iy + 45)], P.BRASS["l"])
    P.px_poly(k, [(ix + 49, iy + 41), (ix + 45, iy + 41), (ix + 49, iy + 45)], P.BRASS["l"])
    tr(k, ix + 1, iy + 55, "pellicle.cap1", P.GRAPHITE["l"], 4.5)
    tr(k, ix + 1, iy + 60, "pellicle.cap2", P.GRAPHITE["l"], 4.5)
    # 供膜卷 / 收卷双辊由运行期画（← RPM）
    return k


def art_die_attacher(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 70)
    tr(k, ix + 1, iy + 2, "die.title", P.SCR["A"], 5, "l", bold=True)
    k.r(ix + 3, iy + 17, 62, 4, P.INK)
    k.r(ix + 4, iy + 18, 60, 2, P.STEEL["l"])
    for gx in range(ix + 8, ix + 64, 6):
        k.r(gx, iy + 18, 1, 2, P.STEEL["e"])
    car_x = ix + 4 + int(round(0.625 * 52))
    k.r(car_x, iy + 14, 10, 10, P.INK)
    k.r(car_x + 1, iy + 15, 8, 8, P.COPPER["l"])
    k.r(car_x + 1, iy + 15, 8, 1, P.COPPER["h"])
    k.r(car_x + 4, iy + 24, 2, 9, P.STEEL["h"])
    k.r(car_x + 1, iy + 33, 8, 8, P.INK)
    k.r(car_x + 2, iy + 34, 6, 6, P.BRASS["l"])
    k.r(car_x + 3, iy + 41, 4, 2, P.BRASS["m"])
    k.r(ix + 6, iy + 48, 36, 7, P.INK)
    k.r(ix + 7, iy + 49, 34, 5, P.STEEL["d"])
    for gx in (ix + 10, ix + 18, ix + 26):
        k.r(gx, iy + 50, 4, 3, P.GBLUE["l"])
    tr(k, ix + 24, iy + 57, "die.table", P.GRAPHITE["l"], 4.5, "c")
    let(k, ix + iw - 1, iy + 8, "X —", P.SCR["A"], 4.5, "r", mono=True)
    let(k, ix + iw - 1, iy + 14, "Z —", P.SCR["A"], 4.5, "r", mono=True)
    return k


def art_wire_bonder(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 70)
    tr(k, ix + 1, iy + 2, "wire.title", P.SCR["A"], 5, "l", bold=True)
    sx, sy = ix + 52, iy + 14
    P.disc(k, sx, sy, 8, P.INK)
    P.disc(k, sx, sy, 7, P.BRASS["l"])
    P.ring(k, sx, sy, 4, P.BRASS["m"], 1)
    P.disc(k, sx, sy, 2, P.INK)
    k.r(ix + 3, iy + 24, 42, 3, P.INK)
    k.r(ix + 4, iy + 25, 40, 1, P.STEEL["l"])
    ax = ix + 4 + int(round(0.667 * 34))
    k.r(ax, iy + 20, 8, 10, P.INK)
    k.r(ax + 1, iy + 21, 6, 8, P.COPPER["l"])
    P.px_line(k, sx - 8, sy + 1, ax + 4, iy + 21, P.BRASS["h"], 1)
    k.r(ax + 3, iy + 30, 2, 8, P.STEEL["h"])
    k.r(ax + 3, iy + 38, 2, 2, P.BRASS["l"])
    k.r(ix + 8, iy + 47, 34, 8, P.INK)
    k.r(ix + 9, iy + 48, 32, 6, P.HOT["2"])
    k.r(ix + 9, iy + 48, 32, 2, P.HOT["3"])
    k.r(ix + 17, iy + 45, 6, 3, P.GBLUE["l"])
    P.px_line(k, ax + 4, iy + 40, ix + 20, iy + 45, P.BRASS["h"], 1)
    let(k, ix + iw - 1, iy + 26, "X —", P.SCR["A"], 4.5, "r", mono=True)
    let(k, ix + iw - 1, iy + 32, "Z —", P.SCR["A"], 4.5, "r", mono=True)
    tr(k, ix + 1, iy + 57, "wire.gold", P.GRAPHITE["l"], 4.5, "l")
    let(k, ix + iw - 1, iy + 57, "—", P.GRAPHITE["l"], 4.5, "r")
    tr(k, ix + 1, iy + 62, "wire.stage", P.GRAPHITE["l"], 4.5)
    return k


def art_package_station(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 70)
    tr(k, ix + 1, iy + 2, "package.title", P.SCR["A"], 5, "l", bold=True)
    k.r(ix + 4, iy + 11, 58, 5, P.INK)
    k.r(ix + 5, iy + 12, 56, 3, P.OLIVE["l"])
    k.r(ix + 4, iy + 16, 4, 38, P.INK)
    k.r(ix + 5, iy + 16, 2, 38, P.OLIVE["l"])
    k.r(ix + 58, iy + 16, 4, 38, P.INK)
    k.r(ix + 59, iy + 16, 2, 38, P.OLIVE["l"])
    for px_ in (ix + 17, ix + 41):
        k.r(px_, iy + 16, 6, 9, P.INK)
        k.r(px_ + 1, iy + 17, 4, 7, P.STEEL["h"])
        k.r(px_ + 2, iy + 25, 2, 6, P.STEEL["l"])
    k.r(ix + 10, iy + 31, 44, 5, P.INK)
    k.r(ix + 11, iy + 32, 42, 3, P.STEEL["h"])
    k.r(ix + 17, iy + 36, 30, 7, P.INK)
    k.r(ix + 18, iy + 37, 28, 5, P.GRAPHITE["l"])
    k.r(ix + 29, iy + 37, 6, 4, P.GBLUE["l"])
    k.r(ix + 10, iy + 43, 44, 5, P.INK)
    k.r(ix + 11, iy + 44, 42, 3, P.HOT["3"])
    k.r(ix + 11, iy + 44, 42, 1, P.HOT["4"])
    k.r(ix + 14, iy + 47, 36, 2, P.HOT["2"])
    tr(k, ix + 1, iy + 49, "package.cyl", P.SCR["A"], 5, "l", bold=True)
    tr(k, ix + 1, iy + 54, "package.hot", P.GRAPHITE["l"], 4.5)
    tr(k, ix + 1, iy + 58, "package.hopper", P.GRAPHITE["l"], 4.5)
    return k


def art_tester(m, d):
    k, fin, uw = base_art(m, d)
    slot_labels(k)
    ix, iy, iw, ih = P.window(k, 127, 23, 74, 70)
    tr(k, ix + 1, iy + 2, "tester.title", P.SCR["A"], 5, "l", bold=True)
    k.r(ix + 10, iy + 11, 30, 4, P.INK)
    k.r(ix + 11, iy + 12, 28, 2, P.STEEL["h"])
    for nx in range(ix + 15, ix + 36, 5):
        P.px_line(k, nx, iy + 16, nx, iy + 22, P.BRASS["l"], 1)
    k.r(ix + 13, iy + 23, 28, 14, P.INK)
    k.r(ix + 14, iy + 24, 26, 12, P.GRAPHITE["l"])
    k.r(ix + 21, iy + 27, 9, 6, P.GBLUE["l"])
    P.disc(k, ix + 5, iy + 29, 3, P.INK)
    P.disc(k, ix + 5, iy + 29, 2, P.SCR["G"])
    let(k, ix + 9, iy + 34, "PASS", P.CREAM_HI, 4, "c", bold=True, mono=True)
    P.disc(k, ix + 62, iy + 29, 3, P.INK)
    P.disc(k, ix + 62, iy + 29, 2, P.ALARM)
    let(k, ix + 58, iy + 34, "FAIL", P.CREAM_HI, 4, "c", bold=True, mono=True)
    # 进度 / 良品率两条读数条 (ix+1, iy+42 / iy+51, 66, 7) 由运行期画
    tr(k, ix + 1, iy + 59, "tester.cap", P.GRAPHITE["l"], 4.5)
    return k


ART_BUILDERS = {
    "zone_refiner": art_zone_refiner, "crystal_puller": art_crystal_puller,
    "arc_furnace": art_arc_furnace, "wafer_saw": art_wafer_saw, "polisher": art_polisher,
    "clean_station": art_clean_station, "furnace_station": art_furnace_station,
    "spin_coater": art_spin_coater, "develop_station": art_develop_station,
    "etch_station": art_etch_station, "strip_station": art_strip_station,
    "inspect_station": art_inspect_station, "mask_writer": art_mask_writer,
    "sputter_station": art_sputter_station, "pellicle_station": art_pellicle_station,
    "die_attacher": art_die_attacher, "wire_bonder": art_wire_bonder,
    "package_station": art_package_station, "tester": art_tester,
}


def argb(hexv):
    h = hexv.lstrip("#")
    return "ff" + h.lower()


def encode_ops(ops):
    """[r op] → 'r,x,y,w,h,argb'; [t op] → 't,x10,y,argb,size10,flags,textIdx' 与 texts 表。"""
    texts = []
    lines = []
    for o in ops:
        if o[0] == "r":
            lines.append("r,%d,%d,%d,%d,%s" % (o[1], o[2], o[3], o[4], argb(o[5])))
        elif o[0] == "t":
            x10 = int(round(o[1] * 10))
            flags = o[6] | (o[7] << 2)
            size10 = int(round(o[5] * 10))
            texts.append(o[3])
            lines.append("t,%d,%d,%s,%d,%d,%d" % (x10, o[2], argb(o[4]), size10, flags,
                                                 len(texts) - 1))
        else:
            raise ValueError("unexpected op %r" % (o,))
    return lines, texts


def footer_layout(m, uw):
    """与预览 draw_buttons 同一布局（面板相对坐标），返回 rects/pad/activeIndex/outIndex。"""
    foot = list(m.get("foot") or [])
    if not foot:
        return [], 0, 0, -1
    # 找到「输出 / 取出产物」样式项；没有则把最后一项换成「取出全部产物」（真实协议按钮）
    out_idx = -1
    for i, t in enumerate(foot):
        if t in ("输出", "取出产物"):
            out_idx = i
            break
    labels = [p_[0] for p_ in foot]
    if out_idx < 0:
        out_idx = len(foot) - 1
        labels[out_idx] = "__TAKE__"
    w = uw - 14
    pad, gap = 3, 2
    ws = []
    for pad_, gap_ in ((5, 3), (4, 2), (3, 2)):
        ws = [P.tw(t, 6) + pad_ * 2 + (6 if i == 0 else 0) for i, t in enumerate(labels)]
        if sum(ws) + gap_ * (len(labels) - 1) <= w:
            pad, gap = pad_, gap_
            break
    rects = []
    bx = 7
    for i, bw in enumerate(ws):
        rects.append((bx, P.BTN_Y, int(round(bw)), 13))
        bx += int(round(bw)) + gap
    return rects, pad, out_idx


def footer_keys(m):
    foot = list(m.get("foot") or [])
    keys = []
    for t in foot:
        if t in FOOT_KEY:
            keys.append(K(FOOT_KEY[t]))
        else:
            keys.append(PREFIX + "foot.unknown")
    # 与 footer_layout 一致的「换成取出产物」规则
    out_idx = -1
    for i, t in enumerate(foot):
        if t in ("输出", "取出产物"):
            out_idx = i
            break
    if out_idx < 0 and foot:
        keys[-1] = K("take_output")
    return keys


def chips_keys(m):
    return [K(CHIP_KEY[c["txt"]]) for c in (m.get("chips") or [])]


def check_keys():
    miss_zh, miss_en = [], []
    for path, keys, miss in ((os.path.join(LANG_DIR, "zh_cn.json"), NEW_ZH, miss_zh),
                             (os.path.join(LANG_DIR, "en_us.json"), NEW_EN, miss_en)):
        with open(path, encoding="utf-8") as f:
            cur = json.load(f)
        for sub in keys:
            full = PREFIX + sub
            if full not in cur:
                miss.append(full)
    if miss_zh or miss_en:
        raise AssertionError("语言键缺失（先在 zh_cn.json / en_us.json 补上）:\n  zh: %s\n  en: %s"
                             % (miss_zh, miss_en))


def java_escape(s):
    return s.replace("\\", "\\\\").replace("\"", "\\\"")


def generate():
    load_lang_names()
    blocks = []
    all_rects = 0
    for mid in STATIONS19:
        m = P.MACHINES[mid]
        d = P.DESIGN[mid]
        kit = ART_BUILDERS[mid](m, d)
        assert kit.w == d["uw"] and kit.h == P.PANEL_H
        lines, texts = encode_ops(kit.ops)
        all_rects += sum(1 for ln in lines if ln.startswith("r,"))
        rect_blob = "\\n".join(lines)
        if len(rect_blob.encode("utf-8")) > 60000:
            raise AssertionError("%s art blob too large: %d" % (mid, len(rect_blob)))
        text_arr = ", ".join("\"%s\"" % java_escape(t) for t in texts)
        foot_rects, foot_pad, foot_out = footer_layout(m, d["uw"])
        fret = ", ".join("%d, %d, %d, %d" % r for r in foot_rects)
        fkeys = ", ".join("\"%s\"" % k for k in footer_keys(m))
        ckeys = ", ".join("\"%s\"" % k for k in chips_keys(m))
        fin = P.FIN[d["fin"]]
        fin_cols = ", ".join("0xFF" + fin[s].lstrip("#").upper() for s in ("k", "e", "h", "d", "l", "m"))
        _rpm, rpm_max = P._rpm_pair(m)
        blocks.append(
            "    static {\n"
            "        put(\"%s\", %d, %d,\n"
            "            \"%s\",\n"
            "            new String[] {%s},\n"
            "            new String[] {%s},\n"
            "            new int[] {%s}, %d, %d,\n"
            "            new String[] {%s},\n"
            "            new int[] {%s}, %d);\n"
            "    }\n"
            % (mid, d["uw"], len(texts), rect_blob, text_arr, fkeys, fret, foot_pad, foot_out, ckeys,
               fin_cols, int(round(rpm_max))))
    out = HEADER + "\n".join(blocks) + FOOTER
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    print("gen_machine_gui_art: 19 工位静态美术已生成")
    print("  -> %s" % os.path.relpath(OUT_PATH, ROOT))
    print("  size: %.1f KB · rect ops: %d" % (os.path.getsize(OUT_PATH) / 1024.0, all_rects))


HEADER = r'''/*
 * Unit Operations -- 机械动力：工法
 * Copyright (c) 2026 Wolkenadler. All Rights Reserved.
 * 许可范围见工程根目录的 LICENSE（All Rights Reserved）。
 */

package com.rog.unit_operations.client.gui;

import com.rog.unit_operations.block.StationKind;

import java.util.HashMap;
import java.util.Map;

/**
 * <b>19 个 ProcessStation 工位的静态美术数据（生成文件，勿手改）</b>。
 *
 * <p>来源：{@code 工具/gen_machine_gui_art.py}（读已拍板的预览生成器
 * {@code 工具/gen_machine_gui_preview.py} 的色板 / 几何）。重跑生成器即可幂等重建本文件。
 *
 * <h2>op 编码</h2>
 * <ul>
 *   <li>{@code r,x,y,w,h,aarrggbb} —— 纯色矩形；</li>
 *   <li>{@code t,x10,y,aarrggbb,size10,flags,textIdx} —— 文本；flags bit0 粗体 / bit1 等宽 /
 *       bit2-3 对齐（0 左 / 1 中 / 2 右）；文本以 {@code @} 开头 = 语言键
 *       （{@code Component.translatable}），否则为字面量（纯 ASCII 装饰字 / 占位 {@code —}）。</li>
 * </ul>
 * <p>本文件只含**静态装饰**：槽位井、动态读条 / 液罐、状态行、故障 chips、底部按钮与所有动画
 * 都在 {@code ProcessStationScreen} 里按真实 {@code ContainerData} / 物品绘制。
 */
public final class StationGuiArt {

    private StationGuiArt() {
    }

    /** 一台工位的静态美术。 */
    public static final class Art {
        /** 解码后的 op 流：RECT = [0,x,y,w,h,argb]；TEXT = [1,x10,y,argb,size10,flags,textIdx]。 */
        public final int[] ops;
        public final int width;
        public final String[] texts;
        public final String[] footKeys;
        /** 底部按钮矩形：每项 4 int（x,y,w,h，面板相对）。 */
        public final int[] footRects;
        public final int footPad;
        public final int footOutIndex;
        public final String[] chipKeys;
        /** 搪瓷饰面六档色：k / e / h / d / l / m。 */
        public final int finK;
        public final int finE;
        public final int finH;
        public final int finD;
        public final int finL;
        public final int finM;
        /** 预览里该台应力条的量程上限（只作显示比例尺，不是仿真值）。 */
        public final int rpmMax;

        Art(int width, String opsBlob, String[] texts, String[] footKeys, int[] footRects,
            int footPad, int footOutIndex, String[] chipKeys, int[] finCols, int rpmMax) {
            this.width = width;
            this.texts = texts;
            this.footKeys = footKeys;
            this.footRects = footRects;
            this.footPad = footPad;
            this.footOutIndex = footOutIndex;
            this.chipKeys = chipKeys;
            this.finK = finCols[0];
            this.finE = finCols[1];
            this.finH = finCols[2];
            this.finD = finCols[3];
            this.finL = finCols[4];
            this.finM = finCols[5];
            this.rpmMax = rpmMax;
            this.ops = decode(opsBlob);
        }

        private static int[] decode(String blob) {
            String[] lines = blob.split("\\n");
            int[] tmp = new int[lines.length * 7];
            int n = 0;
            for (String ln : lines) {
                if (ln.isEmpty()) {
                    continue;
                }
                String[] p = ln.split(",");
                if ("r".equals(p[0])) {
                    tmp[n++] = 0;
                    tmp[n++] = Integer.parseInt(p[1]);
                    tmp[n++] = Integer.parseInt(p[2]);
                    tmp[n++] = Integer.parseInt(p[3]);
                    tmp[n++] = Integer.parseInt(p[4]);
                    tmp[n++] = (int) Long.parseLong(p[5], 16);
                } else {
                    tmp[n++] = 1;
                    tmp[n++] = Integer.parseInt(p[1]);
                    tmp[n++] = Integer.parseInt(p[2]);
                    tmp[n++] = (int) Long.parseLong(p[3], 16);
                    tmp[n++] = Integer.parseInt(p[4]);
                    tmp[n++] = Integer.parseInt(p[5]);
                    tmp[n++] = Integer.parseInt(p[6]);
                }
            }
            int[] out = new int[n];
            System.arraycopy(tmp, 0, out, 0, n);
            return out;
        }
    }

    private static final Map<String, Art> ARTS = new HashMap<>();

    private static void put(String id, int width, int textCount, String opsBlob, String[] texts,
                            String[] footKeys, int[] footRects, int footPad, int footOutIndex,
                            String[] chipKeys, int[] finCols, int rpmMax) {
        ARTS.put(id, new Art(width, opsBlob, texts, footKeys, footRects,
                footPad, footOutIndex, chipKeys, finCols, rpmMax));
    }

    /** @return 该工位的静态美术；未知种类回退到 208 宽的空面板 */
    public static Art of(StationKind kind) {
        if (kind != null) {
            Art art = ARTS.get(kind.blockId());
            if (art != null) {
                return art;
            }
        }
        return ARTS.get("wafer_saw");
    }

'''

FOOTER = r'''}
'''


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    check_keys()
    generate()


if __name__ == "__main__":
    main()
