#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
稀土提纯线 · 机器与配方（务实 v1 · 已实装数据）生成器
=====================================================
输出：预览/稀土提纯线/index.html（自包含单文件，双击 file:// 可开）

本页只做一件事：把稀土提纯线「实际实装的机器 + 配方 JSON + 工序 + 动力」合并成一张预览。
不展示矿石世界生成 / 密度 / 群系 / Y 范围；不与矿物生成页混写。

事实来源（以磁盘代码 / JSON 为准，本脚本运行时读取）：
  src/main/resources/data/unit_operations/recipe/re_*.json
  .../electrolytic_neodymium.json  .../rock_polish_wafer_ceria.json  .../ndfeb_*.json
  src/main/resources/assets/unit_operations/{models,blockstates,textures}（已实装模型/贴图）
  src/main/java/... MagneticPressBalance / ElectrolysisBalance / StationBalance
  已实装数据：jar 5a0b6620… / 构建 14164·0；本页未实机截图（3D 用真实模型体素在线渲染）。

硬口径：
  * 已实装机器 = magnetic_press / electrolysis_pool / chemistry_pool / 抛光工位；
    压滤走板框压滤机 filter_press（3×2×3 正式多方块，机器配方 re_filter_press；旧过渡 Create 压机 + 工作盆与压滤头均已退役）。
  * 自定义 1×1×2 压滤机 = 已退役；3×3×2 熔盐电解槽 / N=3-8 萃取塔 = 大型机器待定（设计保留）→ 进「退役 / 大型机器待定」。
  * 数值：能照 JSON 的照 JSON；代码里的占位值明确标 TODO。

唯一写口：本脚本只写 预览/稀土提纯线/index.html 与 预览/稀土提纯线/staging/。
跑法：cd 工具 && python gen_re_preview.py
"""

import base64
import hashlib
import json
import os
import shutil
import sys

from PIL import Image

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RECIPE_DIR = os.path.join(ROOT, "src", "main", "resources", "data", "unit_operations", "recipe")
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "unit_operations")
OUT_DIR = os.path.join(ROOT, "预览", "稀土提纯线")
OUT_PATH = os.path.join(OUT_DIR, "index.html")
STAGING = os.path.join(OUT_DIR, "staging")
STAGING_ASSETS = os.path.join(STAGING, "assets", "unit_operations")

# 已实装数据标记（页头状态用；不改任何代码/资源）
JAR = "5a0b6620…"
BUILD = "14164·0"


def load_json(path):
    if not os.path.isfile(path):
        sys.exit("缺少数据源：%s" % path)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ── 实际配方 JSON（运行时读取；本页配方表/卡片全部由这些文件生成）──────────────
RECIPE_FILES = [
    "re_crush_monazite", "re_crush_bastnasite",
    "re_bastnasite_roast", "re_monazite_caustic", "re_monazite_dissolve", "re_bastnasite_acid",
    "re_filter_press",
    "re_purify_filtrate", "re_sulfate_purified",
    # 2026-11-23 真实两级 SX（替换旧的一步 re_extract_basin）
    "re_extract_load", "re_extract_strip",
    # P507 真实前驱体 + 再生 + 辅料
    "pcl3_synthesis", "p507_synthesis", "p507_regen",
    "filter_cloth", "molten_salt",
    "electrolytic_neodymium", "rock_polish_wafer_ceria",
    "ndfeb_alloy", "ndfeb_powder", "ndfeb_press_green", "ndfeb_sinter",
]
RECIPES = {}
for _rid in RECIPE_FILES:
    RECIPES[_rid] = load_json(os.path.join(RECIPE_DIR, _rid + ".json"))


# ── 物品 / 流体中文名（取自 assets/.../lang/zh_cn.json，避免与游戏内脱节）─────
DISPLAY = {
    "cerium_oxide": "CeO₂",
    "neodymium_oxide": "Nd₂O₃",
    "lanthanum_oxide": "La₂O₃",
}
ITEM_CN = {
    "monazite": "独居石矿", "bastnasite": "氟碳铈矿",
    "crushed_monazite": "独居石粗矿", "crushed_bastnasite": "氟碳铈矿粗矿",
    "rare_earth_hydroxide": "稀土氢氧化物", "roasted_bastnasite": "焙烧氟碳铈矿", "rare_earth_sulfate": "稀土硫酸盐",
    "rare_earth_phosphor": "稀土荧光粉",
    "cerium_oxide": "氧化铈", "neodymium_oxide": "氧化钕", "lanthanum_oxide": "氧化镧",
    "neodymium_metal": "钕锭", "ndfeb_alloy": "钕铁硼合金", "ndfeb_powder": "钕铁硼粉",
    "ndfeb_green_compact": "钕铁硼生坯", "ndfeb_magnet": "钕铁硼磁体",
    "filter_cake": "滤饼", "filter_cloth": "滤布", "p507_extractant": "P507 萃取剂",
    "spent_extractant": "废萃取剂", "iron_slag": "铁渣",
    "silicon_wafer": "硅片", "polished_wafer": "抛光硅片",
    "fluorite_dust": "萤石粉", "phosphate_rock": "磷矿石", "borax_dust": "硼砂",
    "minecraft:iron_ingot": "铁锭",
}
FLUID_CN = {
    "unit_operations:rare_earth_leachate": "稀土浸出液",
    "unit_operations:rare_earth_filtrate": "稀土滤液",
    "unit_operations:rare_earth_purified": "稀土净化液",
    "unit_operations:sulfuric_acid": "硫酸",
    "unit_operations:sodium_hydroxide_solution": "氢氧化钠溶液",
    "unit_operations:molten_salt": "熔盐",
    "minecraft:water": "水",
}


def item_label(item_id):
    short = item_id.split(":")[-1]
    return DISPLAY.get(short) or ITEM_CN.get(item_id) or ITEM_CN.get(short) or short


def fluid_label(fluid_id):
    return FLUID_CN.get(fluid_id) or fluid_id.split(":")[-1]


def fmt_ing(ing):
    if "fluid" in ing:
        return "%s %s mB" % (fluid_label(ing["fluid"]), int(ing.get("amount", 0)))
    if "tag" in ing:
        return "阴极（标签 #%s）" % ing["tag"].split(":")[-1]
    name = item_label(ing.get("item", ""))
    if ing.get("count", 1) > 1:
        name += " ×%d" % ing["count"]
    return name


def fmt_res(r):
    rid = r.get("id") or r.get("item") or ""
    if "amount" in r:
        return "%s %d mB" % (fluid_label(rid), int(r["amount"]))
    name = item_label(rid)
    if r.get("chance"):
        name = "%d%% %s" % (int(round(r["chance"] * 100)), name)
    if r.get("count", 1) > 1:
        name += " ×%d" % r["count"]
    return name


def recipe_machine(r):
    t = r["type"]
    if t == "create:crushing":
        return "Create 粉碎轮"
    if t == "create:mixing":
        return "Create 工作盆（化学反应池）"
    if t == "create:compacting":
        return "板框压滤机 filter_press（3×2×3）"
    if t == "create:pressing":
        return "磁场压机"
    if t == "minecraft:blasting":
        return "鼓风（高炉 / 烧结）"
    if t == "unit_operations:electrolysis_refining":
        return "电解池"
    if t == "unit_operations:process_station":
        return "抛光工位"
    return t


def recipe_power(r):
    t = r["type"]
    if t == "create:mixing":
        return ["stress", "heat"] if r.get("heat_requirement") == "heated" else ["stress"]
    if t in ("create:crushing", "create:compacting"):
        return ["stress"]
    if t == "create:pressing":
        return ["stress", "fe"]
    if t == "minecraft:blasting":
        return ["heat"]
    if t == "unit_operations:electrolysis_refining":
        return ["fe"]
    if t == "unit_operations:process_station":
        return ["stress"]
    return []


def recipe_io(r):
    t = r["type"]
    if t == "unit_operations:electrolysis_refining":
        ins = [fmt_ing({"item": r["anode"]["item"]}),
               fmt_ing({"tag": r["cathode"]["tag"]}),
               "%s（电解液）" % fluid_label(r["electrolyte"]["fluid"])]
        outs = [item_label(r["products"]["deposit"]),
                "副产 " + item_label(r["products"]["spent_anode"])]
        return ins, outs
    if t == "unit_operations:process_station":
        ins = [fmt_ing({"item": x["item"]}) for x in r["ingredients"]]
        ins.append("%s 250 mB*" % fluid_label(r["fluid"]))
        return ins, [item_label(r["result"])]
    if t == "minecraft:blasting":
        return [fmt_ing(r["ingredient"])], [item_label(r["result"]["id"])]
    return ([fmt_ing(x) for x in r.get("ingredients", [])],
            [fmt_res(x) for x in r.get("results", [])])


def recipe_time(r):
    t = r["type"]
    if t == "unit_operations:electrolysis_refining":
        return "100 刻 · 64 FE/t（内核 ElectrolysisBalance）"
    if t == "unit_operations:process_station":
        return "140 刻 · 水 250 mB（StationBalance）"
    if t == "create:pressing":
        return "由 Create 压机周期决定（配置）"
    if t == "minecraft:blasting":
        return "%s 刻（cookingtime）" % r.get("cookingtime", "—")
    if "processing_time" in r:
        return "%d 刻（JSON）" % r["processing_time"]
    return "—"


def recipe_cond(r):
    t = r["type"]
    if t == "create:mixing" and r.get("heat_requirement") == "heated":
        return "加热工作盆"
    if t == "create:compacting":
        return "板框压滤机 filter_press"
    if t == "create:pressing":
        return "压机 + 线圈通电"
    if t == "minecraft:blasting":
        return "高炉 / 鼓风"
    if t == "unit_operations:electrolysis_refining":
        return "阳极 + 阴极 + 熔盐"
    if t == "unit_operations:process_station":
        return "抛光工位 + 水"
    if t == "create:crushing":
        return "粉碎轮"
    return "—"


def recipe_note(rid):
    return {
        "ndfeb_press_green": "应力 8 SU / 500 FE 每次压制 = 占位 TODO（MagneticPressBalance）",
        "electrolytic_neodymium": "需池下烈焰人 ≥KINDLED（heat_requirement）；时间/FE 由内核决定",
        "rock_polish_wafer_ceria": "水量/耗时由 StationBalance 决定，JSON 只写身份",
        "re_extract_load": "NaOH 皂化 P507 → 负载萃取剂；无热；为反萃段准备有机相",
        "re_extract_strip": "硫酸反萃；4 产出 = Ce + 60% Nd + 50% La + spent；荧光粉移出（4 产出上限）",
        "pcl3_synthesis": "磷矿 + 煤 + 氯气 → PCl₃；真实有机磷前驱体（煤代焦，配比是游戏量级）",
        "p507_synthesis": "PCl₃ + 乙醇 + 苯 → P507；乙醇代 2-乙基己醇、苯代煤油（缺前驱体简化）",
        "p507_regen": "spent + NaOH → P507；1:1 无降解（TODO：真实 P507 会缓慢降解）",
        "filter_cloth": "5 线 + 1 羊毛 → 2；真实滤布是合成纤维机织布的简化",
        "molten_salt": "2 盐 + 加热 → 1000 mB；钕电解液；盐浴闭环保留 TODO",
        "re_filter_press": "矿浆/滤液走压滤机流体口，滤布/滤饼走物品口（3×2×3 多方块）",
    }.get(rid, "")


# ────────────────────────────────────────────────────────────────────────────
# 基础工具
# ────────────────────────────────────────────────────────────────────────────

def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def code(s):
    return "<code>%s</code>" % esc(s)


def pill(status):
    labels = {
        "live": "已存在",
        "design": "设计稿",
        "spec": "规格初版",
        "tune": "待调",
    }
    return '<span class="pill %s">%s</span>' % (status, labels[status])


# ────────────────────────────────────────────────────────────────────────────
# 等轴测体素 SVG
# ────────────────────────────────────────────────────────────────────────────

SQ3 = 0.8660254037844386

# 机器材质（顶 / 右 / 左）
STEEL = ("#9a9488", "#777168", "#5c574f")
STEEL_D = ("#6b665e", "#514d46", "#3d3a34")
DARK = ("#423d36", "#302c27", "#24211d")
COPPER = ("#c98a4a", "#a9662f", "#8a4f22")
PLATE = ("#b8ae9c", "#968c7c", "#77705f")
GLASS = ("#8fb8b1", "#6f9a94", "#587f7a")
FE = ("#6f9fd0", "#4a86c8", "#355f92")
FLUID = ("#73b3b3", "#4f9f9f", "#3a7777")
ITEM = ("#d07a3a", "#C4602A", "#96481E")
HEAT = ("#c8773e", "#96481E", "#6f3416")
STRESS = ("#c98a4a", "#b5763a", "#8a4f22")


def iso(x, y, z, s):
    return ((x - y) * SQ3 * s, (x + y) * 0.5 * s - z * s)


class Scene:
    """顺序绘制：调用顺序就是画家顺序；端口/标签最后调用。"""

    def __init__(self, s):
        self.s = s
        self.parts = []
        self.pts = []

    def _poly(self, pts, fill, stroke="#241f1b", sw=0.6, opacity=None):
        self.pts.extend(pts)
        p = " ".join("%.2f,%.2f" % (x, y) for x, y in pts)
        op = "" if opacity is None else ' opacity="%s"' % opacity
        return ('<polygon points="%s" fill="%s" stroke="%s" stroke-width="%s" '
                'stroke-linejoin="round"%s/>' % (p, fill, stroke, sw, op))

    def ground(self, cx, cy, rx, ry):
        sx, sy = iso(cx, cy, 0, self.s)
        self.pts.extend([(sx - rx, sy - ry), (sx + rx, sy + ry)])
        self.parts.append(
            '<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="#000" opacity="0.22"/>'
            % (sx, sy, rx, ry))

    def box(self, x, y, z, w, d, h, mat, stroke="#241f1b", sw=0.6, opacity=None):
        top, right, left = mat
        s = self.s
        P = lambda X, Y, Z: iso(X, Y, Z, s)
        lf = [P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)]
        rf = [P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)]
        tf = [P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)]
        self.parts.append(self._poly(lf, left, stroke, sw, opacity))
        self.parts.append(self._poly(rf, right, stroke, sw, opacity))
        self.parts.append(self._poly(tf, top, stroke, sw, opacity))

    def plate_y(self, x0, x1, y, z0, z1, fill, stroke="#1b1712", sw=0.45):
        s = self.s
        pts = [iso(x0, y, z0, s), iso(x1, y, z0, s),
               iso(x1, y, z1, s), iso(x0, y, z1, s)]
        self.parts.append(self._poly(pts, fill, stroke, sw))

    def plate_x(self, x, y0, y1, z0, z1, fill, stroke="#1b1712", sw=0.45):
        s = self.s
        pts = [iso(x, y0, z0, s), iso(x, y1, z0, s),
               iso(x, y1, z1, s), iso(x, y0, z1, s)]
        self.parts.append(self._poly(pts, fill, stroke, sw))

    def plate_z(self, x0, x1, y0, y1, z, fill, stroke="#1b1712", sw=0.45):
        s = self.s
        pts = [iso(x0, y0, z, s), iso(x1, y0, z, s),
               iso(x1, y1, z, s), iso(x0, y1, z, s)]
        self.parts.append(self._poly(pts, fill, stroke, sw))

    def label(self, x, y, z, text, fill="#f2eadc", size=8.5, anchor="middle"):
        sx, sy = iso(x, y, z, self.s)
        self.pts.extend([(sx - 32, sy - size), (sx + 32, sy + size)])
        self.parts.append(
            '<text x="%.2f" y="%.2f" font-size="%s" fill="%s" text-anchor="%s" '
            'dominant-baseline="middle" font-family="Noto Sans SC, Microsoft YaHei, sans-serif" '
            'font-weight="600" paint-order="stroke" stroke="#1c1a17" stroke-width="2.2">%s</text>'
            % (sx, sy, size, fill, anchor, esc(text)))

    def render(self, title, pad=10):
        if not self.pts:
            return ""
        xs = [p[0] for p in self.pts]
        ys = [p[1] for p in self.pts]
        minx, maxx = min(xs) - pad, max(xs) + pad
        miny, maxy = min(ys) - pad, max(ys) + pad
        return ('<svg viewBox="%.1f %.1f %.1f %.1f" role="img" aria-label="%s">'
                '<title>%s</title>%s</svg>'
                % (minx, miny, maxx - minx, maxy - miny,
                   esc(title), esc(title), "".join(self.parts)))


def svg_filter_press():
    """压滤机：单方块 1×1 占地，高模型；沿 x 轴排滤板。"""
    s = 58
    sc = Scene(s)
    sc.ground(0.5, 0.5, 30, 11)
    sc.box(0, 0, 0, 1, 1, 0.16, STEEL_D)                 # 底座
    sc.box(0.04, 0.05, 0.16, 0.14, 0.90, 1.34, STEEL)    # 左端架
    # 滤板组
    for i in range(7):
        x = 0.235 + i * 0.076
        sc.box(x, 0.12, 0.22, 0.038, 0.76, 1.16, PLATE, sw=0.4)
    sc.box(0.82, 0.05, 0.16, 0.14, 0.90, 1.34, STEEL)    # 右端架（在前）
    sc.box(0.04, 0.05, 1.50, 0.92, 0.90, 0.12, STEEL_D)  # 顶梁
    sc.box(0.34, 0.35, 1.62, 0.32, 0.30, 0.30, COPPER)   # 液压缸
    sc.box(0.44, 0.45, 1.92, 0.12, 0.10, 0.16, STEEL_D)  # 活塞头
    # 端口
    sc.plate_z(0.05, 0.12, 0.22, 0.52, 1.505, FLUID[1])  # 浆料·流体
    sc.plate_z(0.13, 0.20, 0.22, 0.52, 1.505, ITEM[1])   # 浆料·物品
    sc.plate_y(0.08, 0.26, 1.0, 0.035, 0.135, STRESS[1]) # 应力
    sc.plate_y(0.55, 0.73, 1.0, 0.035, 0.135, FLUID[1])  # 滤液
    sc.plate_y(0.84, 0.94, 0.95, 0.34, 0.66, ITEM[1])    # 滤饼
    return sc.render("压滤机 · 单方块高模型")


def svg_tower(n):
    """萃取分离塔：3×3×N，N=3..8；高度=级数。"""
    s = 17
    sc = Scene(s)
    sc.ground(1.5, 1.5, 47, 16)
    base = 0.55
    sc.box(0, 0, 0, 3, 3, base, STEEL_D)                  # 基座
    # 正面底部控制器 + 端口
    sc.plate_y(1.08, 2.00, 3.0, 0.08, 0.47, "#14110e")
    sc.plate_y(1.16, 1.92, 2.995, 0.13, 0.41, "#3a2414")
    sc.plate_y(1.24, 1.84, 2.992, 0.17, 0.37, "#C4602A")
    # 底座正面结构格：独立应力接口（铜色 4×4 轴孔/端子，进蓝图）
    sc.plate_y(0.12, 0.88, 3.0, 0.08, 0.50, STRESS[1])
    sc.plate_y(0.36, 0.64, 3.001, 0.21, 0.38, "#1b1712")
    sc.plate_y(0.44, 0.56, 3.002, 0.26, 0.33, "#C4602A")
    sc.label(0.50, 3.08, 0.38, "应力", fill="#e5b07a", size=5)
    sc.plate_y(2.10, 2.50, 3.0, 0.08, 0.42, FLUID[1])    # 酸洗再生
    z = base
    for i in range(n):
        # 中心搅拌轴（先画，玻璃罩会压一层透明）
        sc.box(1.40, 1.40, z + 0.03, 0.20, 0.20, 0.90, COPPER, sw=0.35)
        sc.box(1.18, 1.44, z + 0.34, 0.64, 0.10, 0.06, COPPER, sw=0.3)
        sc.box(1.44, 1.18, z + 0.62, 0.10, 0.64, 0.06, COPPER, sw=0.3)
        # 玻璃观察段
        sc.box(0.16, 0.16, z + 0.06, 2.68, 2.68, 0.86, GLASS,
               stroke="#a9c7c0", sw=0.5, opacity=0.30)
        # 四角结构柱
        for cx, cy in ((0.02, 0.02), (2.73, 0.02), (0.02, 2.73), (2.73, 2.73)):
            sc.box(cx, cy, z, 0.25, 0.25, 0.98, STEEL_D, sw=0.45)
        # 级间隔板
        sc.box(0.04, 0.04, z + 0.94, 2.92, 2.92, 0.07, STEEL, sw=0.4)
        z += 1.0
    # 顶盖
    sc.box(0, 0, z, 3, 3, 0.28, STEEL_D)
    # 塔顶四口：水相进/出、有机相进/出（都是流体=青）
    sc.plate_z(0.28, 0.78, 0.28, 0.78, z + 0.285, FLUID[1])
    sc.plate_z(0.28, 0.78, 2.22, 2.72, z + 0.285, FLUID[1])
    sc.plate_z(2.22, 2.72, 0.28, 0.78, z + 0.285, FLUID[1])
    sc.plate_z(2.22, 2.72, 2.22, 2.72, z + 0.285, FLUID[1])
    sc.label(0.53, 0.53, z + 0.40, "水", size=7)
    sc.label(0.53, 2.47, z + 0.40, "水", size=7)
    sc.label(2.47, 0.53, z + 0.40, "有", size=7)
    sc.label(2.47, 2.47, z + 0.40, "有", size=7)
    sc.label(1.5, 1.5, z + 0.52, "N=%d" % n, fill="#e5a06a", size=10)
    return sc.render("萃取分离塔 · N=%d 级" % n)


def svg_electrolysis():
    """熔盐电解槽：3×3×2 小多方块，控制器 + 电极 + 盐浴。"""
    s = 30
    sc = Scene(s)
    sc.ground(1.5, 1.5, 76, 25)
    sc.box(0, 0, 0, 3, 3, 0.32, STEEL_D)                  # 底座
    sc.box(0, 0, 0.32, 3, 0.18, 0.95, STEEL)              # 后壁
    sc.box(0, 0.18, 0.32, 0.18, 2.64, 0.95, STEEL)        # 左壁
    # 盐浴
    sc.box(0.22, 0.22, 0.32, 2.56, 2.56, 0.76, HEAT,
           stroke="#5c2c12", sw=0.45, opacity=0.88)
    # 电极（浸入盐浴）
    for ex in (0.55, 1.43, 2.31):
        for ey in (0.55, 1.43, 2.31):
            sc.box(ex, ey, 0.50, 0.13, 0.13, 1.70, DARK, sw=0.4)
    sc.box(0, 2.82, 0.32, 3, 0.18, 0.95, STEEL)           # 前壁（压低遮挡）
    sc.box(2.82, 0.18, 0.32, 0.18, 2.64, 0.95, STEEL)     # 右壁
    # 顶部母排
    sc.box(0.35, 0.35, 2.18, 2.30, 0.14, 0.10, COPPER, sw=0.4)
    sc.box(2.36, 0.35, 2.18, 0.14, 2.30, 0.10, COPPER, sw=0.4)
    # 控制器（正面壁板）
    sc.plate_y(0.30, 1.10, 3.0, 0.55, 1.05, "#14110e")
    sc.plate_y(0.38, 1.02, 2.995, 0.60, 0.99, "#3a2414")
    sc.plate_y(0.46, 0.94, 2.992, 0.65, 0.94, "#C4602A")
    # 端口
    sc.plate_z(0.22, 0.72, 0.02, 0.16, 1.275, ITEM[1])    # 氧化物进
    sc.plate_z(2.28, 2.78, 0.02, 0.16, 1.275, ITEM[1])    # 氟化物进
    sc.plate_y(1.35, 1.95, 3.0, 0.50, 0.82, ITEM[1])      # 金属出
    # 底座正面结构格：FE 与热分开做在两格，都进蓝图
    sc.plate_y(0.12, 0.58, 3.0, 0.04, 0.24, FE[1])
    sc.plate_y(0.22, 0.48, 3.001, 0.08, 0.20, "#1b1712")
    sc.plate_y(0.30, 0.40, 3.002, 0.11, 0.17, "#4a86c8")
    sc.label(0.35, 3.08, 0.34, "FE", fill="#8ab4e6", size=5)
    sc.plate_y(2.42, 2.88, 3.0, 0.04, 0.24, HEAT[1])
    sc.plate_y(2.52, 2.78, 3.001, 0.08, 0.20, "#6f3416")
    sc.plate_y(2.60, 2.70, 3.002, 0.11, 0.17, "#e5a06a")
    sc.label(2.65, 3.08, 0.34, "热", fill="#e5a06a", size=5)
    sc.label(1.5, 1.5, 1.30, "盐浴", fill="#ffd2a6", size=8)
    return sc.render("熔盐电解槽 · 3×3×2")


def svg_magnetic_press():
    """磁场取向压机：单方块 1×1，高模型；线圈 + 压头。"""
    s = 58
    sc = Scene(s)
    sc.ground(0.5, 0.5, 30, 11)
    sc.box(0, 0, 0, 1, 1, 0.20, STEEL_D)                  # 底座
    # 四根导柱
    for gx, gy in ((0.08, 0.08), (0.84, 0.08), (0.08, 0.84), (0.84, 0.84)):
        sc.box(gx, gy, 0.20, 0.08, 0.08, 1.68, STEEL, sw=0.4)
    sc.box(0.20, 0.20, 0.20, 0.60, 0.60, 0.42, DARK)      # 下模
    # 取向线圈：两层方形线圈
    for cz in (0.40, 0.62):
        sc.box(0.12, 0.12, cz, 0.08, 0.76, 0.10, COPPER, sw=0.35)
        sc.box(0.80, 0.12, cz, 0.08, 0.76, 0.10, COPPER, sw=0.35)
        sc.box(0.20, 0.12, cz, 0.60, 0.08, 0.10, COPPER, sw=0.35)
        sc.box(0.20, 0.80, cz, 0.60, 0.08, 0.10, COPPER, sw=0.35)
    sc.box(0.20, 0.20, 1.35, 0.60, 0.60, 0.45, STEEL)     # 上压头
    sc.box(0.44, 0.44, 1.20, 0.12, 0.12, 0.18, STEEL_D, sw=0.35)
    sc.box(0.06, 0.06, 1.88, 0.88, 0.88, 0.14, STEEL_D)   # 顶梁
    sc.box(0.36, 0.36, 2.02, 0.28, 0.28, 0.32, COPPER)    # 液压缸
    # 粉料斗
    sc.box(0.10, 0.10, 2.02, 0.22, 0.22, 0.24, DARK, sw=0.4)
    # 端口
    sc.plate_z(0.13, 0.29, 0.13, 0.29, 2.265, ITEM[1])    # 磁粉进
    sc.plate_y(0.38, 0.62, 1.0, 0.035, 0.135, ITEM[1])    # 生坯出
    sc.plate_y(0.06, 0.24, 1.0, 0.035, 0.135, STRESS[1])  # 应力
    sc.plate_y(0.76, 0.94, 1.0, 0.035, 0.135, FE[1])      # FE
    sc.label(0.5, 0.5, 1.02, "B↑", fill="#e5a06a", size=11)
    return sc.render("磁场取向压机 · 单方块高模型")



# ────────────────────────────────────────────────────────────────────────────
# 动力/物流交互示意图（2D 拓扑，不替代上面的等轴测结构图）
# ────────────────────────────────────────────────────────────────────────────

def svg_txt(x, y, text, size=11, fill="#ece5d8", anchor="start", weight="600"):
    size = round(size * 1.15, 2)
    return ('<text x="%.1f" y="%.1f" font-size="%s" fill="%s" text-anchor="%s" '
            'font-family="Noto Sans SC, Microsoft YaHei, sans-serif" font-weight="%s">%s</text>'
            % (x, y, size, fill, anchor, weight, esc(text)))


def svg_rect(x, y, w, h, fill="#211e1a", stroke="#4a4338", rx=8, sw=1.2):
    return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%s" fill="%s" '
            'stroke="%s" stroke-width="%s"/>' % (x, y, w, h, rx, fill, stroke, sw))


def svg_arr(x1, y1, x2, y2, mid, stroke="#b5763a", sw=2.4, dash=None):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<path d="M%.1f %.1f L%.1f %.1f" fill="none" stroke="%s" stroke-width="%s"%s '
            'marker-end="url(#%s)"/>' % (x1, y1, x2, y2, stroke, sw, d, mid))


def svg_interop_filter():
    mid = "arr-f"
    s = []
    s.append('<svg viewBox="0 0 780 400" role="img" aria-label="压滤机与机械动力交互">')
    s.append('<defs><marker id="%s" markerWidth="9" markerHeight="9" refX="7" refY="3.5" orient="auto">'
             '<path d="M0,0 L8,3.5 L0,7 z" fill="#b5763a"/></marker></defs>' % mid)
    s.append(svg_rect(300, 100, 190, 160, "#2b2620", "#C4602A", 10, 1.6))
    s.append(svg_txt(395, 78, "压滤机", 15, "#ece5d8", "middle", "700"))
    for i in range(6):
        s.append('<line x1="%d" y1="116" x2="%d" y2="244" stroke="#8b8478" stroke-width="3"/>' % (335 + i * 22, 335 + i * 22))
    s.append(svg_rect(330, 100, 100, 12, "#4f9f9f", "#2d5555", 2, 1))
    s.append(svg_rect(436, 100, 14, 12, "#C4602A", "#6a3b22", 2, 1))
    s.append(svg_txt(395, 94, "浆料进（流体 + 物品）", 10, "#8fd0d0", "middle"))
    s.append(svg_rect(490, 145, 12, 60, "#C4602A", "#6a3b22", 2, 1))
    s.append(svg_txt(508, 140, "滤饼出（物品）", 10, "#e5a06a"))
    s.append(svg_rect(330, 248, 100, 12, "#4f9f9f", "#2d5555", 2, 1))
    s.append(svg_txt(395, 276, "滤液出（流体）", 10, "#8fd0d0", "middle"))
    s.append('<line x1="210" y1="215" x2="300" y2="215" stroke="#b5763a" stroke-width="9"/>')
    s.append('<circle cx="200" cy="215" r="14" fill="none" stroke="#b5763a" stroke-width="4"/>')
    s.append(svg_txt(200, 250, "应力：Create 轴/齿轮", 10, "#e5b07a", "middle"))
    s.append(svg_rect(20, 40, 120, 60))
    s.append(svg_txt(80, 75, "置物台 depot", 11, "#ece5d8", "middle"))
    s.append(svg_rect(170, 45, 100, 50))
    s.append(svg_txt(220, 75, "漏斗/机械手", 11, "#ece5d8", "middle"))
    s.append(svg_arr(140, 70, 170, 70, mid))
    s.append(svg_arr(270, 70, 330, 98, mid))
    s.append(svg_txt(296, 70, "放入", 9, "#e5a06a", "middle"))
    s.append(svg_arr(502, 175, 620, 175, mid))
    s.append(svg_txt(560, 164, "取出", 9, "#e5a06a", "middle"))
    s.append(svg_rect(620, 150, 120, 50))
    s.append(svg_txt(680, 180, "传送带/置物台", 11, "#ece5d8", "middle"))
    s.append('<path d="M560 30 L440 100" fill="none" stroke="#4f9f9f" stroke-width="6"/>')
    s.append(svg_txt(560, 22, "浆料 管道/泵", 10, "#8fd0d0", "middle"))
    s.append('<path d="M560 350 L430 260" fill="none" stroke="#4f9f9f" stroke-width="6"/>')
    s.append(svg_txt(560, 370, "滤液 管道/泵", 10, "#8fd0d0", "middle"))
    s.append(svg_txt(20, 340, "橙=物品面 · 青=流体面 · 铜=应力面", 10, "#A8A292"))
    s.append(svg_txt(20, 360, "IItemHandler / IFluidHandler / KineticBlockEntity", 9, "#7d766b", weight="400"))
    s.append(svg_txt(20, 125, "无合成 GUI", 9, "#d9a066", weight="400"))
    s.append('</svg>')
    return "".join(s)


def svg_interop_press():
    mid = "arr-p"
    s = []
    s.append('<svg viewBox="0 0 780 380" role="img" aria-label="磁场取向压机与机械动力交互">')
    s.append('<defs><marker id="%s" markerWidth="9" markerHeight="9" refX="7" refY="3.5" orient="auto">'
             '<path d="M0,0 L8,3.5 L0,7 z" fill="#b5763a"/></marker></defs>' % mid)
    s.append(svg_rect(300, 90, 190, 170, "#2b2620", "#C4602A", 10, 1.6))
    s.append(svg_txt(395, 28, "磁场取向压机", 15, "#ece5d8", "middle", "700"))
    s.append('<path d="M365 60 L425 60 L415 90 L375 90 z" fill="#2d2923" stroke="#C4602A" stroke-width="1.4"/>')
    s.append(svg_rect(365, 60, 60, 10, "#C4602A", "#6a3b22", 2, 1))
    s.append(svg_txt(395, 48, "磁粉进（物品）", 10, "#e5a06a", "middle"))
    s.append('<rect x="335" y="120" width="120" height="70" rx="6" fill="none" stroke="#b5763a" stroke-width="5"/>')
    s.append(svg_txt(395, 163, "取向线圈", 10, "#e5b07a", "middle"))
    s.append(svg_rect(490, 150, 12, 60, "#C4602A", "#6a3b22", 2, 1))
    s.append(svg_txt(508, 145, "生坯出（物品）", 10, "#e5a06a"))
    s.append('<line x1="210" y1="225" x2="300" y2="225" stroke="#b5763a" stroke-width="9"/>')
    s.append('<circle cx="200" cy="225" r="14" fill="none" stroke="#b5763a" stroke-width="4"/>')
    s.append(svg_txt(200, 260, "应力：轴/齿轮", 10, "#e5b07a", "middle"))
    s.append(svg_rect(380, 250, 70, 12, "#4a86c8", "#2e4a6a", 2, 1))
    s.append('<line x1="415" y1="340" x2="415" y2="262" stroke="#4a86c8" stroke-width="5"/>')
    s.append(svg_txt(415, 280, "FE：只做线圈", 10, "#8ab4e6", "middle"))
    s.append(svg_rect(20, 35, 120, 60))
    s.append(svg_txt(80, 70, "置物台 depot", 11, "#ece5d8", "middle"))
    s.append(svg_rect(170, 40, 100, 50))
    s.append(svg_txt(220, 70, "漏斗/机械手", 11, "#ece5d8", "middle"))
    s.append(svg_arr(140, 65, 170, 65, mid))
    s.append(svg_arr(270, 65, 365, 65, mid))
    s.append(svg_txt(320, 58, "放入", 9, "#e5a06a", "middle"))
    s.append(svg_arr(502, 180, 620, 180, mid))
    s.append(svg_txt(560, 169, "取出", 9, "#e5a06a", "middle"))
    s.append(svg_rect(620, 155, 120, 50))
    s.append(svg_txt(680, 185, "传送带/置物台", 11, "#ece5d8", "middle"))
    s.append(svg_txt(20, 340, "橙=物品面 · 铜=应力面 · 蓝=FE 线圈", 10, "#A8A292"))
    s.append(svg_txt(20, 360, "IItemHandler / KineticBlockEntity / FE（仅线圈）", 9, "#7d766b", weight="400"))
    s.append(svg_txt(20, 120, "无合成 GUI", 9, "#d9a066", weight="400"))
    s.append('</svg>')
    return "".join(s)


# ────────────────────────────────────────────────────────────────────────────
# 多方块逐层建造示意图（等轴测展开）
# ────────────────────────────────────────────────────────────────────────────

def svg_tower_layers(n):
    s = 15
    sc = Scene(s)
    sc.box(0, 0, 0, 3, 3, 0.25, DARK)
    sc.plate_y(0.12, 0.88, 3.0, 0.04, 0.22, STRESS[1])
    sc.plate_y(0.38, 0.62, 3.001, 0.07, 0.19, "#1b1712")
    sc.plate_y(0.45, 0.55, 3.002, 0.10, 0.16, "#C4602A")
    for i in range(n):
        z = 0.65 + i * 1.35
        mat = STEEL if i % 2 == 0 else STEEL_D
        for x in range(3):
            for y in range(3):
                sc.box(x + 0.03, y + 0.03, z, 0.94, 0.94, 0.20, mat, sw=0.35)
    sc.box(1.0, 3.0, 0.0, 1.0, 0.5, 0.55, DARK)
    sc.box(1.06, 3.05, 0.05, 0.88, 0.42, 0.44, COPPER)
    sc.plate_y(1.12, 1.88, 3.48, 0.10, 0.42, "#C4602A")
    ztop = 0.65 + (n - 1) * 1.35
    sc.label(0.50, 3.10, 0.34, "应力", fill="#e5b07a", size=3.8)
    sc.label(1.50, 3.30, 0.72, "控", fill="#f2eadc", size=4.6)
    sc.label(1.50, 1.50, ztop + 0.52, "N=%d" % n, fill="#e5a06a", size=5.2)
    sc.label(3.45, 1.50, 0.80, "9 件/层", fill="#A8A292", size=3.6)
    return sc.render("萃取塔逐层建造 N=%d" % n)


def svg_cell_layers():
    s = 20
    sc = Scene(s)
    for x in range(3):
        for y in range(3):
            if x == 1 and y == 2:
                continue
            sc.box(x, y, 0, 1, 1, 0.45, STEEL)
    sc.box(1, 2, 0, 1, 1, 0.50, COPPER)
    sc.plate_y(1.12, 1.88, 3.0, 0.08, 0.42, "#C4602A")
    for x in range(3):
        for y in range(3):
            sc.box(x + 0.02, y + 0.02, 1.30, 0.96, 0.96, 0.34, STEEL_D, sw=0.35)
    sc.plate_y(0.15, 0.55, 3.0, 0.05, 0.25, FE[1])
    sc.plate_y(0.25, 0.45, 3.001, 0.09, 0.21, "#1b1712")
    sc.plate_y(0.31, 0.39, 3.002, 0.12, 0.18, "#4a86c8")
    sc.plate_y(2.45, 2.85, 3.0, 0.05, 0.25, HEAT[1])
    sc.plate_y(2.55, 2.75, 3.001, 0.09, 0.21, "#6f3416")
    sc.plate_y(2.61, 2.69, 3.002, 0.12, 0.18, "#e5a06a")
    sc.label(0.35, 3.10, 0.36, "FE", fill="#8ab4e6", size=4.2)
    sc.label(2.65, 3.10, 0.36, "热", fill="#e5a06a", size=4.2)
    sc.label(1.50, 2.50, 0.66, "控", fill="#f2eadc", size=4.4)
    sc.label(1.50, 1.50, 1.92, "17 件 + 控", fill="#A8A292", size=4.0)
    return sc.render("熔盐电解槽逐层建造 · 18 格")

# ────────────────────────────────────────────────────────────────────────────
# 复用机器徽标（40×40 线稿，不画新结构）
# ────────────────────────────────────────────────────────────────────────────

def icon_svg(kind):
    ink = "#A8A292"
    hot = "#C4602A"
    body = {
        "crush": (
            '<circle cx="15" cy="21" r="7"/><circle cx="29" cy="21" r="7"/>'
            '<path d="M15 12v3M15 27v3M6 21h3M21 21h3M8.5 14.5l2 2M19.5 25.5l2 2'
            'M21.5 14.5l-2 2M10.5 25.5l-2 2"/>'
            '<path d="M22 21h0" stroke="%s"/>' % hot
        ),
        "mill": (
            '<circle cx="22" cy="20" r="12"/><circle cx="22" cy="20" r="4"/>'
            '<path d="M22 8v8M12.5 26l6-3M31.5 26l-6-3"/>'
        ),
        "basin": (
            '<path d="M9 15h26l-3 12H12z"/><path d="M22 6v9"/><circle cx="22" cy="6" r="2"/>'
            '<path d="M14 31h16"/>'
        ),
        "press": (
            '<path d="M9 9h26v6H9zM14 15h16v4H14zM12 31h20M8 9v22M36 9v22"/>'
            '<path d="M22 19v7M18 23l4 4 4-4" stroke="%s"/>' % hot
        ),
        "fan": (
            '<circle cx="22" cy="20" r="10"/>'
            '<path d="M22 20c-1-7 3-10 8-8 3 7-2 9-8 8zM22 20c6 3 5 8 1 11-7-2-5-8-1-11z'
            'M22 20c-5 4-9 1-9-4 6-4 9 0 9 4z"/>'
        ),
        "arc": (
            '<path d="M9 12h22l-3 15H12zM12 27h16M16 31h12"/>'
            '<path d="M23 5l-5 8h5l-4 8 9-10h-5l3-6z" stroke="%s"/>' % hot
        ),
        "furnace": (
            '<path d="M8 31V18a14 14 0 0 1 28 0v13zM8 31h28"/>'
            '<path d="M22 13c-3 4-5 6-5 9a5 5 0 0 0 10 0c0-3-2-5-5-9z" stroke="%s"/>' % hot
        ),
        "polish": (
            '<ellipse cx="22" cy="22" rx="12" ry="6"/><path d="M10 22v4c0 3 5 5 12 5s12-2 12-5v-4"/>'
            '<path d="M22 8v4M14 9l2 3M30 9l-2 3" stroke="%s"/>' % hot
        ),
        "clean": (
            '<path d="M22 6c-5 7-8 11-8 15a8 8 0 0 0 16 0c0-4-3-8-8-15z"/>'
            '<path d="M9 31c4-3 8 3 13 0s9 3 13 0" stroke="%s"/>' % hot
        ),
        "gas": (
            '<path d="M7 12h12v10h10v8h8"/><path d="M7 28h10V18"/>'
            '<circle cx="7" cy="12" r="2.5"/><circle cx="37" cy="30" r="2.5"/>'
            '<circle cx="29" cy="22" r="2.5"/>'
        ),
    }[kind]
    return ('<svg class="micon" viewBox="0 0 44 40" aria-hidden="true">'
            '<g fill="none" stroke="%s" stroke-width="2" stroke-linecap="round" '
            'stroke-linejoin="round">%s</g></svg>' % (ink, body))



# ════════════════════════════════════════════════════════════════════════════
# 实际资产：已实装模型 / 贴图（从 src 读取，卡片与 staging 都用真实文件）
#   不再合成新贴图；staging 只镜像「已实装且本页用到」的模型/贴图。
# ════════════════════════════════════════════════════════════════════════════

TEXTURE_DATA = {}
VIEWER_DATA = {}
TEXTURE_AUDIT = {}
STAGING_INFO = {}
LAYER_DATA = {}

# 已实装机器 → 视图模型文件、随卡片的运动/应力、示意标签。
#   view   = src/main/resources/assets/unit_operations/models/block/<view>.json
#   extra  = 复制进 staging 的该机器实际模型文件
#   kinetic/motion 只驱动本页 3D 查看器（不是游戏逻辑）
MACHINE_FILES = {
    "magnetic_press": {
        "view": "magnetic_press_full",
        "extra": ["magnetic_press", "magnetic_press_full",
                  "magnetic_press_head", "magnetic_press_shaft"],
        "facing": True,
        "kinetic": {"shaft": 9, "axis": "z", "center": [8, 8]},
        "motion": {"element": 2, "axis": "y", "amp": 2.0, "period": 2.6, "phase": 0},
        "labels": [
            {"pos": [8, 8, 16], "text": "应力轴（背）", "color": "stress"},
            {"pos": [16, 7, 8], "text": "FE（侧）", "color": "fe"},
            {"pos": [8, 7, 8], "text": "C 型压头 / 线圈", "color": "item"},
        ],
    },
    "electrolysis_pool": {
        "view": "electrolysis_pool",
        "extra": ["electrolysis_pool"],
        "facing": False,
        "labels": [
            {"pos": [8, 12, 8], "text": "阳极 / 阴极", "color": "item"},
            {"pos": [8, 5, 8], "text": "熔盐", "color": "fluid"},
        ],
    },
    "chemistry_pool": {
        "view": "chemistry_pool",
        "extra": ["chemistry_pool"],
        "facing": False,
        "labels": [
            {"pos": [8, 12, 8], "text": "搅拌 / 加热（Create 盆）", "color": "heat"},
            {"pos": [8, 5, 8], "text": "反应池", "color": "fluid"},
        ],
    },
    "polisher": {
        "view": "polisher",
        "extra": ["polisher", "polisher_motion"],
        "facing": False,
        "labels": [
            {"pos": [8, 10, 8], "text": "抛光盘", "color": "item"},
            {"pos": [8, 3, 0], "text": "水", "color": "fluid"},
        ],
    },
}


def el(frm, to, tex, faces=None):
    out = {}
    for face in ("north", "south", "east", "west", "up", "down"):
        t = faces.get(face, tex) if faces else tex
        out[face] = {"texture": "#" + t, "uv": [0, 0, 16, 16]}
    return {"from": list(frm), "to": list(to), "faces": out}


def tm(**kwargs):
    return {k: "unit_operations:block/" + v for k, v in kwargs.items()}


# ── Create 场景道具（viewer-only；游戏里是已存在的 Create 方块，不写 staging）──
PROPS = {}


def add_prop(mid, textures, elements, labels=None, kinetic=None, opacity=1.0):
    PROPS[mid] = {
        "id": mid, "textures": textures, "elements": elements,
        "opacity": opacity, "labels": labels or [], "kinetic": kinetic,
        "footprint": [1, 1, 1], "facing": False,
    }


# 道具贴图全部映射到 src 里实际存在的贴图，避免缺图。
add_prop("prop_basin", tm(dark="machine_dark", steel="magnetic_press_body"),
         [el([1, 0, 1], [15, 3, 15], "dark"),
          el([1, 3, 1], [15, 15, 3], "steel"),
          el([1, 3, 13], [15, 15, 15], "steel"),
          el([1, 3, 3], [3, 15, 13], "steel"),
          el([13, 3, 3], [15, 15, 13], "steel")],
         [{"pos": [8, 15, 8], "text": "工作盆", "color": "item"}])
add_prop("prop_depot", tm(dark="machine_dark", light="magnetic_press_body"),
         [el([1, 0, 1], [15, 3, 15], "dark"),
          el([2, 3, 2], [14, 4, 14], "light")],
         [{"pos": [8, 4, 8], "text": "置物台", "color": "item"}])
add_prop("prop_belt", tm(dark="machine_dark", steel="magnetic_press_body"),
         [el([0, 0, 0], [16, 2, 16], "dark"),
          el([0, 2, 0], [16, 3, 1], "steel"),
          el([0, 2, 15], [16, 3, 16], "steel")],
         [{"pos": [8, 3, 8], "text": "传送带", "color": "item"}])
add_prop("prop_shaft", tm(shaft="machine_copper"),
         [el([6, 6, 0], [10, 10, 16], "shaft")],
         [{"pos": [8, 8, 16], "text": "轴", "color": "stress"}],
         kinetic={"shaft": 0, "axis": "z", "center": [8, 8]})
add_prop("prop_gear", tm(shaft="machine_copper"),
         [el([2, 2, 0], [14, 14, 4], "shaft"),
          el([7, 0, 0], [9, 2, 4], "shaft"),
          el([7, 14, 0], [9, 16, 4], "shaft"),
          el([0, 7, 0], [2, 9, 4], "shaft"),
          el([14, 7, 0], [16, 9, 4], "shaft")],
         [{"pos": [8, 8, 4], "text": "齿轮", "color": "stress"}],
         kinetic={"shaft": [0, 1, 2, 3, 4], "axis": "z", "center": [8, 8]})
add_prop("prop_pipe_z", tm(pipe="machine_copper"),
         [el([6, 6, 0], [10, 10, 16], "pipe")])
add_prop("prop_pipe_y", tm(pipe="machine_copper"),
         [el([6, 0, 6], [10, 16, 10], "pipe")])
add_prop("prop_pump", tm(steel="magnetic_press_body", copper="machine_copper"),
         [el([2, 2, 2], [14, 14, 14], "steel"),
          el([4, 4, 4], [12, 12, 12], "copper")],
         [{"pos": [8, 14, 8], "text": "泵", "color": "fluid"}])
add_prop("prop_funnel", tm(dark="machine_dark", steel="magnetic_press_body"),
         [el([1, 1, 1], [15, 4, 15], "dark"),
          el([3, 4, 3], [13, 7, 13], "steel"),
          el([5, 7, 5], [11, 9, 11], "dark")],
         [{"pos": [8, 9, 8], "text": "漏斗", "color": "item"}])
add_prop("prop_lava_pipe", tm(lava="machine_copper"),
         [el([6, 6, 0], [10, 10, 16], "lava")],
         [{"pos": [8, 8, 16], "text": "热管道", "color": "heat"}])
add_prop("prop_lava_bucket", tm(lava="machine_copper", dark="machine_dark"),
         [el([2, 0, 2], [14, 10, 14], "lava"),
          el([1, 0, 1], [15, 2, 15], "dark")],
         [{"pos": [8, 11, 8], "text": "热源/罐", "color": "heat"}])
add_prop("prop_fe_cable", tm(blue="machine_blue"),
         [el([6, 2, 0], [10, 5, 16], "blue")],
         [{"pos": [8, 5, 16], "text": "FE 电缆", "color": "fe"}])
add_prop("prop_item_powder", tm(item="port_item"),
         [el([4, 2, 4], [10, 5, 10], "item")],
         [{"pos": [7, 5, 7], "text": "料", "color": "item"}])
add_prop("prop_item_green", tm(dark="machine_dark"),
         [el([4, 2, 4], [10, 5, 10], "dark")],
         [{"pos": [7, 5, 7], "text": "生坯", "color": "item"}])


# ── src 资产读取 ─────────────────────────────────────────────────────────────

def _src_model(name):
    return load_json(os.path.join(ASSETS, "models", "block", name + ".json"))


def _tex_basenames(model):
    return set(ref.split("/")[-1] for ref in model.get("textures", {}).values())


def _ensure_texture(base):
    if base in TEXTURE_DATA:
        return
    path = os.path.join(ASSETS, "textures", "block", base + ".png")
    if not os.path.isfile(path):
        sys.exit("缺少贴图：%s" % path)
    with open(path, "rb") as f:
        raw = f.read()
    TEXTURE_DATA[base] = "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def _machine_viewer(mid, spec):
    src = _src_model(spec["view"])
    for base in sorted(_tex_basenames(src)):
        _ensure_texture(base)
    return {
        "id": mid,
        "textures": src.get("textures", {}),
        "elements": src["elements"],
        "opacity": 1.0,
        "labels": spec.get("labels", []),
        "footprint": [1, 1, 1],
        "facing": spec.get("facing", False),
        "kinetic": spec.get("kinetic"),
        "motion": spec.get("motion"),
    }


# ── 贴图审查（只审实际用到的机器贴图）──────────────────────────────────────

def _pxlist(img):
    rgba = img.convert("RGBA")
    try:
        return list(rgba.get_flattened_data())
    except AttributeError:
        return list(rgba.getdata())


def _tex_metrics(name):
    img = Image.open(os.path.join(ASSETS, "textures", "block", name + ".png")).convert("RGBA")
    W, H = img.size
    data = _pxlist(img)
    unique = len(set(data))
    near_white = 0
    for r, g, b, a in data:
        if a == 0:
            continue
        mx, mn = max(r, g, b), min(r, g, b)
        l = mx / 255.0
        sat = 0 if mx == 0 else (mx - mn) / mx
        if l > 0.85 and sat < 0.08:
            near_white += 1
    iso = 0
    for y in range(H):
        for x in range(W):
            i = y * W + x
            c = data[i]
            ns = []
            if x > 0:
                ns.append(data[i - 1])
            if x < W - 1:
                ns.append(data[i + 1])
            if y > 0:
                ns.append(data[i - W])
            if y < H - 1:
                ns.append(data[i + W])
            if c not in ns:
                iso += 1
    dither = False
    for y in range(H - 1):
        for x in range(W - 1):
            a = data[y * W + x]
            b = data[y * W + x + 1]
            c = data[(y + 1) * W + x]
            d = data[(y + 1) * W + x + 1]
            if a == d and b == c and a != b:
                dither = True
                break
        if dither:
            break
    clean = (iso == 0 and near_white == 0 and not dither)
    return {
        "id": name, "size": [W, H], "unique_colors": unique,
        "near_white": near_white, "iso": iso, "dithering": dither,
        "clean": clean,
    }


def build_texture_audit():
    names = set()
    for spec in MACHINE_FILES.values():
        names |= _tex_basenames(_src_model(spec["view"]))
    names = sorted(names)
    items = [_tex_metrics(n) for n in names]
    # 不复制：仅对同尺寸贴图两两比较相同像素比 / md5
    datas = {}
    md5s = {}
    for n in names:
        img = Image.open(os.path.join(ASSETS, "textures", "block", n + ".png")).convert("RGBA")
        datas[n] = _pxlist(img)
        md5s[n] = hashlib.md5(open(os.path.join(ASSETS, "textures", "block", n + ".png"), "rb").read()).hexdigest()
    pairs = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            da, db = datas[a], datas[b]
            if len(da) != len(db):
                continue
            same = sum(1 for k in range(len(da)) if da[k] == db[k])
            pairs.append({"a": a, "b": b, "ratio": round(same / float(len(da)), 4),
                          "md5_identical": md5s[a] == md5s[b]})
    pairs.sort(key=lambda x: (-x["ratio"], x["a"], x["b"]))
    identical = [p for p in pairs if p["md5_identical"]]
    high = [p for p in pairs if p["ratio"] >= 0.85 and not p["md5_identical"]]
    return {
        "items": items,
        "pairs": pairs[:8],
        "identical_pairs": identical,
        "high_pairs": high,
        "summary": {
            "textures": len(items),
            "clean": sum(1 for it in items if it["clean"]),
            "review": sum(1 for it in items if not it["clean"]),
            "iso_total": sum(it["iso"] for it in items),
            "near_white_total": sum(it["near_white"] for it in items),
            "dithering": any(it["dithering"] for it in items),
            "identical_pairs": len(identical),
            "high_pairs": len(high),
            "max_similarity": pairs[0]["ratio"] if pairs else 0,
            "max_pair": (pairs[0]["a"] + " / " + pairs[0]["b"]) if pairs else "",
        },
    }


# ── staging（镜像实际文件，可对照；退役资产不再写入）────────────────────────

def _copy_file(rel, files, seen):
    if rel in seen:
        return
    src = os.path.join(ASSETS, rel)
    if not os.path.isfile(src):
        return
    seen.add(rel)
    dst = os.path.join(STAGING_ASSETS, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(src, "rb") as f:
        data = f.read()
    with open(dst, "wb") as f:
        f.write(data)
    files.append({"path": "assets/unit_operations/" + rel,
                  "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)})


def write_staging():
    global TEXTURE_DATA, VIEWER_DATA, TEXTURE_AUDIT, STAGING_INFO
    TEXTURE_DATA = {}
    VIEWER_DATA = {}
    for mid, spec in MACHINE_FILES.items():
        VIEWER_DATA[mid] = _machine_viewer(mid, spec)
    for prop in PROPS.values():
        for base in sorted(set(ref.split("/")[-1] for ref in prop["textures"].values())):
            _ensure_texture(base)

    TEXTURE_AUDIT = build_texture_audit()

    shutil.rmtree(STAGING, ignore_errors=True)
    files = []
    seen = set()
    for mid, spec in MACHINE_FILES.items():
        for base in spec["extra"]:
            _copy_file("models/block/%s.json" % base, files, seen)
        _copy_file("blockstates/%s.json" % mid, files, seen)
        _copy_file("models/item/%s.json" % mid, files, seen)
        for base in sorted(_tex_basenames(_src_model(spec["view"]))):
            _copy_file("textures/block/%s.png" % base, files, seen)

    recipes_manifest = []
    for rid in RECIPE_FILES:
        p = os.path.join(RECIPE_DIR, rid + ".json")
        with open(p, "rb") as f:
            data = f.read()
        recipes_manifest.append({"id": rid,
                                 "sha256": hashlib.sha256(data).hexdigest(),
                                 "bytes": len(data)})

    manifest = {
        "schema": 2,
        "generated_by": "工具/gen_re_preview.py",
        "mode": "已实装数据镜像（jar %s / %s）；未实机" % (JAR, BUILD),
        "source_assets": "src/main/resources/assets/unit_operations",
        "staging_root": "预览/稀土提纯线/staging/assets/unit_operations",
        "machines": [
            {"id": mid, "view_model": spec["view"], "files": spec["extra"]}
            for mid, spec in MACHINE_FILES.items()
        ],
        "recipes": recipes_manifest,
        "retired": [
            {"id": "custom_filter_press", "assets": ["filter_press_bottom", "filter_press_top"],
             "status": "已退役",
             "reason": "自定义 1×1×2 板框（独立流体罐/周期卸饼）已退役；压滤改走板框压滤机 filter_press（3×2×3 正式多方块）"},
            {"id": "molten_salt_cell", "assets": ["cell_*"],
             "status": "大型机器待定（设计保留）",
             "reason": "3×3×2 盐浴电解槽工程量大；不是否掉，留未来评估；v1 复用 electrolysis_pool 跑电解精炼"},
            {"id": "extraction_tower", "assets": ["tower_*"],
             "status": "大型机器待定（设计保留）",
             "reason": "N=3-8 级联萃取塔工程量大；不是否掉，留未来评估；v1 改用 Create 盆两级配方 re_extract_load / re_extract_strip"},
        ],
        "texture_audit": TEXTURE_AUDIT,
        "files": sorted(files, key=lambda x: x["path"]),
    }
    mpath = os.path.join(STAGING, "manifest.json")
    os.makedirs(STAGING, exist_ok=True)
    with open(mpath, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    with open(mpath, "rb") as f:
        mraw = f.read()
    STAGING_INFO = {
        "root": "预览/稀土提纯线/staging",
        "machines": len(MACHINE_FILES),
        "textures": len(TEXTURE_DATA),
        "files": len(files) + 1,
        "manifest_sha": hashlib.sha256(mraw).hexdigest(),
        "manifest_bytes": len(mraw),
        "recipes": len(RECIPE_FILES),
        "audit": TEXTURE_AUDIT["summary"],
    }
    return STAGING_INFO


# ────────────────────────────────────────────────────────────────────────────
# 页面数据
# ────────────────────────────────────────────────────────────────────────────

NEW_MACHINES = [
    {
        "id": "magnetic-press",
        "name": "磁场压机",
        "en": "Magnetic Press",
        "kicker": "已实装 · 新方块（应力 + FE）",
        "desc": "1×1 C 型机架 + 压头 + 线圈；放在置物台/传送带上方（或自带压机行为作用于下方）。"
                "复用 create:pressing：ndfeb_powder → ndfeb_green_compact，每次压制扣一笔 FE。",
        "size": "1 × 1（C 型机架 + 压头 + 线圈）",
        "power": "应力（压机，8 SU 占位 TODO）+ FE（线圈，500 FE/压，占位 TODO）",
        "power_types": ["stress", "fe"],
        "power_reality": "现实依据：液压机下压 + 电磁取向线圈。只做「压机 + FE 门槛」，不做取向质量 / 磁场梯度系统（避免过度理想化）。",
        "ports": [
            ("料在置物台/传送带上（Create）", ["item"]),
            ("背面应力轴", ["stress"]),
            ("侧面 FE 端子", ["fe"]),
        ],
        "interact": "机器在上、料在下：Create 压机行为从上方作用；压头下压 + 线圈通电。不设输入/输出面、无取向质量 GUI。",
        "ui": "无 / 极小 GUI（无取向质量系统）。",
        "note": "数值口径在 MagneticPressBalance：容量 8000 FE、最大受电 1024 FE/t、500 FE/压、8 SU —— 全部标 TODO。",
        "model": "magnetic_press",
        "kinetic": True,
        "interop": {
            "title": "与机械动力交互",
            "lead": "C 型取向压机：机器在上、料在台/带；应力下压 + FE 给线圈。",
            "rows": [
                ("C 型机架", "1×1：背柱 + 上臂 + 压头 + 线圈；料在置物台/传送带。"),
                ("应力", "背面轴；Create 压机行为从上方作用于台/带。"),
                ("FE", "侧面端子只给线圈；每次成功压制扣 500 FE（TODO）。"),
                ("取向", "v1 不做取向质量系统；只保留「压机 + FE 门槛」。"),
            ],
        },
    },
    {
        "id": "electrolysis-pool",
        "name": "电解池",
        "en": "Electrolysis Pool",
        "kicker": "复用 · 现有机器（钕电解）",
        "desc": "现有 electrolysis_pool 直接复用：unit_operations:electrolysis_refining 配方，"
                "阳极 neodymium_oxide + 阴极（#cathode 标签）+ 熔盐 → 钕锭 + 铁渣。不新建 3×3×2 电解槽。",
        "size": "单方块池（复用现有方块）",
        "power": "FE（容量 20000；64 FE/t × 100 刻 = 6400 FE/次）",
        "power_types": ["fe"],
        "power_reality": "现实依据：熔盐电解精炼 —— 直流电驱动阳极溶解、阴极析出金属；FE 是唯一动力（无转轴）。",
        "ports": [
            ("阳极 neodymium_oxide（物品）", ["item"]),
            ("阴极（#unit_operations:cathode 标签物品）", ["item"]),
            ("熔盐（流体）", ["fluid"]),
            ("FE 端子", ["fe"]),
        ],
        "interact": "阳极/阴极实物插槽 + 熔盐罐 + FE 蓄能；进度由内核推进，完成时消耗阳极与电解液、产出放输出库存。",
        "ui": "护目镜读数（FE / 进度）；无配方网格。",
        "note": "退役设计里的 3×3×2 熔盐电解槽不再做：现有电解池已能跑 Nd₂O₃→Nd，复用比重建省成本、也更稳。",
        "model": "electrolysis_pool",
        "kinetic": False,
    },
    {
        "id": "chemistry-pool",
        "name": "化学反应池",
        "en": "Chemistry Pool",
        "kicker": "复用 · 现有机器（稀土反应/过滤）",
        "desc": "现有 chemistry_pool 是 BasinBlockEntity 子类：3a-2 的 create:mixing 配方可直接复用；"
                "压滤用板框压滤机 filter_press（3×2×3 正式多方块）。",
        "size": "单方块池（Create 工作盆行为）",
        "power": "应力（Create 盆搅拌）+ 加热（配方 heat_requirement）",
        "power_types": ["stress", "heat"],
        "power_reality": "现实依据：带搅拌与加热的化学反应釜 ⇒ 对应 Create 工作盆的搅拌（应力）与加热条件。",
        "ports": [
            ("盆配方输入/输出（物品 + 流体）", ["item", "fluid"]),
            ("加热条件（配方 heated）", ["heat"]),
            ("搅拌（Create 盆，应力）", ["stress"]),
        ],
        "interact": "Create 盆的原生行为：搅拌、加热、物品/流体进出；本页的 re_*、P507 与 re_extract_load/strip 都在这里跑。",
        "ui": "Create 盆自带界面。",
        "note": "3b 分离是两级盆配方 re_extract_load（NaOH 皂化 P507 → 负载萃取剂）+ re_extract_strip（硫酸反萃 → CeO₂ + 60% Nd₂O₃ + 50% La₂O₃ + spent_extractant；4 产出上限，荧光粉移出），不是自定义萃取柱。",
        "model": "chemistry_pool",
        "kinetic": False,
    },
    {
        "id": "polish-station",
        "name": "抛光工位",
        "en": "Polishing Station",
        "kicker": "复用 · 现有机器（CMP）",
        "desc": "现有抛光工位复用：rock_polish_wafer_ceria（硅片 + 氧化铈 + 水 → 抛光硅片），"
                "station=polish，应力驱动。",
        "size": "单方块工位（复用现有方块）",
        "power": "应力（StationKind.POLISHER = KINETIC；140 刻；水 250 mB）",
        "power_types": ["stress"],
        "power_reality": "现实依据：CMP 化学机械抛光 —— 旋转研磨盘 + 抛光液（水 + CeO₂）。",
        "ports": [
            ("硅片 + 氧化铈（物品）", ["item"]),
            ("水（流体 250 mB）", ["fluid"]),
            ("应力（轴/基座）", ["stress"]),
        ],
        "interact": "工位配方：station=polish，JSON 只写身份；耗时/水量由 StationBalance 决定。",
        "ui": "工位读数（进度）。",
        "note": "CMP 不新建机器：复用抛光工位，CeO₂ 来自 re_extract_strip。",
        "model": "polisher",
        "kinetic": False,
    },
]

# 复用但不在本页 3D 卡片里的 Create/既有机器（进程里实际用到的）
OTHER_REUSED = [
    ("Create 粉碎轮", "crush", "矿 → 粗矿；re_crush_*。", ["stress"]),
    ("Create 工作盆", "basin", "搅拌/浸出/反应；create:mixing（含 heated）。", ["stress", "heat"]),
    ("鼓风（高炉）", "furnace", "烧结 ndfeb_green_compact → ndfeb_magnet。", ["heat"]),
    ("Create 管道 / 泵", "gas", "浆料/滤液/净化液/硫酸/熔盐的流体搬运。", ["stress"]),
]

RETIRED = [
    {
        "id": "custom-filter-press",
        "name": "自定义 1×1×2 压滤机",
        "kicker": "已退役 · 已退役 · 压滤改走板框压滤机 filter_press",
        "label": "已退役",
        "label_class": "tune",
        "svg": None,  # 由 svg_filter_press() 注入
        "why": [
            "设计 = 1×1×2 板框：竖直滤板组 + 滤布 + 顶部液压压头 + 滴液盘，独立流体罐/物品端口，"
            "进浆→压榨→吹洗→开板→卸饼的完整周期。",
            "实装成本高：要自造流体罐、槽位、GUI、周期逻辑；与 Create 生态重复。",
            "现役压滤头 filter_press_head 也已移除；压滤改走板框压滤机 filter_press（3×2×3 正式多方块，机器配方 re_filter_press）。",
            "代码保留 @Deprecated、未注册、无玩家入口。",
        ],
    },
    {
        "id": "molten-salt-cell",
        "name": "3×3×2 熔盐电解槽",
        "kicker": "大型机器待定（设计保留）",
        "label": "待定",
        "label_class": "design",
        "svg": None,
        "why": [
            "设计 = 3×3×2（18 格）：底座控制器 + FE 蓝端子 + 岩浆加热格 + 6 框；顶层盐浴/电极/框。",
            "不是否掉：列为「大型机器待定」，留到未来评估（逐块拼装 + 结构检测 + 岩浆供热 + 盐浴流体罐，工程量大）。",
            "v1 先用现有 electrolysis_pool（FE + 电极 + 熔盐）跑 electrolytic_neodymium。",
            "staging 暂不含 cell_* 资产（待定而非删除，后续评估时可再取回）。",
        ],
    },
    {
        "id": "extraction-tower",
        "name": "N=3–8 萃取分离塔",
        "kicker": "大型机器待定（设计保留）",
        "label": "待定",
        "label_class": "design",
        "svg": None,
        "why": [
            "设计 = 竖直 3×3×N，N 就是萃取级数；水相/有机相逆流 + 酸洗再生；塔本体 FE。",
            "不是否掉：列为「大型机器待定」，留到未来评估（多级逆流、两相液位、级效率、有机相闭环，平衡成本高）。",
            "v1 先用 Create 盆两级配方 re_extract_load / re_extract_strip：NaOH 皂化负载 → 硫酸反萃，分出 CeO₂ / Nd₂O₃ / La₂O₃ + 废萃取剂。",
            "Create 盆单配方最多 4 个物品产出 ⇒ 废萃取剂不在同一配方产。",
            "staging 暂不含 tower_* 资产（待定而非删除，后续评估时可再取回）。",
        ],
    },
]

FLOW = [
    ("01", "选矿与分解", "粗矿 → 稀土氢氧化物 / 焙烧氟碳铈矿", [
        ("粉碎（独居石）", "Create 粉碎轮", "live", "re_crush_monazite：独居石 → 粗矿 ×1 + 75% 粗矿 ×1。"),
        ("粉碎（氟碳铈矿）", "Create 粉碎轮", "live", "re_crush_bastnasite：同上规则。"),
        ("碱分解", "Create 工作盆（化学反应池）", "live", "re_monazite_caustic：粗矿 + NaOH 500 mB 加热 → 稀土氢氧化物 + 50% 磷矿石。"),
        ("酸分解", "Create 工作盆（化学反应池）", "live", "re_bastnasite_roast：粗矿 → 焙烧氟碳铈矿；re_bastnasite_acid：焙烧矿 + 硫酸 500 mB 加热 → 稀土浸出液 1000 mB + 氢氟酸 125 mB。"),
    ]),
    ("02", "浸出", "稀土氢氧化物 / 焙烧矿 → 稀土浸出液", [
        ("酸溶（独居石）", "Create 工作盆（化学反应池）", "live", "re_monazite_dissolve：稀土氢氧化物 + 硫酸 500 mB 加热 → 稀土浸出液 1000 mB。"),
    ]),
    ("03", "压滤", "浆料 → 滤液 + 滤饼", [
        ("压滤", "板框压滤机 filter_press", "live", "re_filter_press：稀土浸出液 1000 mB + 滤布 → 滤液 800 mB + 滤饼（板框压滤机 filter_press 3×2×3 机器配方：160 刻 · 4800 FE · 32 SU · 常温不加热）。"),
    ]),
    ("04", "净化与硫酸盐化", "滤液 → 硫酸盐", [
        ("净化除铁", "Create 工作盆（化学反应池）", "live", "re_purify_filtrate：滤液 800 + NaOH 500 加热 → 铁渣 + 净化液 800。"),
        ("硫酸盐化", "Create 工作盆（化学反应池）", "live", "re_sulfate_purified：净化液 800 + 硫酸 500 加热 → 稀土硫酸盐。"),
    ]),
    ("04.5", "P507 供给 / 再生", "P507 有机相闭环", [
        ("PCl₃ 合成", "Create 工作盆（化学反应池）", "live", "pcl3_synthesis：磷矿 + 煤 + 氯气 500 mB 加热 → PCl₃。"),
        ("P507 合成", "Create 工作盆（化学反应池）", "live", "p507_synthesis：PCl₃ + 2 乙醇 + 苯 加热 → P507。"),
        ("P507 再生", "Create 工作盆（化学反应池）", "live", "p507_regen：spent_extractant + NaOH 250 mB 加热 → P507。"),
    ]),
    ("05", "两级 SX 分离", "硫酸盐 → Ce/Nd/La + 废萃取剂", [
        ("皂化负载", "Create 工作盆（化学反应池）", "live", "re_extract_load：稀土硫酸盐 + P507 + NaOH 250 mB → 负载萃取剂。"),
        ("硫酸反萃", "Create 工作盆（化学反应池）", "live", "re_extract_strip：负载萃取剂 + 硫酸 500 mB 加热 → CeO₂ + 60% Nd₂O₃ + 50% La₂O₃ + spent_extractant（4 产出）。"),
    ]),
    ("06", "钕金属电解", "Nd₂O₃ → 钕锭", [
        ("熔盐电解", "电解池（复用）", "live", "electrolytic_neodymium：阳极 Nd₂O₃ + 阴极 + 熔盐 → 钕锭 + 铁渣。"),
    ]),
    ("07", "钕铁硼磁体", "钕锭 → 磁体", [
        ("合金", "Create 工作盆（化学反应池）", "live", "ndfeb_alloy：钕锭 + 铁锭 + 硼砂 加热混合 → 合金。"),
        ("制粉", "Create 粉碎轮", "live", "ndfeb_powder：合金 → 钕铁硼粉。"),
        ("压制", "磁场压机", "live", "ndfeb_press_green：粉 → 生坯（应力 + FE）。"),
        ("烧结", "鼓风（高炉）", "live", "ndfeb_sinter：生坯 → 钕铁硼磁体。"),
    ]),
    ("08", "CMP 抛光", "硅片 → 抛光硅片", [
        ("铈基 CMP", "抛光工位（复用）", "live", "rock_polish_wafer_ceria：硅片 + 氧化铈 + 水 → 抛光硅片。"),
    ]),
]

RECIPE_GROUPS = [
    ("A", "选矿与分解", ["re_crush_monazite", "re_crush_bastnasite",
                          "re_bastnasite_roast", "re_monazite_caustic", "re_bastnasite_acid"]),
    ("B", "浸出 · 压滤 · 净化", ["re_monazite_dissolve", "re_filter_press",
                                 "re_purify_filtrate", "re_sulfate_purified"]),
    ("C", "两级 P507 萃取", ["re_extract_load", "re_extract_strip"]),
    ("D", "P507 供给/再生 · 辅料", ["pcl3_synthesis", "p507_synthesis", "p507_regen",
                                    "filter_cloth", "molten_salt"]),
    ("E", "钕金属电解", ["electrolytic_neodymium"]),
    ("F", "钕铁硼磁体", ["ndfeb_alloy", "ndfeb_powder", "ndfeb_press_green", "ndfeb_sinter"]),
    ("G", "CMP 抛光", ["rock_polish_wafer_ceria"]),
]

PORT_META = {
    "stress": ("应力", "铜"),
    "fe": ("FE", "蓝"),
    "fluid": ("流体", "青"),
    "item": ("物品", "橙"),
    "heat": ("热", "烧橙"),
    "gas": ("气体", "青"),
}

POWER_LABEL = {"stress": "应力", "fe": "FE", "heat": "热"}


def port_dots(kinds):
    return "".join('<i class="pdot %s"></i>' % k for k in kinds)


def power_badges(types):
    return "".join('<span class="pbadge %s">%s</span>' % (k, POWER_LABEL[k]) for k in types)


def interop_html(d):
    rows = "".join(
        '<div class="irow"><b>%s</b><p>%s</p></div>' % (esc(k), esc(v))
        for k, v in d["rows"])
    return """
<div class="mc-extra interop">
  <div class="extra-head"><h4>%s</h4><span class="pill live">已实装</span></div>
  <p class="extra-lead">%s</p>
  <div class="interop-rows">%s</div>
</div>""" % (esc(d["title"]), esc(d["lead"]), rows)


# ────────────────────────────────────────────────────────────────────────────
# HTML 片段
# ────────────────────────────────────────────────────────────────────────────

def hero_html():
    total = len(RECIPE_FILES)
    return f"""
<header class="hero">
  <div class="eyebrow">UNIT OPERATIONS · 稀土提纯 · 务实 v1 · 已实装数据</div>
  <h1>稀土提纯线<br><span>机器与配方</span></h1>
  <div class="hero-tag">（已实装数据 / 未实机）</div>
  <p class="hero-sub">从独居石 / 氟碳铈矿到 Nd / Ce / La 氧化物、钕锭、钕铁硼磁体与 CMP 抛光硅片。
  机器卡片用 <b>src 里已实装的真实模型/贴图</b> 在线渲染（1 方块 = 16×16×16 单位，轴对齐长方体）。
  物理产线优先；UI 只做配置与读数。</p>
  <div class="badges">
    <span class="badge bad">已实装数据 · 未实机</span>
    <span class="badge">jar {JAR} / {BUILD}</span>
    <span class="badge">{len(NEW_MACHINES)} 台机器（1 新 + 3 复用）</span>
    <span class="badge">{total} 条配方 · 全部读自实际 JSON</span>
    <span class="badge warn">部分数值占位 TODO</span>
  </div>
</header>
"""


def status_html():
    si = STAGING_INFO
    return f"""
<section id="status">
  <div class="sec-head"><span class="sec-num">00</span><h2>状态口径</h2></div>
  <p class="lead">本页已从「设计稿」同步成<b>实际实装的务实 v1</b>：机器、模型、贴图、配方都按磁盘代码与 JSON 重写。
  数据已实装（jar {JAR} / {BUILD}），但本页<b>未实机截图</b>，3D 用真实模型体素在线渲染。</p>
  <div class="status-grid">
    <div class="status-card live"><h3>已实装机器 · 4 台</h3><p>磁场压机 magnetic_press；复用 electrolysis_pool（钕电解）、
    chemistry_pool（稀土反应/过滤）、抛光工位（CMP）。压滤用板框压滤机 filter_press（3×2×3 正式多方块）。模型/贴图直接取自 src。</p></div>
    <div class="status-card new"><h3>配方 · 读自实际 JSON</h3><p>{si.get('recipes', 0)} 条配方（9 条 re_* + 电解 + 抛光 + 4 条 ndfeb_*）。
    输入/输出/概率/时间照 JSON；JSON 未写的（电解时间/FE、抛光水量）标注来源。</p></div>
    <div class="status-card spec"><h3>退役 / 大型机器待定</h3><p>自定义 1×1×2 压滤机已退役；3×3×2 熔盐电解槽与 N=3–8 萃取塔列为「大型机器待定（设计保留）」，未来评估，v1 先用现有电解池 / Create 盆分离。</p></div>
    <div class="status-card tune"><h3>数值 · 部分 TODO</h3><p>磁场压机的 8 SU / 500 FE/压、容量 8000 等是代码里的占位值（MagneticPressBalance 标 TODO）。</p></div>
  </div>
  <div class="note"><strong>口径：</strong>「已实装」指方块/模型/配方已在磁盘；「未实机」指本页没有实机截图。
  staging 只镜像本页用到的实际模型/贴图；退役的 filter_press_* 与待定的 cell_* / tower_* 暂不写入。</div>
</section>
"""


def flow_html():
    cards = []
    for num, name, sub, steps in FLOW:
        step_html = []
        for title, machine, status, note in steps:
            step_html.append(
                f'<div class="step {status}"><b>{esc(title)}</b><span class="mach">{esc(machine)}</span>'
                f'<p>{esc(note)}</p></div>')
        cards.append(
            f'<article class="flow-group"><div class="fg-head"><span class="fg-num">{num}</span>'
            f'<span class="fg-name">{esc(name)}</span></div><div class="fg-sub">{esc(sub)}</div>'
            f'<div class="step-list">{"".join(step_html)}</div></article>')
    return f"""
<section id="flow">
  <div class="sec-head"><span class="sec-num">01</span><h2>工艺总览</h2></div>
  <p class="lead">一条从粗矿到终端的实际链路。每步都对应一条实际 JSON 配方（见 04）；
  机器状态全部<b>已实装</b>：应力=Create 轴、FE=电、热=配方加热条件。数值能照 JSON 的照 JSON。</p>
  <div class="flow-groups">{"".join(cards)}</div>
  <div class="note"><strong>务实 v1：</strong>分离用 Create 盆配方而不是萃取塔；钕电解复用现有电解池而不是新 3×3×2 槽；
  压滤用「板框压滤机 filter_press」（3×2×3 正式多方块）而不是自定义 1×1×2 板框机。退役 / 待定项见 03。</div>
</section>
"""


def legend_html():
    items = []
    for key in ("stress", "fe", "heat", "fluid", "item"):
        label, color = PORT_META[key]
        items.append(f'<span><i class="pdot {key}"></i>{label} · {color}</span>')
    return ('<div class="legend"><b class="legend-title">端口 / 动力</b>' + "".join(items) +
            '<span class="legend-note">应力=铜 · FE=蓝 · 热=烧橙 · 流体=青 · 物品=橙；端口随 FACING。</span></div>')


def machine_card_html(m):
    port_html = "".join(
        f'<div class="port">{port_dots(kinds)}<span>{esc(label)}</span></div>'
        for label, kinds in m["ports"])
    viewer = f"""<div class="mc-viewer viewer-shell">
      <canvas class="voxel-canvas" data-viewer="block" data-model="{esc(m['model'])}" data-scene="simple"></canvas>
      <div class="svg-power"><span class="svg-power-label">动力</span>{power_badges(m['power_types'])}</div>
      <div class="viewer-bar"><span class="viewer-hint">拖拽旋转 · 滚轮缩放 · 右键/Shift 平移</span>
      <button class="vbtn" data-reset>重置</button>
      <label class="vcheck"><input type="checkbox" data-labels checked> 端口标签</label>
      {('<label class="vcheck"><input type="checkbox" data-kinetic checked> 接轴</label>' if m.get("kinetic") else '')}</div>
    </div>"""
    extra = interop_html(m["interop"]) if "interop" in m else ""
    return f"""
<article class="machine-card new" id="m-{m['id']}">
  {viewer}
  <div class="mc-info">
    <div class="mc-head">
      <div><div class="mc-kicker">{esc(m['kicker'])}</div><h3>{esc(m['name'])}</h3><code>{esc(m['en'])} · {m['id']}</code></div>
      <span class="pill live">已实装</span>
    </div>
    <p class="mc-desc">{esc(m['desc'])}</p>
    <div class="facts">
      <div class="fact"><b>尺寸 / 形态</b><span>{esc(m['size'])}</span></div>
      <div class="fact"><b>动力</b><span>{esc(m['power'])}</span></div>
      <div class="fact"><b>模型</b><span>1 × 1 格 · src 已实装模型（在线渲染）</span></div>
      <div class="fact"><b>UI</b><span>{esc(m['ui'])}</span></div>
    </div>
    <p class="mc-desc" style="margin-top:6px">{esc(m['interact'])}</p>
    <div class="power-block">
      <div class="pb-head"><h4>动力接口（按现实）</h4><div>{power_badges(m['power_types'])}</div></div>
      <p>{esc(m['power_reality'])}</p>
    </div>
    <div class="mc-cols">
      <div><h4>端口 / 交互面</h4><div class="port-list">{port_html}</div></div>
      <div class="mc-note"><h4>取舍</h4><p>{esc(m['note'])}</p></div>
    </div>
  </div>
  {extra}
</article>
"""


def machines_html():
    cards = "".join(machine_card_html(m) for m in NEW_MACHINES)
    other = "".join(
        f'<article class="reused-card">{icon_svg(icon)}'
        f'<div class="rc-body"><div class="rc-top"><b>{esc(name)}</b><span class="pill live">已存在</span></div>'
        f'<p>{esc(role)}</p><div class="rc-meta">{power_badges(types)}</div></div></article>'
        for name, icon, role, types in OTHER_REUSED)
    si = STAGING_INFO
    return f"""
<section id="machines">
  <div class="sec-head"><span class="sec-num">02</span><h2>机器图鉴 · 实际实装</h2></div>
  <p class="lead">4 台机器用<b>内联 3D 查看器</b>渲染 <b>src 里已实装的真实模型</b>（贴图也是实际 16×16 / 池体贴图）。
  压滤用板框压滤机 filter_press（3×2×3 正式多方块）；磁场压机应力 + FE；电解池 FE；化学反应池是 Create 盆（应力 + 加热）；抛光工位应力。
  应力=实际转动轴；FE=电；热=配方加热条件。</p>
  {legend_html()}
  <h3 class="subhead">主线机器 · 4 台（1 新 + 3 复用）</h3>
  <div class="machine-stack">{cards}</div>
  <p class="table-note">3D 场景里的 Create 方块（工作盆、置物台、传送带、轴、齿轮、管道、泵、漏斗）是 viewer 示意道具；
  它们本身就是游戏里已存在的 Create 方块，不写入 staging。</p>
  <h3 class="subhead">其余复用的既有机器</h3>
  <div class="reused-grid">{other}</div>
  <div class="staging-box"><b>staging：实际资产镜像（可对照 src）</b>
    <div><code>预览/稀土提纯线/staging/assets/unit_operations/</code></div>
    <div>{si.get('machines', 0)} 台机器 · {si.get('textures', 0)} 张贴图 · {si.get('files', 0)} 个文件（含 manifest）</div>
    <div>manifest：<code>staging/manifest.json</code> · SHA <code>{si.get('manifest_sha', '')[:12]}</code></div>
    <div>退役的 filter_press_bottom|top 不再写入；cell_* / tower_* 为大型机器待定（暂不入 staging，非删除）。</div>
  </div>
</section>
"""


def retired_html():
    cards = []
    svgs = {"custom-filter-press": svg_filter_press(),
            "molten-salt-cell": svg_electrolysis(),
            "extraction-tower": svg_tower(5)}
    svgs = {k: v.replace("<svg ", '<svg style="width:100%;height:auto;display:block" ', 1)
            for k, v in svgs.items()}
    for r in RETIRED:
        why = "".join(f"<li>{esc(x)}</li>" for x in r["why"])
        cards.append(f"""
<article class="machine-card new retired-card" id="r-{r['id']}">
  <div class="mc-viewer viewer-shell"><div class="retired-svg">{svgs[r['id']]}</div>
    <div class="viewer-bar"><span class="viewer-hint">设计稿静态示意图（{esc(r['label'])}）</span></div></div>
  <div class="mc-info">
    <div class="mc-head"><div><div class="mc-kicker">{esc(r['kicker'])}</div><h3>{esc(r['name'])}</h3></div>
      <span class="pill {r['label_class']}">{esc(r['label'])}</span></div>
    <ul class="build-notes">{why}</ul>
  </div>
</article>""")
    return f"""
<section id="retired">
  <div class="sec-head"><span class="sec-num">03</span><h2>退役 / 大型机器待定（设计保留）</h2></div>
  <p class="lead">自定义 <b>1×1×2 压滤机已退役</b>（压滤改走板框压滤机 filter_press，3×2×3 正式多方块；旧 Create 压机 + 工作盆过渡做法已退役）；
  <b>3×3×2 熔盐电解槽</b> 与 <b>N=3–8 萃取塔</b> 是<b>大型机器待定（设计保留）</b> —— <b>不是被否掉</b>，
  留到未来评估；v1 先用现有电解池 / Create 盆分离。</p>
  <div class="machine-stack">{"".join(cards)}</div>
  <div class="note"><strong>资产处理：</strong>staging 暂不含 <code>cell_*</code>、<code>tower_*</code>、
  <code>filter_press_bottom</code>/<code>filter_press_top</code>；其中 <code>cell_*</code>/<code>tower_*</code>
  是<b>待定保留</b>（不删设计、不进本页主线），<code>filter_press_bottom/top</code> 已退役。</div>
</section>
"""


def recipe_table_html():
    total = len(RECIPE_FILES)
    groups = []
    n = 0
    for gid, gname, ids in RECIPE_GROUPS:
        groups.append(f'<tr class="grp"><td colspan="6">{gid} · {esc(gname)}</td></tr>')
        for rid in ids:
            r = RECIPES[rid]
            n += 1
            ins, outs = recipe_io(r)
            note = recipe_note(rid)
            note_html = esc(note) if note else ""
            groups.append(
                f'<tr><td class="rn">{n:02d}</td>'
                f'<td class="rmach">{esc(recipe_machine(r))}<div class="rid">{code(rid)}</div></td>'
                f'<td>{esc(" + ".join(ins))}</td>'
                f'<td>{esc(" + ".join(outs))}</td>'
                f'<td class="ren">{power_badges(recipe_power(r))}<div class="rtime">{esc(recipe_time(r))}</div>'
                f'<div class="rcond">{esc(recipe_cond(r))}</div></td>'
                f'<td class="rnote">{note_html}<div class="rstatus"><span class="pill live">已实装</span></div></td></tr>')
    return f"""
<section id="recipes">
  <div class="sec-head"><span class="sec-num">04</span><h2>配方表 · 读自实际 JSON</h2></div>
  <p class="lead">共 <b>{total}</b> 条，全部由脚本运行时读取
  <code>data/unit_operations/recipe/*.json</code> 生成：输入/输出/概率/时间照 JSON。
  JSON 未写的（电解 100 刻·64 FE/t、抛光 140 刻·水 250 mB、压机周期）在「耗时」里标注来源；
  代码占位值标 TODO。</p>
  <div class="table-wrap">
    <table class="recipe-table">
      <thead><tr><th>#</th><th>机器 / 配方</th><th>输入</th><th>输出</th><th>动力 / 耗时</th><th>备注</th></tr></thead>
      <tbody>{"".join(groups)}</tbody>
    </table>
  </div>
  <div class="note"><strong>re_* 与辅料实际配方：</strong>re_crush_monazite、re_crush_bastnasite、re_bastnasite_roast、re_monazite_caustic、re_bastnasite_acid、
  re_monazite_dissolve、re_filter_press、re_purify_filtrate、re_sulfate_purified、re_extract_load、re_extract_strip、
  pcl3_synthesis、p507_synthesis、p507_regen、filter_cloth、molten_salt。
  压滤机器配方就是 <code>re_filter_press</code>（板框压滤机 filter_press）；另有 electrolytic_neodymium、rock_polish_wafer_ceria 与 4 条 ndfeb_*。</div>
</section>
"""


def compare_html():
    return f"""
<section id="compare">
  <div class="sec-head"><span class="sec-num">05</span><h2>动力 / 形态对比</h2></div>
  <p class="lead">该电的电、该转的转：应力=机械旋转，FE=电，热=配方加热条件。每台机器的动力与形态如下。</p>
  <div class="table-wrap">
    <table class="layer-table cmp-table">
      <thead><tr><th>机器</th><th>footprint / 形态</th><th>动力</th><th>料怎么进/出</th><th>动画 / UI</th></tr></thead>
      <tbody>
        <tr><td><b>压滤</b></td><td>板框压滤机 filter_press（3×2×3）</td><td>应力 + FE</td><td>矿浆+滤布进压滤机；滤液+滤饼出压滤机</td><td>中控台面板 / 多方块成型校验</td></tr>
        <tr><td><b>磁场压机</b></td><td>1×1 C 型机架 + 压头 + 线圈</td><td>应力（8 SU TODO）+ FE（500/压 TODO）</td><td>磁粉在台/带；生坯留台/带</td><td>压头动画；无取向质量系统 / 无 GUI</td></tr>
        <tr><td><b>电解池</b></td><td>单方块池（复用）</td><td>FE（64 FE/t；容量 20000）</td><td>阳极 + 阴极 + 熔盐 → 钕锭</td><td>护目镜 FE/进度读数</td></tr>
        <tr><td><b>化学反应池</b></td><td>单方块池（Create 盆子类）</td><td>应力（搅拌）+ 加热（配方）</td><td>盆配方物品/流体</td><td>Create 盆自带界面</td></tr>
        <tr><td><b>抛光工位</b></td><td>单方块工位（复用）</td><td>应力（KINETIC；140 刻；水 250 mB）</td><td>硅片 + CeO₂ + 水 → 抛光硅片</td><td>工位进度读数</td></tr>
      </tbody>
    </table>
  </div>
  <div class="note"><strong>口径：</strong>磁场压机的 SU/FE 与容量是 MagneticPressBalance 里的占位值（TODO）；
  电解池 64 FE/t × 100 刻、抛光 140 刻 / 250 mB 读自 StationBalance / ElectrolysisBalance，不在配方 JSON 里。</div>
</section>
"""


def texture_audit_html():
    a = TEXTURE_AUDIT
    sm = a["summary"]
    cards = []
    for it in a["items"]:
        cls = "live" if it["clean"] else "tune"
        tag = "干净" if it["clean"] else "复核"
        dith = "有" if it["dithering"] else "无"
        w, h = it["size"]
        if it["clean"]:
            verdict = "平涂机件：iso 0、无近白、无抖动。"
        elif it["iso"] == 0:
            verdict = f"平涂/图集：iso 0、无抖动，但有近白高光 {it['near_white']} px（亮面），非严格「无近白」。"
        else:
            verdict = (f"非平涂面板：iso {it['iso']}、近白 {it['near_white']}、抖动 {dith}"
                       f"（网格/网纹/高光细节，非机件平涂画法）。")
        cards.append(f"""
<article class="tex-card">
  <div class="tex-head"><code>{esc(it['id'])}</code><span class="pill {cls}">{tag}</span></div>
  <div class="tex-pair"><figure><img src="{TEXTURE_DATA[it['id']]}" alt="{esc(it['id'])}"
    style="max-width:120px;max-height:120px;image-rendering:pixelated"></figure></div>
  <div class="tex-metrics">尺寸 <b>{w}×{h}</b> · 唯一色 <b>{it['unique_colors']}</b> · 近白 <b>{it['near_white']}</b> · iso <b>{it['iso']}</b> · 抖动 {dith}</div>
  <p>{verdict}</p>
</article>""")
    pair_rows = "".join(
        f"<tr><td><code>{esc(p['a'])}</code> / <code>{esc(p['b'])}</code></td><td>{p['ratio']*100:.1f}%</td>"
        f"<td>{'是' if p['md5_identical'] else '否'}</td></tr>"
        for p in a["pairs"])
    return f"""
<section id="textures">
  <div class="sec-head"><span class="sec-num">06</span><h2>贴图审查 · 只审实际用到的贴图</h2></div>
  <p class="lead">本页只审 <b>{sm['textures']} 张主线机器实际用到的贴图</b>（来自 src，不是本脚本合成）。
  判据：干净 = iso 0 + 无近白 + 无抖动；「复核」= 含面板网纹/格点/高光细节的非平涂贴图。</p>
  <div class="staging-box"><b>硬指标</b>
    <div>干净 <b>{sm['clean']}</b> 张 · 复核 <b>{sm['review']}</b> 张 · iso 总数 <b>{sm['iso_total']}</b> · 近白 <b>{sm['near_white_total']}</b> · 抖动 <b>{'有' if sm['dithering'] else '无'}</b></div>
    <div>同尺寸两两比较 · 完全相同 md5 <b>{sm['identical_pairs']}</b> 对 · ≥85% 高相似（非完全相同）<b>{sm['high_pairs']}</b> 对 · 最高 <b>{sm['max_similarity']*100:.1f}%</b>（<code>{esc(sm['max_pair'])}</code>）</div>
  </div>
  <div class="tex-grid">{"".join(cards)}</div>
  <div class="table-wrap">
    <table class="ref-table">
      <thead><tr><th>最高相似度 pair（同尺寸，前 8）</th><th>相同像素比</th><th>md5 完全相同</th></tr></thead>
      <tbody>{pair_rows}</tbody>
    </table>
  </div>
  <p class="table-note"><b>不复制判读：</b>16×16 机件（filter_press_body / machine_dark / machine_copper / machine_blue / port_fe）
  为平涂机件、iso 0 无近白；<code>upstream_station_parts</code>（128×128 工位图集）iso 0 但含若干近白亮面，
  归「图集·有近白」；<code>electrolysis_pool</code> 与 <code>chemistry_pool</code> 都是 64×64 池体贴图，共用同一套池壳布局
  （同尺寸相同像素比约 75%）、含格点/网纹与近白高光 ⇒ 归入「复核」（同族池共用贴图是否可接受，后续可再统一）。</p>
</section>
"""


def reference_html():
    rows = [
        ("压滤",
         "自定义 1×1×2 板框压滤机：独立流体罐 / 物品端口 / 进浆→压榨→吹洗→开板→卸饼周期。",
         "板框压滤机 filter_press（3×2×3 正式多方块，机器配方 re_filter_press；压滤头已移除）；矿浆/滤液走压滤机流体口，滤布/滤饼走物品口，中控台面板。",
         "复用 Create 生态、实装成本低。"),
        ("电解",
         "3×3×2 熔盐电解槽：FE + 岩浆加热格 + 盐浴流体罐 + 电极 + 逐块拼结构检测。",
         "复用现有 electrolysis_pool：FE + 阳极/阴极 + 熔盐，跑 electrolytic_neodymium。",
         "大型机器待定（设计保留），非否掉；v1 先用现有电解池（已能 Nd₂O₃→Nd）。"),
        ("分离",
         "N=3–8 级联萃取塔：竖直 3×3×N，级数=高度，水相/有机相逆流 + 酸洗再生，塔本体 FE。",
         "Create 盆两级配方 re_extract_load（NaOH 皂化 P507 → 负载萃取剂）+ re_extract_strip（硫酸反萃 → CeO₂ + 60% Nd₂O₃ + 50% La₂O₃ + spent_extractant；4 产出上限）。",
         "大型机器待定（设计保留），非否掉；v1 先用 Create 盆两级分离。"),
        ("钕铁硼",
         "完整粉末冶金线：甩片 / 氢破 / 气流磨 / 取向 / 烧结 / 镀层。",
         "ndfeb_alloy（加热混合）→ ndfeb_powder（粉碎）→ ndfeb_green_compact（磁场压机，应力+FE）→ ndfeb_magnet（鼓风烧结）。",
         "务实 4 步先立路线；磁压机只做「压机 + FE」。"),
        ("CMP",
         "新建 CMP 专用机器。",
         "复用抛光工位 + rock_polish_wafer_ceria（硅片 + CeO₂ + 水 → 抛光硅片）。",
         "机器已存在，CeO₂ 来自 re_extract_strip。"),
        ("化学池",
         "自定义萃取/反应设备。",
         "复用 chemistry_pool（BasinBlockEntity 子类）：create:mixing 直接跑；压滤用板框压滤机 filter_press（3×2×3 正式多方块）。",
         "Create 盆行为开箱即用。"),
    ]
    trs = "".join(
        f"<tr><td><b>{esc(a)}</b></td><td>{esc(b)}</td><td>{esc(c)}</td><td>{esc(d)}</td></tr>"
        for a, b, c, d in rows)
    return f"""
<section id="reference">
  <div class="sec-head"><span class="sec-num">07</span><h2>参考与差异 · 设计稿 vs v1 实装</h2></div>
  <p class="lead">下面逐项写清<b>设计稿</b>想要什么、<b>v1 实装</b>实际落成什么、以及为什么这样取舍。
  总原则：优先复用 Create / 现有机器，别过度理想化。</p>
  <div class="table-wrap">
    <table class="ref-table">
      <thead><tr><th>工段</th><th>设计稿</th><th>v1 实装</th><th>取舍原因</th></tr></thead>
      <tbody>{trs}</tbody>
    </table>
  </div>
  <div class="difficulty-grid" style="margin-top:14px">
    <div class="dcard"><h3>为什么「务实 v1」</h3><p>自定义板框压滤、3×3×2 电解槽、多级萃取塔都会带来大量自定义存储/流体/GUI/结构检测/平衡工作。
    用 Create 工作盆 + 少量新方块（磁场压机；压滤用板框压滤机 filter_press（3×2×3 正式多方块））+ 现有电解池/化学池/抛光工位，能以低得多的成本把整条链跑通。</p></div>
    <div class="dcard"><h3>保留的「真实感」</h3><p>分离仍是湿法冶金思路（P507 + 硫酸 + 加热，Ce/Nd/La 概率分离）；
    磁体仍是合金→制粉→压制→烧结；电解仍是阳极/阴极/熔盐。务实不等于失真。</p></div>
  </div>
</section>
"""


def scope_html():
    si = STAGING_INFO
    return f"""
<section id="scope">
  <div class="sec-head"><span class="sec-num">08</span><h2>边界与更新口径</h2></div>
  <div class="scope-grid">
    <div class="scope-card"><h3>已实装数据 / 未实机</h3><p>方块/模型/配方已在磁盘（jar {JAR} / {BUILD}）；本页未实机截图，3D 用真实模型在线渲染。</p></div>
    <div class="scope-card"><h3>只做稀土机器与配方</h3><p>矿石来源不在本页；本页只覆盖稀土提纯 + 钕金属 + 钕铁硼 + CMP。</p></div>
    <div class="scope-card"><h3>唯一写口</h3><p>本页与 staging 由 <code>工具/gen_re_preview.py</code> 生成；只写
    <code>预览/稀土提纯线/index.html</code> 与 <code>staging/</code>。跑两次逐字节相同。</p></div>
    <div class="scope-card"><h3>机器来自 src</h3><p>卡片模型/贴图直接读 <code>src/main/resources/assets/unit_operations</code>，
    不做没必要的新模型；staging 是实际资产镜像。</p></div>
    <div class="scope-card"><h3>1m 体素尺度</h3><p>1 方块 = 16×16×16 模型单位；只轴对齐长方体；元素坐标取自实际模型（机件 0..16，池体有少量越界的玻璃/接管，Minecraft 允许）；贴图 16×16（池体 64×64、工位图集 128×128）。</p></div>
    <div class="scope-card"><h3>离线自包含</h3><p>0 外链 / 0 CDN；内联 Canvas 3D + base64 贴图；双击 file:// 可看；手机宽度由表格内滚动兜底。</p></div>
    <div class="scope-card"><h3>数值纪律</h3><p>能照 JSON 的照 JSON；代码占位值标 TODO；不把趋势/占位伪装成实测值。</p></div>
  </div>
  <div class="note"><strong>更新口径：</strong>稀土提纯的机器、配方、取舍继续用这一页；不新建第二个机器预览页，避免口径漂移。</div>
</section>
"""

# CSS
# ────────────────────────────────────────────────────────────────────────────

CSS = r"""
:root{
  --bg:#1c1a17; --bg2:#211e1a; --panel:#26231F; --panel2:#2d2923;
  --line:#3d3832; --line2:#554d43; --fg:#ece5d8; --dim:#A8A292; --mute:#7d766b;
  --orange:#C4602A; --orange2:#96481E; --copper:#b5763a;
  --fe:#4a86c8; --fluid:#4f9f9f; --item:#C4602A; --stress:#b5763a; --heat:#96481E;
  --ok:#8fbf8f; --warn:#d9a066; --bad:#c9705f;
  --sans:"Noto Sans SC","Microsoft YaHei","Segoe UI",system-ui,sans-serif;
  --mono:"Cascadia Code","Consolas","Courier New",monospace;
  --radius:12px; --shadow:0 18px 40px rgba(0,0,0,.35);
  color-scheme:dark;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  margin:0; color:var(--fg); font:15px/1.7 var(--sans);
  background:
    radial-gradient(900px 520px at 18% -8%, rgba(196,96,42,.10), transparent 62%),
    linear-gradient(rgba(168,162,146,.035) 1px, transparent 1px) 0 0/32px 32px,
    linear-gradient(90deg, rgba(168,162,146,.035) 1px, transparent 1px) 0 0/32px 32px,
    var(--bg);
  padding-left:max(16px, env(safe-area-inset-left, 0px));
  padding-right:max(16px, env(safe-area-inset-right, 0px));
  -webkit-font-smoothing:antialiased;
}
[hidden]{display:none!important}
img,svg{max-width:100%}
a{color:var(--orange)}
a:focus-visible,button:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid var(--orange);outline-offset:2px}
h1,h2,h3,h4{text-wrap:balance}
code{font:11px/1.45 var(--mono);color:#d8cfbc;background:#15130f;padding:1px 4px;border-radius:4px;overflow-wrap:anywhere}
.wrap{width:100%;max-width:1240px;margin:0 auto}

.nav{position:sticky;top:0;z-index:60;background:rgba(28,26,23,.94);border-bottom:1px solid var(--line);backdrop-filter:blur(12px)}
.nav-inner{max-width:1240px;margin:0 auto;display:flex;gap:2px;align-items:center;overflow-x:auto;scrollbar-width:none;padding:7px 2px}
.nav-inner::-webkit-scrollbar{display:none}
.nav a{flex:none;color:var(--dim);text-decoration:none;font-size:12.5px;padding:6px 10px;border-radius:7px;white-space:nowrap}
.nav a:hover,.nav a.active{color:var(--fg);background:#2b2620}
.nav a.active{color:var(--orange);font-weight:700}
.nav-brand{color:var(--orange);font:700 12px var(--mono);letter-spacing:.08em;padding-right:10px;margin-right:4px;border-right:1px solid var(--line);white-space:nowrap}

.hero{padding:46px 0 34px;border-bottom:1px solid var(--line)}
.eyebrow{font:600 11px/1.4 var(--mono);letter-spacing:.18em;text-transform:uppercase;color:var(--orange)}
h1{font:700 clamp(34px,5.4vw,60px)/1.06 var(--sans);letter-spacing:-.025em;margin:12px 0}
h1 span{color:#c9a27e}
.hero-tag{font:600 12px var(--mono);letter-spacing:.1em;color:var(--mute);margin:-2px 0 12px}
.hero-sub{color:var(--dim);font-size:16px;max-width:980px;margin:0}
.hero-sub b{color:var(--fg)}
.badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:20px}
.badge{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);border-radius:999px;padding:5px 11px;font-size:12px;color:var(--dim);background:#24211c}
.badge b{color:var(--fg);font-family:var(--mono);font-weight:600}
.badge.bad{color:#e5a06a;border-color:#6a3b22;background:#2a1a12}
.badge.warn{color:var(--warn);border-color:#5a3a24;background:#241a12}

section{padding:38px 0 12px;border-top:1px solid var(--line);scroll-margin-top:56px}
section:first-of-type{border-top:none}
.sec-head{display:flex;flex-wrap:wrap;align-items:flex-end;gap:10px 16px;margin-bottom:6px}
.sec-num{font:700 12px var(--mono);letter-spacing:.12em;color:var(--orange);white-space:nowrap}
h2{font:700 clamp(24px,3.2vw,36px)/1.2 var(--sans);margin:0}
h3.subhead{font:600 15px var(--sans);color:var(--orange);margin:26px 0 4px}
.lead{color:var(--dim);max-width:1000px;margin:8px 0 16px;font-size:14px}
.lead b{color:var(--fg)}
.note{border-left:3px solid var(--orange);background:#241d16;padding:10px 14px;border-radius:0 8px 8px 0;color:#d8cdbc;font-size:13px;margin:16px 0}
.note.warn{border-left-color:var(--warn);background:#241a12;color:#e2d5c2}
.note strong{color:var(--fg)}
.table-note{font-size:12px;color:var(--mute);margin:8px 0 0}
.table-note b{color:var(--warn)}

.pill{display:inline-flex;align-items:center;gap:4px;border-radius:999px;padding:1px 8px;font:600 10.5px var(--mono);white-space:nowrap;border:1px solid var(--line)}
.pill.live{color:var(--ok);border-color:#38543e;background:#18221b}
.pill.design{color:#e5a06a;border-color:#6a3b22;background:#2a1a12}
.pill.spec{color:#e0c08a;border-color:#5e4a28;background:#241d12}
.pill.tune{color:var(--warn);border-color:#5a3a24;background:#241a12}
.pdot{display:inline-block;width:9px;height:9px;border-radius:2px;flex:none;box-shadow:0 0 0 1px rgba(0,0,0,.35)}
.pdot.stress{background:var(--stress)}
.pdot.fe{background:var(--fe)}
.pdot.fluid{background:var(--fluid)}
.pdot.item{background:var(--item)}
.pdot.heat{background:var(--heat)}
.pdot.gas{background:var(--fluid)}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin:0 2px 0 6px;vertical-align:0}
.dot.live{background:var(--ok)}
.dot.design{background:var(--orange)}
.dot.spec{background:var(--warn)}

.status-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;margin:14px 0}
.status-card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:13px 15px;border-top:3px solid var(--line)}
.status-card.new{border-top-color:var(--orange)}
.status-card.live{border-top-color:var(--ok)}
.status-card.spec{border-top-color:var(--warn)}
.status-card.tune{border-top-color:#8a6a45}
.status-card h3{font:600 13px var(--sans);margin:0 0 5px}
.status-card p{font-size:12.5px;color:var(--dim);margin:0;line-height:1.6}

.legend{display:flex;flex-wrap:wrap;gap:7px 14px;align-items:center;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 13px;margin:12px 0;font-size:12px;color:var(--dim)}
.legend span{display:inline-flex;align-items:center;gap:5px}
.legend .legend-note{color:var(--mute);font-size:11.5px}

.flow-groups{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:14px 0;align-items:start}
.flow-group{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:12px 13px;min-width:0}
.fg-head{display:flex;align-items:baseline;gap:8px;border-bottom:1px solid var(--line);padding-bottom:8px}
.fg-num{font:700 11px var(--mono);color:var(--orange);letter-spacing:.1em}
.fg-name{font:700 15px var(--sans)}
.fg-arrow{margin-left:auto;color:var(--mute);font-family:var(--mono);font-size:12px}
.fg-sub{display:block;font-size:10.5px;color:var(--mute);margin:6px 0 10px;line-height:1.45}
.step-list{border-left:1px solid var(--line);margin-left:4px;padding-left:14px}
.step{position:relative;padding:0 0 10px}
.step:last-child{padding-bottom:0}
.step::before{content:"";position:absolute;left:-18px;top:6px;width:7px;height:7px;border-radius:50%;background:var(--mute);box-shadow:0 0 0 2px var(--panel)}
.step.live::before{background:var(--ok)}
.step.design::before{background:var(--orange)}
.step.spec::before{background:var(--warn)}
.step b{font-size:13px}
.step .mach{display:inline-flex;align-items:center;margin-left:5px;font:600 10px var(--mono);color:var(--dim);background:#1b1916;border:1px solid #332f29;border-radius:999px;padding:0 6px;white-space:nowrap;max-width:100%;overflow:hidden;text-overflow:ellipsis;vertical-align:1px}
.step p{margin:3px 0 0;font-size:10.8px;color:var(--mute);line-height:1.5}

.machine-stack{display:grid;gap:14px;margin:12px 0}
.machine-card{display:grid;grid-template-columns:minmax(250px,370px) minmax(0,1fr);gap:18px;background:linear-gradient(180deg,var(--panel),#221f1b);border:1px solid var(--line);border-left:3px solid var(--orange);border-radius:var(--radius);padding:15px;box-shadow:var(--shadow);min-width:0}
.mc-svg{background:radial-gradient(circle at 50% 44%,#302b24 0%,#191613 78%);border:1px solid var(--line);border-radius:10px;padding:6px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;min-height:250px;min-width:0}
.mc-svg svg{width:100%;height:auto;max-height:520px;display:block}
.mc-info{min-width:0}
.mc-head{display:flex;align-items:flex-start;gap:10px;justify-content:space-between}
.mc-kicker{font:600 10px var(--mono);letter-spacing:.1em;color:var(--orange);text-transform:uppercase}
.mc-head h3{font:700 22px/1.25 var(--sans);margin:3px 0 2px}
.mc-head code{font-size:10.5px;color:#8b8478;background:none;padding:0}
.mc-desc{font-size:12.8px;color:var(--dim);margin:8px 0 10px;line-height:1.65}
.facts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:10px 0}
.fact{background:#211e1a;border:1px solid #332f29;border-radius:8px;padding:7px 9px;min-width:0}
.fact b{display:block;font:600 10px var(--mono);letter-spacing:.08em;color:var(--mute);text-transform:uppercase;margin-bottom:2px}
.fact span{font-size:12px;color:var(--fg);overflow-wrap:anywhere}
.mc-cols{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:12px;margin-top:10px}
.mc-cols h4,.loop-box h4{margin:0 0 6px;font:600 11px var(--mono);letter-spacing:.08em;color:var(--mute);text-transform:uppercase}
.port-list{display:grid;grid-template-columns:1fr;gap:5px}
.port{display:flex;align-items:center;gap:7px;font-size:11.8px;color:var(--dim);background:#211e1a;border:1px solid #332f29;border-radius:7px;padding:5px 8px;min-width:0}
.port span{min-width:0;overflow-wrap:anywhere}
.mc-note{background:#211e1a;border:1px solid #332f29;border-radius:8px;padding:9px 11px}
.mc-note p{font-size:11.5px;color:var(--dim);margin:0;line-height:1.6}

.legend-title{font:700 10px var(--mono);letter-spacing:.08em;color:var(--orange);text-transform:uppercase;padding-right:4px}
.pbadge{display:inline-flex;align-items:center;gap:4px;border-radius:999px;padding:1px 8px;font:700 10.5px var(--mono);border:1px solid var(--line);white-space:nowrap}
.pbadge.stress{color:#e5b07a;border-color:#6a4a28;background:#2a2118}
.pbadge.fe{color:#8ab4e6;border-color:#2e4a6a;background:#18202a}
.pbadge.heat{color:#e5a06a;border-color:#6a3b22;background:#2a1a12}
.svg-power{display:flex;flex-wrap:wrap;gap:5px;align-items:center;justify-content:center;font:600 9.5px var(--mono);color:var(--mute);padding-bottom:2px}
.svg-power-label{color:var(--mute);letter-spacing:.06em}
.power-block{background:#241d16;border:1px solid #4a3a28;border-left:3px solid var(--orange);border-radius:0 8px 8px 0;padding:8px 10px;margin:10px 0}
.power-block .pb-head{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:4px}
.power-block h4{margin:0;font:600 10.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--orange)}
.power-block p{font-size:11.5px;color:var(--dim);margin:0;line-height:1.55}
.mc-extra{grid-column:1/-1;background:#211e1a;border:1px solid #332f29;border-radius:10px;padding:12px 14px;margin-top:4px;min-width:0}
.extra-head{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.extra-head h4{margin:0;font:600 11px var(--mono);letter-spacing:.08em;color:var(--orange);text-transform:uppercase}
.extra-lead{font-size:12px;color:var(--dim);margin:6px 0 10px;line-height:1.65}
.interop-grid{display:grid;grid-template-columns:1fr;gap:10px;align-items:start}
.interop-rows{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;min-width:0}
.irow{display:grid;grid-template-columns:64px minmax(0,1fr);gap:8px;background:#26231F;border:1px solid #332f29;border-radius:7px;padding:6px 8px;min-width:0}
.irow b{font:600 10.5px var(--mono);color:var(--orange)}
.irow p{font-size:11.5px;color:var(--dim);margin:0;line-height:1.55}
.interop-fig{background:#191613;border:1px solid #332f29;border-radius:8px;padding:6px;min-width:0;overflow-x:auto}
.interop-fig svg{width:100%;height:auto;display:block}
.depot-path{display:flex;flex-wrap:wrap;gap:6px 10px;background:#241d16;border-left:3px solid var(--orange);border-radius:0 7px 7px 0;padding:7px 10px;margin-top:10px;font-size:11.5px;color:var(--dim)}
.depot-path b{color:var(--orange);font-family:var(--mono);font-size:10.5px}
.why{font-size:11px;color:var(--mute);margin:8px 0 0;line-height:1.55}
.build-flow{background:#241d16;border:1px solid #4a3a28;border-radius:10px;padding:10px 13px;margin:12px 0}
.bf-title{font:700 10.5px var(--mono);letter-spacing:.1em;color:var(--orange);text-transform:uppercase}
.bf-steps{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:7px 0;font-size:12px;color:var(--fg)}
.bf-steps span{background:#2d2923;border:1px solid #4a4338;border-radius:999px;padding:3px 9px;white-space:nowrap}
.bf-steps i{color:var(--orange);font-style:normal;font-family:var(--mono)}
.build-flow p{font-size:11.5px;color:var(--mute);margin:0;line-height:1.6}
.build-facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:6px;margin:8px 0}
.bfact{background:#26231F;border:1px solid #332f29;border-radius:7px;padding:6px 8px;min-width:0}
.bfact b{display:block;font:600 9.5px var(--mono);color:var(--mute);text-transform:uppercase;letter-spacing:.04em}
.bfact span{font-size:11.5px;color:var(--fg);overflow-wrap:anywhere}
.layer-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:10px 0}
.layer-grid figure{margin:0;background:#191613;border:1px solid #332f29;border-radius:8px;padding:6px;min-width:0}
.layer-fig{display:flex;justify-content:center;align-items:center;min-height:150px}
.layer-fig svg{width:100%;height:auto;max-height:340px;display:block}
.layer-grid figcaption{font:10px var(--mono);color:var(--mute);text-align:center;margin-top:4px;line-height:1.4}
.build-notes{margin:8px 0 0;padding-left:18px;font-size:11.5px;color:var(--dim);line-height:1.6}
.build-notes li{margin:3px 0}
.rc-power{display:flex;flex-wrap:wrap;gap:4px;align-items:center}
.viewer-shell{background:radial-gradient(circle at 50% 42%,#302b24 0%,#191613 78%);border:1px solid var(--line);border-radius:10px;padding:6px;display:flex;flex-direction:column;gap:5px;min-width:0}
.mc-viewer{min-height:0}
.voxel-canvas{width:100%;height:360px;display:block;background:#191613;border-radius:6px;touch-action:none;cursor:grab}
.voxel-canvas:active{cursor:grabbing}
.tower-canvas{height:560px}
.logi-viewer{margin-top:10px}
.logi-viewer .voxel-canvas{height:420px}
.viewer-bar{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;font:10.5px var(--mono);color:var(--mute)}
.viewer-hint{flex:1 1 180px;line-height:1.4}
.vbtn{appearance:none;cursor:pointer;border:1px solid var(--line);background:#241f1a;color:var(--dim);border-radius:6px;padding:2px 8px;font:10.5px var(--mono)}
.vbtn:hover{color:var(--fg);border-color:var(--line2)}
.vcheck{display:inline-flex;align-items:center;gap:4px;white-space:nowrap;cursor:pointer}
.vcheck input{accent-color:var(--orange)}
.staging-box{background:#211e1a;border:1px solid #332f29;border-radius:10px;padding:10px 13px;margin:12px 0;font-size:11.5px;color:var(--dim);line-height:1.7}
.staging-box code{font-size:10.5px}
.staging-list{display:grid;gap:3px;margin-top:6px;font:10.5px/1.5 var(--mono);color:var(--mute);overflow-wrap:anywhere}
.staging-list b{color:var(--orange)}
.layer-table{min-width:780px}
.pattern{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:3px;width:160px}
.pattern span{display:flex;align-items:center;justify-content:center;min-height:34px;background:#26231F;border:1px solid #332f29;border-radius:4px;font:9.5px var(--mono);color:var(--dim);text-align:center;padding:2px;overflow-wrap:anywhere}
.reused-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;margin:12px 0}
.reused-card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:11px;display:flex;gap:9px;align-items:flex-start;min-width:0}
.micon{width:42px;height:38px;flex:none}
.rc-body{min-width:0;flex:1}
.rc-top{display:flex;align-items:center;gap:6px;justify-content:space-between;flex-wrap:wrap}
.rc-top b{font-size:12.5px}
.rc-body p{font-size:11.3px;color:var(--mute);margin:4px 0 6px;line-height:1.55}
.rc-meta{display:flex;align-items:center;gap:5px;font-size:10.5px;color:var(--dim);font-family:var(--mono)}

.tower-layout{display:grid;grid-template-columns:minmax(280px,460px) minmax(0,1fr);gap:16px;margin:14px 0;align-items:start}
.tower-visual{min-width:0}
.tower-svg-wrap{background:radial-gradient(circle at 50% 44%,#302b24 0%,#191613 78%);border:1px solid var(--line);border-radius:12px;padding:8px;display:flex;justify-content:center;align-items:center;min-height:300px}
.tower-figure{width:100%;display:flex;justify-content:center}
.tower-figure svg{width:100%;height:auto;max-height:560px;display:block}
.tower-controls{display:flex;flex-direction:column;gap:9px;margin-top:9px}
.n-buttons{display:flex;gap:6px;flex-wrap:wrap}
.nbtn{appearance:none;cursor:pointer;border:1px solid var(--line);background:#241f1a;color:var(--dim);border-radius:8px;padding:6px 13px;font:600 13px var(--mono)}
.nbtn:hover{color:var(--fg);border-color:var(--line2)}
.nbtn.on{color:#e5a06a;border-color:#6a3b22;background:#2a1a12}
.slider-row{display:flex;align-items:center;gap:10px;background:var(--panel);border:1px solid var(--line);border-radius:9px;padding:8px 11px;font-size:12px;color:var(--dim)}
.slider-row input{flex:1;accent-color:var(--orange);min-width:100px}
.slider-row b{font:700 17px var(--mono);color:var(--orange);min-width:24px;text-align:right}
.tower-side{min-width:0;display:grid;gap:12px}
.mock-ui{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 14px}
.mock-title{font:600 10.5px var(--mono);letter-spacing:.08em;color:var(--orange);text-transform:uppercase;margin-bottom:8px}
.mock-row{display:flex;align-items:center;justify-content:space-between;gap:12px;border-bottom:1px dashed #332f29;padding:6px 0;font-size:12px;color:var(--dim)}
.mock-row:last-child{border-bottom:none}
.mock-row b{color:var(--fg);font-family:var(--mono);font-weight:600;text-align:right;overflow-wrap:anywhere}
.mock-row b i{font-style:normal;font-size:9.5px;color:var(--mute);border:1px solid var(--line);border-radius:4px;padding:0 4px;margin-left:4px}
.mock-select{appearance:none;background:#1b1916;color:var(--fg);border:1px solid var(--line2);border-radius:6px;padding:3px 8px;font:12px var(--sans)}
.loop-box{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 14px}
.loop-box svg{width:100%;height:auto;display:block}
.loop-box p{font-size:11.5px;color:var(--mute);margin:6px 0 0;line-height:1.6}

.table-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:10px;margin:14px 0;background:#181614}
table{border-collapse:collapse;width:100%;font-size:12.5px}
.recipe-table{min-width:980px}
.trend-table{min-width:640px}
th,td{padding:8px 11px;text-align:left;border-bottom:1px solid #2a2621;vertical-align:top}
th{font:600 10.5px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--mute);background:#1b1916;position:sticky;top:0}
tbody tr:last-child td{border-bottom:none}
td.rn{font-family:var(--mono);color:var(--mute);white-space:nowrap}
td.rmach{font-weight:600;color:var(--fg);white-space:normal}
td.rnote{font-size:11.8px;color:var(--dim)}
.rstatus{margin-top:5px}
tr.grp td{background:#211d18;color:var(--orange);font:700 11px var(--mono);letter-spacing:.08em;border-top:1px solid #3a342c}
.e{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:0 7px;margin:1px 4px 1px 0;font:600 10px var(--mono);white-space:nowrap}
.e.stress{color:#e5b07a;border-color:#6a4a28;background:#2a2118}
.e.fe{color:#8ab4e6;border-color:#2e4a6a;background:#18202a}
.e.fluid{color:#8fd0d0;border-color:#2d5555;background:#172222}
.e.heat{color:#e5a06a;border-color:#6a3b22;background:#2a1a12}
.e.gas{color:#8fd0d0;border-color:#2d5555;background:#172222}
.e.none{color:var(--mute);border-color:var(--line)}

.trend-table td{vertical-align:middle}
.trend-table tr.on td{background:#2a2118}
.bar{display:block;width:110px;height:7px;background:#15130f;border:1px solid #332f29;border-radius:999px;overflow:hidden;margin-bottom:2px}
.bar i{display:block;height:100%;background:linear-gradient(90deg,var(--orange2),var(--orange))}
.trend-table small{font:9.5px var(--mono);color:var(--mute)}

.difficulty-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px;margin:14px 0}
.dcard{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:13px 15px;border-top:3px solid var(--orange2)}
.dcard h3{font:600 13.5px var(--sans);margin:0 0 6px;color:var(--fg)}
.dcard p{font-size:12px;color:var(--dim);margin:0;line-height:1.65}
.dcard code{font-size:10.5px}
.compare{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:16px 0}
.compare-col{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:13px 15px}
.compare-col.old{border-left:3px solid var(--mute)}
.compare-col.new{border-left:3px solid var(--orange)}
.compare-col h4{font:600 11px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--mute);margin:0 0 7px}
.cmp-line{font-size:12px;color:var(--fg);margin:5px 0;line-height:1.6;overflow-wrap:anywhere}
.cmp-note{font-size:11.5px;color:var(--mute);margin:8px 0 0;line-height:1.6}

.tex-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px;margin:12px 0}
.tex-card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 12px;min-width:0}
.tex-head{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
.tex-head code{font-size:10px}
.tex-pair{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:8px 0}
.tex-pair figure{margin:0;background:#191613;border:1px solid #332f29;border-radius:6px;padding:4px;text-align:center;min-width:0}
.tex-pair img{width:128px;height:128px;image-rendering:pixelated;display:block;margin:0 auto;max-width:100%}
.tex-pair figcaption{font:9px var(--mono);color:var(--mute);margin-top:3px}
.tex-metrics{font:10px/1.6 var(--mono);color:var(--dim);background:#211e1a;border:1px solid #332f29;border-radius:6px;padding:6px 8px;overflow-wrap:anywhere}
.tex-metrics b{color:var(--fg)}
.tex-card p{font-size:11px;color:var(--mute);margin:7px 0 0;line-height:1.55}
.tex-md5{font:9px var(--mono);color:var(--mute);margin-top:5px;overflow-wrap:anywhere}
.ref-table{min-width:820px}
.cmp-table{min-width:1100px}
.check-list{display:grid;gap:7px;margin:12px 0}
.check{display:flex;gap:9px;align-items:flex-start;font-size:12.5px;color:var(--dim);background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:8px 12px}
.check .ok{color:var(--ok);font-weight:700;flex:none}
.check b{color:var(--fg)}
.scope-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px;margin:14px 0}
.scope-card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.scope-card h3{font:600 13px var(--sans);margin:0 0 5px}
.scope-card p{font-size:12px;color:var(--dim);margin:0;line-height:1.62}
.scope-card code{font-size:10.5px}

footer{padding:30px 0 48px;border-top:1px solid var(--line);color:var(--mute);font-size:12px;margin-top:26px;line-height:1.8}
footer code{font-size:11px}
.foot-badges{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}

@media (max-width:1000px){
  .flow-groups{grid-template-columns:repeat(2,minmax(0,1fr))}
  .machine-card{grid-template-columns:minmax(230px,320px) minmax(0,1fr)}
  .tower-layout{grid-template-columns:minmax(260px,390px) minmax(0,1fr)}
}
@media (max-width:820px){
  .machine-card{grid-template-columns:1fr}
  .mc-svg{min-height:220px}
  .mc-svg svg{max-height:420px}
  .tower-layout{grid-template-columns:1fr}
  .tower-figure svg{max-height:480px}
  .compare{grid-template-columns:1fr}
  .interop-rows{grid-template-columns:1fr}
  .voxel-canvas{height:320px}
  .tower-canvas{height:460px}
  .interop-fig svg{min-width:680px}
  .layer-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media (max-width:620px){
  body{font-size:14px}
  .flow-groups{grid-template-columns:1fr}
  .facts{grid-template-columns:1fr}
  .mc-cols{grid-template-columns:1fr}
  .port-list{grid-template-columns:1fr}
  .hero{padding:34px 0 26px}
  section{padding:30px 0 10px}
  .status-grid,.reused-grid,.difficulty-grid,.scope-grid{grid-template-columns:1fr}
  .badge{font-size:11px}
  .tower-figure svg{max-height:420px}
  .layer-grid{grid-template-columns:1fr}
  .voxel-canvas{height:300px}
  .tower-canvas{height:420px}
  .tex-pair img{width:112px;height:112px}
  .logi-viewer .voxel-canvas{height:340px}
  .irow{grid-template-columns:1fr}
  .bf-steps{font-size:11px}
}
@media (prefers-reduced-motion:reduce){
  html{scroll-behavior:auto}
}
"""


# ────────────────────────────────────────────────────────────────────────────
# JS
# ────────────────────────────────────────────────────────────────────────────

JS = r"""
(function(){
  "use strict";
  var figs = [].slice.call(document.querySelectorAll(".tower-figure"));
  var rows = [].slice.call(document.querySelectorAll(".trend-table tbody tr"));
  var btns = [].slice.call(document.querySelectorAll(".nbtn"));
  var range = document.getElementById("tower-range");
  var nOut = document.getElementById("tower-n");
  var uiN = document.getElementById("ui-n");
  var targetSel = document.getElementById("target-sel");
  var targetOut = document.getElementById("target-out");

  function setN(n){
    figs.forEach(function(f){ f.hidden = (parseInt(f.getAttribute("data-n"), 10) !== n); });
    rows.forEach(function(r){ r.classList.toggle("on", parseInt(r.getAttribute("data-n"), 10) === n); });
    btns.forEach(function(b){ b.classList.toggle("on", parseInt(b.getAttribute("data-n"), 10) === n); });
    if (range) range.value = String(n);
    if (nOut) nOut.textContent = String(n);
    if (uiN) uiN.textContent = String(n);
  }

  btns.forEach(function(b){
    b.addEventListener("click", function(){ setN(parseInt(b.getAttribute("data-n"), 10)); });
  });
  if (range){
    range.addEventListener("input", function(){ setN(parseInt(range.value, 10)); });
  }
  if (targetSel && targetOut){
    targetSel.addEventListener("change", function(){
      targetOut.textContent = targetSel.value + " 液";
    });
  }

  var links = [].slice.call(document.querySelectorAll(".nav a[href^='#']"));
  function onScroll(){
    var best = links[0];
    links.forEach(function(a){
      var id = (a.getAttribute("href") || "").replace(/^#/, "");
      var el = id ? document.getElementById(id) : null;
      if (el && el.getBoundingClientRect().top <= 110) best = a;
    });
    links.forEach(function(a){ a.classList.toggle("active", a === best); });
  }
  window.addEventListener("scroll", onScroll, {passive: true});
  onScroll();
  setN(5);
})();
"""



# ────────────────────────────────────────────────────────────────────────────
# 内联 3D 查看器（Canvas 2D 正交投影；无外链库）
# ────────────────────────────────────────────────────────────────────────────

VIEWER_JS = r"""
(function(){
"use strict";
var DATA = window.UO_DATA;
var TEX = DATA.textures || {};
var IMG = {};
var pending = Object.keys(TEX).length;
var readyList = [];
function ready(fn){
  if (pending <= 0) fn();
  else readyList.push(fn);
}
function flushReady(){
  var list = readyList.slice();
  readyList = [];
  list.forEach(function(f){ f(); });
}
Object.keys(TEX).forEach(function(k){
  var im = new Image();
  im.onload = im.onerror = function(){ pending--; if (pending <= 0) flushReady(); };
  im.src = TEX[k];
  IMG[k] = im;
});
if (pending === 0) setTimeout(flushReady, 0);

var COL = {stress:"#b5763a", fe:"#4a86c8", heat:"#96481E", fluid:"#4f9f9f", item:"#C4602A"};
var FONT = '10px "Noto Sans SC","Microsoft YaHei",sans-serif';

function tidFor(model, ref){
  if (!ref) return "";
  if (ref.charAt(0) === "#") ref = model.textures[ref.slice(1)];
  return ref ? ref.split("/").pop() : "";
}

function faceCorners(e, face){
  var f = e.from, t = e.to;
  if (face === "north") return [[f[0],t[1],f[2]],[t[0],t[1],f[2]],[t[0],f[1],f[2]],[f[0],f[1],f[2]]];
  if (face === "south") return [[t[0],t[1],t[2]],[f[0],t[1],t[2]],[f[0],f[1],t[2]],[t[0],f[1],t[2]]];
  if (face === "east")  return [[t[0],t[1],t[2]],[t[0],t[1],f[2]],[t[0],f[1],f[2]],[t[0],f[1],t[2]]];
  if (face === "west")  return [[f[0],t[1],f[2]],[f[0],t[1],t[2]],[f[0],f[1],t[2]],[f[0],f[1],f[2]]];
  if (face === "up")    return [[f[0],t[1],f[2]],[t[0],t[1],f[2]],[t[0],t[1],t[2]],[f[0],t[1],t[2]]];
  if (face === "down")  return [[f[0],f[1],t[2]],[t[0],f[1],t[2]],[t[0],f[1],f[2]],[f[0],f[1],f[2]]];
  return null;
}

function rotXZ(x, z, yaw){
  var r = (yaw || 0) * Math.PI / 180, c = Math.cos(r), s = Math.sin(r);
  var dx = x - 8, dz = z - 8;
  return [8 + dx * c - dz * s, 8 + dx * s + dz * c];
}

function towerInstances(n){
  var out = [];
  for (var y = 0; y < n; y++){
    var pat = (y === 0) ? DATA.layers.tower.bottom : DATA.layers.tower.upper;
    for (var z = 0; z < 3; z++){
      for (var x = 0; x < 3; x++){
        var c = pat[z][x];
        out.push({model:c[0], x:x, y:y, z:z, layer:y, yaw:c[1]||0});
      }
    }
  }
  return out;
}
function cellInstances(){
  var out = [];
  DATA.layers.cell.layers.forEach(function(pat, y){
    for (var z = 0; z < 3; z++){
      for (var x = 0; x < 3; x++){
        var c = pat[z][x];
        out.push({model:c[0], x:x, y:y, z:z, layer:y, yaw:c[1]||0});
      }
    }
  });
  return out;
}

function sceneBlock(model, full){
  var out = [];
  function push(id, x, y, z, yaw){ out.push({model:id, x:x, y:y, z:z, yaw:yaw||0}); }
  if (model === "filter_press_head"){
    push("prop_basin", 0, 0, 0);
    push("filter_press_head", 0, 1, 0);
    push("prop_shaft", 0, 1, 1);
    push("prop_gear", 0, 1, 2);
    push("prop_depot", 0, 0, -1);
    if (full){
      push("prop_pipe_z", -1, 0, 0, 90);
      push("prop_pump", -2, 0, 0);
      push("prop_pipe_z", 1, 0, 0, 90);
      push("prop_pump", 2, 0, 0);
      push("prop_funnel", 1, 0, -1);
    }
  } else if (model === "magnetic_press"){
    push("magnetic_press", 0, 1, 0);
    push("prop_depot", 0, 0, 0);
    push("prop_shaft", 0, 1, 1);
    push("prop_gear", 0, 1, 2);
    if (full){
      push("prop_belt", -1, 0, 0);
      push("prop_item_powder", -0.9, 0.2, 0.4);
      push("prop_item_green", 0.2, 0.2, 0.4);
    }
  } else if (model === "electrolysis_pool"){
    push("electrolysis_pool", 0, 0, 0);
    push("prop_fe_cable", 1, 0, -1);
    if (full){
      push("prop_depot", 0, 0, -1);
      push("prop_item_powder", 0.25, 0.2, -0.75);
      push("prop_pipe_z", -1, 0, 0, 90);
    }
  } else if (model === "chemistry_pool"){
    push("chemistry_pool", 0, 0, 0);
    if (full){
      push("prop_lava_bucket", 1, 0, -1);
      push("prop_lava_pipe", -1, 0, 0, 90);
      push("prop_basin", 2, 0, 0);
    }
  } else if (model === "polisher"){
    push("polisher", 0, 0, 0);
    push("prop_depot", 0, 0, -1);
    if (full){
      push("prop_belt", -1, 0, 0);
      push("prop_item_powder", -0.9, 0.2, 0.4);
    }
  }
  return out;
}

function sceneTower(n, full){
  var out = towerInstances(n);
  out.push({model:"prop_fe_cable", x:1, y:0, z:-1, yaw:0});
  if (full){
    out.push({model:"prop_pipe_y", x:0, y:n, z:-1, yaw:0});
    out.push({model:"prop_pipe_y", x:0, y:n+1, z:-1, yaw:0});
    out.push({model:"prop_pump", x:-1, y:0, z:-1, yaw:0});
    out.push({model:"prop_basin", x:4, y:0, z:1, yaw:0});
    out.push({model:"prop_pipe_z", x:3, y:0, z:1, yaw:90});
  }
  return out;
}
function sceneCell(full){
  var out = cellInstances();
  out.push({model:"prop_funnel", x:1, y:2, z:0, yaw:0});
  if (full){
    out.push({model:"prop_depot", x:1, y:0, z:-1, yaw:0});
    out.push({model:"prop_item_powder", x:1.25, y:0.2, z:-0.75, yaw:0});
    out.push({model:"prop_lava_pipe", x:2, y:0, z:-1, yaw:0});
    out.push({model:"prop_lava_bucket", x:2, y:0, z:-2, yaw:0});
    out.push({model:"prop_fe_cable", x:0, y:0, z:-1, yaw:0});
    out.push({model:"prop_pipe_y", x:3, y:0, z:0, yaw:0});
    out.push({model:"prop_basin", x:4, y:0, z:1, yaw:0});
    out.push({model:"prop_pipe_z", x:3, y:0, z:1, yaw:90});
  }
  return out;
}

function Viewer(canvas, opts){
  this.canvas = canvas;
  this.ctx = canvas.getContext("2d");
  this.opts = opts || {};
  this.type = this.opts.type || "block";
  this.model = this.opts.model || null;
  this.n = this.opts.n || 5;
  this.logistics = !!this.opts.logistics;
  this.fullScene = !!this.opts.fullScene;
  this.showLabels = true;
  this.showRef = !this.logistics;
  this.showModelLabels = !this.logistics;
  this.angle = 0;
  this.animTime = 0;
  this.kinetic = true;
  this.hasShaft = false;
  this.hasMotion = false;
  this.visible = true;
  this._last = 0;
  this.showRef = true;
  this.layerGap = 0;
  this.maxLayer = Infinity;
  this.yaw = 145 * Math.PI / 180;
  this.pitch = 25 * Math.PI / 180;
  this.zoom = 60;
  this.panX = 0; this.panY = 0;
  this.instances = [];
  this.bounds = null;
  this.target = [0,0,0];
  this.pointers = new Map();
  this.drag = null;
  this.panning = false;
  this.pinch = null;
  this.dpr = 1; this.cw = 1; this.ch = 1;
  this._bind();
  if (window.ResizeObserver){
    this._ro = new ResizeObserver(this.resize.bind(this));
    this._ro.observe(canvas);
  }
  this.rebuild();
  this.resize();
}

Viewer.prototype.rebuild = function(){
  if (this.type === "block"){
    this.instances = sceneBlock(this.model, this.fullScene);
    this.maxLayer = Infinity;
  } else if (this.type === "tower"){
    this.instances = sceneTower(this.n, this.fullScene);
    this.maxLayer = this.n;
  } else {
    this.instances = sceneCell(this.fullScene);
    this.maxLayer = Infinity;
  }
  var self = this;
  this.hasShaft = this.instances.some(function(inst){
    var m = DATA.models[inst.model];
    return m && m.kinetic;
  });
  this.hasMotion = this.instances.some(function(inst){
    var m = DATA.models[inst.model];
    return m && m.motion;
  });
  this.computeTarget();
  this.fit();
  this.draw();
};

Viewer.prototype.computeTarget = function(){
  var minX = 1e9, maxX = -1e9, minY = 1e9, maxY = -1e9, minZ = 1e9, maxZ = -1e9;
  var self = this;
  this.instances.forEach(function(inst){
    if (inst.layer != null && inst.layer >= self.maxLayer) return;
    var y = inst.y + (inst.layer != null ? inst.layer * self.layerGap : 0);
    minX = Math.min(minX, inst.x); maxX = Math.max(maxX, inst.x + 1);
    minY = Math.min(minY, y); maxY = Math.max(maxY, y + 1);
    minZ = Math.min(minZ, inst.z); maxZ = Math.max(maxZ, inst.z + 1);
  });
  if (minX > maxX){ minX = 0; maxX = 1; minY = 0; maxY = 1; minZ = 0; maxZ = 1; }
  this.modelBounds = {minX:minX, maxX:maxX, minY:minY, maxY:maxY, minZ:minZ, maxZ:maxZ};
  if (this.showRef){ minX -= 1.1; maxX += 0.25; minZ -= 0.35; maxZ += 0.35; }
  if (this.logistics){ minX -= 3.2; maxX += 1.0; minZ -= 3.2; maxZ += 1.0; }
  this.bounds = {minX:minX, maxX:maxX, minY:minY, maxY:maxY, minZ:minZ, maxZ:maxZ};
  this.target = [(minX + maxX) / 2, (minY + maxY) / 2, (minZ + maxZ) / 2];
};

Viewer.prototype.project = function(x, y, z){
  var tx = x - this.target[0], ty = y - this.target[1], tz = z - this.target[2];
  var cy = Math.cos(this.yaw), sy = Math.sin(this.yaw);
  var cp = Math.cos(this.pitch), sp = Math.sin(this.pitch);
  var x1 = tx * cy - tz * sy;
  var z1 = tx * sy + tz * cy;
  var y1 = ty * cp - z1 * sp;
  var z2 = ty * sp + z1 * cp;
  return [this.cw / 2 + x1 * this.zoom + this.panX,
          this.ch / 2 - y1 * this.zoom + this.panY, z2];
};

Viewer.prototype.fit = function(){
  this.computeTarget();
  var b = this.bounds;
  var corners = [
    [b.minX,b.minY,b.minZ],[b.maxX,b.minY,b.minZ],[b.maxX,b.maxY,b.minZ],[b.minX,b.maxY,b.minZ],
    [b.minX,b.minY,b.maxZ],[b.maxX,b.minY,b.maxZ],[b.maxX,b.maxY,b.maxZ],[b.minX,b.maxY,b.maxZ]
  ];
  var self = this, old = this.zoom;
  this.zoom = 1; this.panX = 0; this.panY = 0;
  var pts = corners.map(function(c){ return self.project(c[0], c[1], c[2]); });
  this.zoom = old;
  var xs = pts.map(function(p){ return p[0]; });
  var ys = pts.map(function(p){ return p[1]; });
  var w = Math.max.apply(null, xs) - Math.min.apply(null, xs);
  var h = Math.max.apply(null, ys) - Math.min.apply(null, ys);
  this.zoom = Math.max(8, Math.min(220, Math.min(this.cw * 0.82 / (w || 1),
                                                   this.ch * 0.82 / (h || 1))));
  this.panX = 0; this.panY = 0;
};

Viewer.prototype.resize = function(){
  var r = this.canvas.getBoundingClientRect();
  if (!r.width || !r.height) return;
  var dpr = Math.min(2, window.devicePixelRatio || 1);
  this.dpr = dpr; this.cw = Math.max(1, Math.round(r.width)); this.ch = Math.max(1, Math.round(r.height));
  var w = Math.round(this.cw * dpr), h = Math.round(this.ch * dpr);
  if (this.canvas.width !== w || this.canvas.height !== h){
    this.canvas.width = w; this.canvas.height = h;
    this.fit();
    this.draw();
  }
};

Viewer.prototype.reset = function(){
  this.yaw = 145 * Math.PI / 180;
  this.pitch = 25 * Math.PI / 180;
  this.panX = 0; this.panY = 0;
  this.computeTarget();
  this.fit();
  this.draw();
};

Viewer.prototype.setLabels = function(v){ this.showLabels = !!v; this.draw(); };
Viewer.prototype.setKinetic = function(v){ this.kinetic = !!v; if (!this.kinetic){ this.angle = 0; this.animTime = 0; } this.draw(); };
Viewer.prototype.setRef = function(v){ this.showRef = !!v; this.computeTarget(); this.fit(); this.draw(); };
Viewer.prototype.setTower = function(n){ this.n = n; this.rebuild(); };
Viewer.prototype.setMaxLayer = function(m){ this.maxLayer = m; this.draw(); };
Viewer.prototype.setLayerGap = function(g){ this.layerGap = g; this.computeTarget(); this.fit(); this.draw(); };

Viewer.prototype._bind = function(){
  var self = this, c = this.canvas;
  c.addEventListener("contextmenu", function(e){ e.preventDefault(); });
  c.addEventListener("pointerdown", function(e){
    c.setPointerCapture(e.pointerId);
    self.pointers.set(e.pointerId, {x:e.clientX, y:e.clientY});
    if (self.pointers.size === 2){
      self.pinch = self._pinchState();
      self.drag = null;
      return;
    }
    self.drag = {x:e.clientX, y:e.clientY};
    self.panning = (e.button === 2 || e.shiftKey);
  });
  c.addEventListener("pointermove", function(e){
    if (!self.pointers.has(e.pointerId)) return;
    self.pointers.set(e.pointerId, {x:e.clientX, y:e.clientY});
    if (self.pointers.size === 2 && self.pinch){
      var p = self._pinchState();
      var ratio = p.dist / (self.pinch.dist || 1);
      self.zoom = Math.max(8, Math.min(220, self.zoom * ratio));
      self.panX += p.mid.x - self.pinch.mid.x;
      self.panY += p.mid.y - self.pinch.mid.y;
      self.pinch = p;
      self.draw();
      return;
    }
    if (!self.drag) return;
    var dx = e.clientX - self.drag.x, dy = e.clientY - self.drag.y;
    self.drag = {x:e.clientX, y:e.clientY};
    if (self.panning){
      self.panX += dx; self.panY += dy;
    } else {
      self.yaw += dx * 0.008;
      self.pitch = Math.max(-1.25, Math.min(1.25, self.pitch + dy * 0.008));
    }
    self.draw();
  });
  function up(e){
    self.pointers.delete(e.pointerId);
    if (self.pointers.size < 2) self.pinch = null;
    if (self.pointers.size === 0) self.drag = null;
  }
  c.addEventListener("pointerup", up);
  c.addEventListener("pointercancel", up);
  c.addEventListener("pointerleave", function(e){
    if (e.buttons === 0) up(e);
  });
  c.addEventListener("wheel", function(e){
    e.preventDefault();
    var f = Math.exp(-e.deltaY * 0.0015);
    self.zoom = Math.max(8, Math.min(220, self.zoom * f));
    self.draw();
  }, {passive:false});
};

Viewer.prototype._pinchState = function(){
  var arr = Array.from(this.pointers.values());
  var dx = arr[0].x - arr[1].x, dy = arr[0].y - arr[1].y;
  return {dist:Math.sqrt(dx*dx + dy*dy),
          mid:{x:(arr[0].x+arr[1].x)/2, y:(arr[0].y+arr[1].y)/2}};
};

Viewer.prototype.draw = function(){
  var ctx = this.ctx;
  ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
  ctx.clearRect(0, 0, this.cw, this.ch);
  this.drawGrid();
  var faces = this.collectFaces();
  faces.sort(function(a,b){ return a.depth - b.depth; });
  for (var i = 0; i < faces.length; i++) this.drawFace(faces[i]);
  this.drawRef();
  if (this.logistics) this.drawLogisticsArrows();
  if (this.showLabels) this.drawLabels();
};

Viewer.prototype.drawGrid = function(){
  var b = this.bounds, ctx = this.ctx;
  if (!b) return;
  var x0 = Math.floor(b.minX) - 1, x1 = Math.ceil(b.maxX) + 1;
  var z0 = Math.floor(b.minZ) - 1, z1 = Math.ceil(b.maxZ) + 1;
  ctx.save();
  ctx.strokeStyle = "rgba(168,162,146,.16)";
  ctx.lineWidth = 1;
  for (var x = x0; x <= x1; x++){
    var p1 = this.project(x, 0, z0), p2 = this.project(x, 0, z1);
    ctx.beginPath(); ctx.moveTo(p1[0], p1[1]); ctx.lineTo(p2[0], p2[1]); ctx.stroke();
  }
  for (var z = z0; z <= z1; z++){
    var q1 = this.project(x0, 0, z), q2 = this.project(x1, 0, z);
    ctx.beginPath(); ctx.moveTo(q1[0], q1[1]); ctx.lineTo(q2[0], q2[1]); ctx.stroke();
  }
  ctx.restore();
};

Viewer.prototype.collectFaces = function(){
  var faces = [], self = this;
  this.instances.forEach(function(inst){
    if (inst.layer != null && inst.layer >= self.maxLayer) return;
    var model = DATA.models[inst.model];
    if (!model) return;
    var yBase = inst.y + (inst.layer != null ? inst.layer * self.layerGap : 0);
    model.elements.forEach(function(e, ei){
      var kin = model.kinetic;
      var shaftSel = kin ? kin.shaft : null;
      var isShaft = kin && (Array.isArray(shaftSel) ? shaftSel.indexOf(ei) >= 0 : shaftSel === ei);
      var mo = model.motion;
      var yOff = (mo && self.animTime)
        ? Math.sin(self.animTime * 2 * Math.PI / mo.period + (mo.phase || 0)) * mo.amp
        : 0;
      Object.keys(e.faces).forEach(function(fname){
        var fd = e.faces[fname];
        var corners = faceCorners(e, fname);
        if (!corners) return;
        var pts = [];
        for (var i = 0; i < 4; i++){
          var c = corners[i];
          if (isShaft && self.angle && kin.center){
            var ca = Math.cos(self.angle), sa = Math.sin(self.angle);
            var dx = c[0] - kin.center[0], dy = c[1] - kin.center[1];
            c = [kin.center[0] + dx * ca - dy * sa,
                 kin.center[1] + dx * sa + dy * ca, c[2]];
          }
          var yy = c[1] + ((mo && mo.element === ei) ? yOff : 0);
          var r = rotXZ(c[0], c[2], inst.yaw || 0);
          pts.push(self.project(inst.x + r[0] / 16, yBase + yy / 16, inst.z + r[1] / 16));
        }
        var img = IMG[tidFor(model, fd.texture)];
        if (!img) return;
        faces.push({p:pts, depth:(pts[0][2]+pts[1][2]+pts[2][2]+pts[3][2])/4,
                    img:img, uv:fd.uv || [0,0,16,16], opacity:model.opacity || 1, fill:null});
      });
    });
  });
  if (this.logistics) this._logiSpec = this.logisticsSpec();
  this.pushRefSolid(faces);
  return faces;
};

Viewer.prototype.pushFlatBox = function(faces, x, y, z, w, h, d, fill){
  var e = {from:[x*16, y*16, z*16], to:[(x+w)*16, (y+h)*16, (z+d)*16]};
  ["north","south","east","west","up","down"].forEach(function(fname){
    var cs = faceCorners(e, fname), pts = [], self = this;
    for (var i = 0; i < 4; i++){
      pts.push(self.project(cs[i][0] / 16, cs[i][1] / 16, cs[i][2] / 16));
    }
    faces.push({p:pts, depth:(pts[0][2]+pts[1][2]+pts[2][2]+pts[3][2])/4,
                img:null, uv:null, opacity:1, fill:fill});
  }, this);
};

Viewer.prototype.refBox = function(){
  var b = this.modelBounds;
  return {x:b.minX - 1.0, z:(b.minZ + b.maxZ) / 2 - 0.5};
};

Viewer.prototype.pushRefSolid = function(faces){
  if (!this.showRef || !this.modelBounds) return;
  var r = this.refBox();
  this.pushFlatBox(faces, r.x, 0, r.z, 1, 1, 1, "rgba(107,102,94,.20)");
};

Viewer.prototype.drawRef = function(){
  if (!this.showRef || !this.modelBounds) return;
  var r = this.refBox(), x = r.x, z = r.z;
  var cs = [];
  for (var i = 0; i < 8; i++){
    cs.push(this.project(x + (i&1), (i&2)?1:0, z + (i&4)?1:0));
  }
  var edges = [[0,1],[1,3],[3,2],[2,0],[4,5],[5,7],[7,6],[6,4],[0,4],[1,5],[2,6],[3,7]];
  var ctx = this.ctx;
  ctx.save();
  ctx.strokeStyle = "rgba(168,162,146,.55)";
  ctx.lineWidth = 1.3;
  edges.forEach(function(e){
    ctx.beginPath(); ctx.moveTo(cs[e[0]][0], cs[e[0]][1]);
    ctx.lineTo(cs[e[1]][0], cs[e[1]][1]); ctx.stroke();
  });
  ctx.restore();
  this.labelAt(this.project(x + 0.5, 1.1, z + 0.5), "1m 参照方块", "#A8A292");
};

Viewer.prototype.logisticsSpec = function(){
  if (this.type === "block" && this.model === "filter_press_head"){
    return {boxes:[], arrows:[
      {a:[-1.4, 0.5, 0.5], b:[-0.2, 0.5, 0.5], color:"#4f9f9f", text:"浆料 → 盆"},
      {a:[0.6, 0.5, 0.5], b:[1.6, 0.4, 0.5], color:"#4f9f9f", text:"滤液 → 泵/管"},
      {a:[0.5, 1.4, 0.5], b:[0.5, 0.55, 0.5], color:"#b5763a", text:"板框压滤机 filter_press"}
    ]};
  }
  if (this.type === "block" && this.model === "magnetic_press"){
    return {boxes:[], arrows:[
      {a:[-1.0, 0.5, 0.5], b:[0.3, 0.5, 0.5], color:"#C4602A", text:"磁粉 → 台/带"},
      {a:[0.5, 1.6, 0.5], b:[0.5, 0.35, 0.5], color:"#b5763a", text:"压机（应力+FE）"}
    ]};
  }
  return {boxes:[], arrows:[]};
};
Viewer.prototype.pushLogistics = function(faces){
  var spec = this.logisticsSpec();
  for (var i = 0; i < spec.boxes.length; i++){
    var b = spec.boxes[i];
    this.pushFlatBox(faces, b.x, b.y, b.z, b.w, b.h, b.d, b.fill);
  }
  this._logiSpec = spec;
};

Viewer.prototype.drawFace = function(f){
  var ctx = this.ctx, P = f.p;
  var area = (P[1][0]-P[0][0])*(P[2][1]-P[0][1]) - (P[2][0]-P[0][0])*(P[1][1]-P[0][1]);
  if (Math.abs(area) < 0.3) return;
  if (f.fill){
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(P[0][0], P[0][1]);
    for (var i = 1; i < 4; i++) ctx.lineTo(P[i][0], P[i][1]);
    ctx.closePath();
    ctx.globalAlpha = f.opacity || 1;
    ctx.fillStyle = f.fill;
    ctx.fill();
    ctx.restore();
    return;
  }
  var a = P[1][0]-P[0][0], b = P[1][1]-P[0][1];
  var c = P[3][0]-P[0][0], d = P[3][1]-P[0][1];
  if (Math.abs(a*d - b*c) < 1e-6) return;
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(P[0][0], P[0][1]);
  for (var j = 1; j < 4; j++) ctx.lineTo(P[j][0], P[j][1]);
  ctx.closePath();
  ctx.clip();
  ctx.transform(a, b, c, d, P[0][0], P[0][1]);
  ctx.globalAlpha = f.opacity;
  ctx.imageSmoothingEnabled = false;
  var uv = f.uv || [0,0,16,16];
  var sx = (f.img.width || 16) / 16, sy = (f.img.height || 16) / 16;
  ctx.drawImage(f.img, uv[0]*sx, uv[1]*sy, (uv[2]-uv[0])*sx, (uv[3]-uv[1])*sy, 0, 0, 1, 1);
  ctx.restore();
};

Viewer.prototype.labelAt = function(p, text, color){
  var ctx = this.ctx;
  ctx.save();
  ctx.font = FONT;
  var w = ctx.measureText(text).width;
  var x = p[0] + 8, y = p[1];
  if (x + w + 14 > this.cw) x = p[0] - w - 14;
  ctx.fillStyle = "rgba(20,18,15,.84)";
  ctx.fillRect(x - 4, y - 9, w + 12, 18);
  ctx.fillStyle = color;
  ctx.beginPath(); ctx.arc(p[0], y, 3, 0, Math.PI*2); ctx.fill();
  ctx.fillStyle = "#ece5d8";
  ctx.fillText(text, x + 3, y + 4);
  ctx.restore();
};

Viewer.prototype.drawLabels = function(){
  var self = this;
  this.instances.forEach(function(inst){
    if (inst.layer != null && inst.layer >= self.maxLayer) return;
    var model = DATA.models[inst.model];
    if (!model || !model.labels) return;
    if (!self.showModelLabels && inst.model.indexOf("prop_") !== 0) return;
    var yBase = inst.y + (inst.layer != null ? inst.layer * self.layerGap : 0);
    model.labels.forEach(function(lab){
      var r = rotXZ(lab.pos[0], lab.pos[2], inst.yaw || 0);
      var p = self.project(inst.x + r[0] / 16, yBase + lab.pos[1] / 16, inst.z + r[1] / 16);
      self.labelAt(p, lab.text, COL[lab.color] || COL.item);
    });
  });
};

Viewer.prototype.arrow3D = function(a, b, color, text){
  var p1 = this.project(a[0], a[1], a[2]);
  var p2 = this.project(b[0], b[1], b[2]);
  var ctx = this.ctx;
  ctx.save();
  ctx.strokeStyle = color; ctx.lineWidth = 2.2; ctx.lineCap = "round";
  ctx.beginPath(); ctx.moveTo(p1[0], p1[1]); ctx.lineTo(p2[0], p2[1]); ctx.stroke();
  var ang = Math.atan2(p2[1]-p1[1], p2[0]-p1[0]);
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.moveTo(p2[0], p2[1]);
  ctx.lineTo(p2[0] - 9*Math.cos(ang - 0.42), p2[1] - 9*Math.sin(ang - 0.42));
  ctx.lineTo(p2[0] - 9*Math.cos(ang + 0.42), p2[1] - 9*Math.sin(ang + 0.42));
  ctx.closePath(); ctx.fill();
  ctx.restore();
  if (this.showLabels && text){
    this.labelAt([(p1[0]+p2[0])/2, (p1[1]+p2[1])/2], text, color);
  }
};

Viewer.prototype.drawLogisticsArrows = function(){
  if (!this._logiSpec) return;
  var self = this;
  this._logiSpec.arrows.forEach(function(a){
    self.arrow3D(a.a, a.b, a.color, a.text);
  });
};

var ALL_VIEWERS = [];
function bindViewers(){
  document.querySelectorAll("canvas[data-viewer]").forEach(function(canvas){
    var type = canvas.getAttribute("data-viewer");
    var opts = {
      type: type,
      model: canvas.getAttribute("data-model") || null,
      n: parseInt(canvas.getAttribute("data-n") || "5", 10),
      logistics: canvas.getAttribute("data-logistics") === "1",
      fullScene: canvas.getAttribute("data-scene") === "full"
    };
    canvas._viewer = new Viewer(canvas, opts);
    ALL_VIEWERS.push(canvas._viewer);
    if (window.IntersectionObserver){
      new IntersectionObserver(function(es){
        es.forEach(function(en){ if (en.target._viewer) en.target._viewer.visible = en.isIntersecting; });
      }, {threshold:0.05}).observe(canvas);
    }
  });
  document.querySelectorAll("[data-reset]").forEach(function(btn){
    btn.addEventListener("click", function(){
      var shell = btn.closest(".viewer-shell");
      var c = shell ? shell.querySelector("canvas") : null;
      if (c && c._viewer) c._viewer.reset();
    });
  });
  document.querySelectorAll("[data-labels]").forEach(function(cb){
    cb.addEventListener("change", function(){
      var shell = cb.closest(".viewer-shell");
      var c = shell ? shell.querySelector("canvas") : null;
      if (c && c._viewer) c._viewer.setLabels(cb.checked);
    });
  });
  document.querySelectorAll("[data-kinetic]").forEach(function(cb){
    cb.addEventListener("change", function(){
      var shell = cb.closest(".viewer-shell");
      var c = shell ? shell.querySelector("canvas") : null;
      if (c && c._viewer) c._viewer.setKinetic(cb.checked);
    });
  });
}

function bindTowerControls(){
  var canvas = document.getElementById("tower-canvas");
  if (!canvas || !canvas._viewer) return;
  var v = canvas._viewer;
  var range = document.getElementById("tower-range");
  var nOut = document.getElementById("tower-n");
  var show = document.getElementById("tower-show");
  var showOut = document.getElementById("tower-show-n");
  var gap = document.getElementById("tower-gap");
  var gapOut = document.getElementById("tower-gap-n");
  var labels = document.getElementById("tower-labels");
  var reset = document.getElementById("tower-reset");
  var uiN = document.getElementById("ui-n");
  function setN(n){
    n = Math.max(3, Math.min(8, n));
    v.setTower(n);
    if (range) range.value = String(n);
    if (nOut) nOut.textContent = String(n);
    if (uiN) uiN.textContent = String(n);
    if (show){
      show.max = String(n);
      show.value = String(n);
      if (showOut) showOut.textContent = String(n);
      v.setMaxLayer(n);
    }
    document.querySelectorAll("#tower-controls .nbtn").forEach(function(b){
      b.classList.toggle("on", parseInt(b.getAttribute("data-n"), 10) === n);
    });
    document.querySelectorAll(".trend-table tbody tr").forEach(function(tr){
      tr.classList.toggle("on", parseInt(tr.getAttribute("data-n"), 10) === n);
    });
  }
  if (range) range.addEventListener("input", function(){ setN(parseInt(range.value, 10)); });
  document.querySelectorAll("#tower-controls .nbtn").forEach(function(b){
    b.addEventListener("click", function(){ setN(parseInt(b.getAttribute("data-n"), 10)); });
  });
  if (show) show.addEventListener("input", function(){
    var n = parseInt(show.value, 10);
    if (showOut) showOut.textContent = String(n);
    v.setMaxLayer(n);
  });
  if (gap) gap.addEventListener("input", function(){
    var g = parseInt(gap.value, 10) / 100;
    if (gapOut) gapOut.textContent = g.toFixed(2);
    v.setLayerGap(g);
  });
  if (labels) labels.addEventListener("change", function(){ v.setLabels(labels.checked); });
  var kin = document.getElementById("tower-kinetic");
  if (kin) kin.addEventListener("change", function(){ v.setKinetic(kin.checked); });
  if (reset) reset.addEventListener("click", function(){ v.reset(); });
  setN(5);
}

function bindMisc(){
  var sel = document.getElementById("target-sel");
  var out = document.getElementById("target-out");
  if (sel && out){
    sel.addEventListener("change", function(){ out.textContent = sel.value + " 液"; });
  }
  var links = Array.prototype.slice.call(document.querySelectorAll(".nav a[href^='#']"));
  function onScroll(){
    var best = links[0];
    links.forEach(function(a){
      var id = (a.getAttribute("href") || "").replace(/^#/, "");
      var el = id ? document.getElementById(id) : null;
      if (el && el.getBoundingClientRect().top <= 110) best = a;
    });
    links.forEach(function(a){ a.classList.toggle("active", a === best); });
  }
  window.addEventListener("scroll", onScroll, {passive:true});
  onScroll();
}

function tick(t){
  ALL_VIEWERS.forEach(function(v){
    if (v.kinetic && (v.hasShaft || v.hasMotion) && v.visible && t - v._last > 50){
      v.angle = (t / 1000) * 2.4;
      v.animTime = t / 1000;
      v._last = t;
      v.draw();
    }
  });
  requestAnimationFrame(tick);
}

ready(function(){
  bindViewers();
  bindTowerControls();
  bindMisc();
  requestAnimationFrame(tick);
});
})();
"""


def viewer_data_script():
    models = dict(VIEWER_DATA)
    models.update(PROPS)
    payload = {
        "models": models,
        "textures": TEXTURE_DATA,
        "layers": {},
    }
    return ("<script>window.UO_DATA = "
            + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
            + ";</script>")


# ────────────────────────────────────────────────────────────────────────────
# 组装
# ────────────────────────────────────────────────────────────────────────────

def build_page():
    nav = """
<nav class="nav"><div class="nav-inner">
  <span class="nav-brand">UO · RE</span>
  <a href="#status">00 状态</a>
  <a href="#flow">01 工艺链</a>
  <a href="#machines">02 机器</a>
  <a href="#retired">03 退役/待定</a>
  <a href="#recipes">04 配方</a>
  <a href="#compare">05 动力</a>
  <a href="#textures">06 贴图</a>
  <a href="#reference">07 参考</a>
  <a href="#scope">08 边界</a>
</div></nav>"""

    body = (
        nav +
        hero_html() +
        status_html() +
        flow_html() +
        machines_html() +
        retired_html() +
        recipe_table_html() +
        compare_html() +
        texture_audit_html() +
        reference_html() +
        scope_html()
    )

    footer = f"""
<footer>
  <div class="foot-badges">
    <span class="badge bad">已实装数据 · 未实机</span>
    <span class="badge">{len(NEW_MACHINES)} 台机器（1 新 + 3 复用）</span>
    <span class="badge">{len(RECIPE_FILES)} 条配方</span>
    <span class="badge warn">部分数值占位 TODO</span>
  </div>
  <div><b>稀土提纯线 · 机器与配方（务实 v1 · 已实装数据 / 未实机）</b> · 生成器 <code>工具/gen_re_preview.py</code> · 唯一写口 <code>预览/稀土提纯线/index.html</code> + <code>staging/</code></div>
  <div>数据源：<code>src/main/resources/data/unit_operations/recipe/*.json</code>（配方）、
  <code>src/main/resources/assets/unit_operations</code>（模型/贴图）、<code>src/main/java/.../*Balance.java</code>（动力口径）。</div>
  <div>已实装数据 jar {JAR} / {BUILD}；本页未实机截图。离线自包含：0 外链 / 0 CDN。</div>
  <div>更新口径：稀土提纯的机器与配方继续用这一页，不新建第二个机器预览页。</div>
</footer>
"""

    head = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>稀土提纯线 · 机器与配方（务实 v1 · 已实装数据 / 未实机）</title>
<meta name="description" content="机械动力：工法 · 稀土提纯线务实 v1：磁场压机 / 电解池 / 化学反应池 / 抛光工位（压滤用板框压滤机 filter_press（3×2×3 正式多方块））；配方读自实际 JSON；1×1×2 压滤机已退役，3×3×2 电解槽与 N=3–8 萃取塔为大型机器待定。">
<style>""" + CSS + """</style>
</head>
<body>
<main class="wrap">
""" + body + """
</main>
""" + footer + """
""" + viewer_data_script() + """
<script>""" + VIEWER_JS + """</script>
</body>
</html>
"""
    return head


def main():
    info = write_staging()
    page = build_page()

    if "http://" in page or "https://" in page:
        sys.exit("页面出现外链；本页要求离线自包含")
    if "__PLACEHOLDER__" in page:
        sys.exit("页面残留占位符")

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)

    raw = page.encode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()

    print("输出: %s" % OUT_PATH)
    print("大小: %d B" % len(raw))
    print("SHA256: %s" % sha)
    print("配方: %d（全部读自实际 JSON）" % len(RECIPE_FILES))
    print("机器: %d（新机器 %d / 复用 %d）" % (
        len(NEW_MACHINES), len(NEW_MACHINES) - 3, 3))
    print("staging: %s（%d 机器 / %d 贴图 / %d 文件）" % (
        info["root"], info["machines"], info["textures"], info["files"]))
    print("staging 校验: manifest SHA=%s · 干净贴图 %d / 复核 %d" % (
        info["manifest_sha"], info["audit"]["clean"], info["audit"]["review"]))
    print("外链: 0 / CDN: 0 / 内联 SVG: %d / 内联 3D canvas: %d" % (
        page.count("<svg "), page.count("data-viewer=")))


if __name__ == "__main__":
    main()
