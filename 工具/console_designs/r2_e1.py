# -*- coding: utf-8 -*-
"""E1 组（终局奇观 4 台；2026-12-31 移除 bedrock_forge 后 5 → 4）中控台 16×16 五面贴图 · R2 五面区分度重画（clean-only，2026-12-30）。

机器：
  aggregation_field / molecular_reassembler / void_distillation_tower /
  bedrock_foundry

R2 五面语法（每台、每面）
-------------------------
* front：唯一操作面 —— 唯一带 主功能观察窗/主机构 + 表盘/状态条/指示灯的面（由 R1 正面沿用，
  保留 7 色、黄铜框、功能辉光与仪表）。五面中对比最强、功能色最多。
* back：检修散热面 —— 大百叶/密排鳍片/双圆排烟口/大检修门（占画面 ≥60%），低对比偏暗，
  只用机壳暗色/框/暗色系（≤5 色），无表盘、无窗、无发光、无按钮、无亮色。
* side：服务通道面 —— 只做纵向（贯穿上下）的母排/料筒/立管/风管/冷却水管；无表盘、无灯、
  无窗；大面积机壳底色；≤4 色、全组侧面均 0 个表盘/灯。
* top：屋顶机构面 —— 只画一个大型俯视机构（场环/十字转塔/塔帽/菱形料斗），
  无表盘、无窗、无按钮；4–5 色，功能色仅极少量点缀（仅熔铸炉料斗中心 2×2 橙）。
* bottom：承重底座面 —— 最暗、最简（4 色）：暗色底板 + 暗色滑轨/底梁/地脚/安装座，
  无表盘、无窗、无发光。

约定
----
* 机壳/边框/黄铜/暗色用 console_term_lib 的 palette token（body/edge/frameLo/dark/brass/
  bodyLo/seam/STEEL_M 等）；本文件不写死任何机壳底色。调用方（与本组 build_preview.py）
  在渲染前调用 LIB.set_machine_body(mid, BODY.BODY_COLORS[mid][0])，再
  LIB.render_face(design, face, "clean", mid=mid)。本轮只交付/校验 clean。
* 图案字面色全部逐通道 ≤238；每面 3–7 个实色（按 clean 渲染实计）、4 邻孤立像素 0
  （LIB.audit_rgb_grid 可复核）。
"""
import math

from console_term_lib import *

# ── 功能色（字面色，只用于正面与顶面 2×2 小点缀；逐通道 ≤ 238）──────────────────
VIO = "#9a7be0"        # 虚空馏分亮紫（正面）
VIO_D = "#5a3f9a"      # 虚空馏分深紫（正面）
HOT = "#eedc9c"        # 白热熔流（正面）


# ══════════════════════════════════════════════════════════════════════════
# 公共减法元件（只用 token；不加额外颜色、不加噪点）
# ══════════════════════════════════════════════════════════════════════════
def _shell(c):
    """平涂机壳：body 底 + 1px edge 描边。"""
    c.fill("body")
    c.frame(0, 0, 15, 15, "edge")


def _panel(c, x0, y0, x1, y1, t, rim, fill):
    """厚边框面板：rim 厚 t px，内填 fill。"""
    c.rect(x0, y0, x1, y1, rim)
    if (x1 - x0 + 1) > 2 * t and (y1 - y0 + 1) > 2 * t:
        c.rect(x0 + t, y0 + t, x1 - t, y1 - t, fill)


def _disc(c, cx, cy, r, col):
    for y in range(16):
        for x in range(16):
            if math.hypot(x + 0.5 - cx, y + 0.5 - cy) < r:
                c.px(x, y, col)


# —— 以下 4 个元件仅正面使用（表/灯/旋钮/条），非正面禁止调用 ——
def _lamp(c, x, y, col):
    """4×4 灯座（edge）+ 2×2 灯芯。"""
    c.rect(x, y, x + 3, y + 3, "edge")
    c.rect(x + 1, y + 1, x + 2, y + 2, col)


def _gauge(c, x0, y0, needle, face="dark", rim="brass"):
    """5×5 圆表：brass 表圈、dark 表底、2×2 粗指针；整块 5×5 无单像素缺口。"""
    for dy in range(5):
        for dx in range(5):
            d = math.hypot(dx - 2, dy - 2)
            if d < 3.0:
                c.px(x0 + dx, y0 + dy, rim if d >= 1.65 else face)
    c.rect(x0 + 2, y0 + 1, x0 + 3, y0 + 2, needle)


def _knob(c, x0, y0, base="brass", core="dark"):
    """4×4 调节旋钮/阀轮：base 方块 + 2×2 core。"""
    c.rect(x0, y0, x0 + 3, y0 + 3, base)
    c.rect(x0 + 1, y0 + 1, x0 + 2, y0 + 2, core)


def _bar(c, x0, y0, x1, y1, frac, fill, base="dark", rim="brass"):
    """水平状态条：1px rim 框 + base 底 + 左侧 fill 填充。"""
    c.rect(x0, y0, x1, y1, rim)
    c.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, base)
    w = x1 - x0 - 1
    n = max(0, min(w, int(round(w * frac))))
    if n > 0:
        c.rect(x0 + 1, y0 + 1, x0 + n, y1 - 1, fill)


# ══════════════════════════════════════════════════════════════════════════
# 1. aggregation_field 强场聚合场（clean 机身：工业机床绿）
# ══════════════════════════════════════════════════════════════════════════
def _agg_front(c):
    """正面（唯一操作面）：2px 黄铜约束窗内紫等离子环 + 白核奇点；右列 5×5 场强表（白针）+ 琥珀灯 + 调场旋钮。"""
    _shell(c)
    _panel(c, 1, 1, 9, 12, 2, "brass", "dark")
    c.hline(4, 6, 4, PLASMA)
    c.hline(3, 7, 5, PLASMA)
    c.rect(3, 6, 7, 8, PLASMA)
    c.rect(4, 6, 6, 8, WHITE)
    c.hline(4, 6, 9, PLASMA)
    _gauge(c, 10, 2, WHITE)
    _lamp(c, 11, 7, AMBER)
    _knob(c, 11, 11, "brass", "dark")


def _agg_side(c):
    """侧面（服务通道）：两根 3px 黄铜超导母排纵向贯穿 + 各两道 5×2 暗色绝缘夹；无表无灯无窗。"""
    _shell(c)
    c.rect(3, 1, 5, 14, "brass")
    c.rect(10, 1, 12, 14, "brass")
    for cy in (4, 10):
        c.rect(2, cy, 6, cy + 1, "dark")
        c.rect(9, cy, 13, cy + 1, "dark")


def _agg_top(c):
    """顶面（屋顶机构）：俯视大型场环线圈——黄铜外环 / 暗色环槽 / 黄铜内环 / 2×2 中心暗孔；无窗无表无发光。"""
    _shell(c)
    _disc(c, 8.0, 8.0, 5.8, "brass")
    _disc(c, 8.0, 8.0, 4.4, "dark")
    _disc(c, 8.0, 8.0, 3.0, "brass")
    _disc(c, 8.0, 8.0, 1.5, "dark")


def _agg_back(c):
    """背面（检修散热）：整格 14×14 双列大百叶——暗色框 + 3 条 2px 暗灰绿叶片 + 中央 2px 竖梃；4 色、无黄铜、无发光。"""
    _shell(c)
    _panel(c, 1, 1, 14, 14, 1, "frameLo", "dark")
    for by in (2, 6, 10):
        c.rect(2, by, 13, by + 1, "seam")
    c.rect(7, 2, 8, 13, "frameLo")


def _agg_bottom(c):
    """底面（承重底座）：整面 14×14 暗色底板 + 四角 2×2 暗色地脚 + 两条 12×2 横向暗色滑轨；3 色最简。"""
    _shell(c)
    c.rect(1, 1, 14, 14, "dark")
    for by in (4, 10):
        c.rect(2, by, 13, by + 1, "frameLo")
    for (x, y) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(x, y, x + 1, y + 1, "frameLo")


# ══════════════════════════════════════════════════════════════════════════
# 2. molecular_reassembler 分子重组仪（clean 机身：暖瓷搪瓷）
# ══════════════════════════════════════════════════════════════════════════
def _mol_front(c):
    """正面（唯一操作面）：竖窗内青键六边分子链 + 四个 2×2 绿原子 + 3×2 白光束核；右列绿针稳定度表 + 绿灯 + 稳定度条。"""
    _shell(c)
    _panel(c, 1, 1, 9, 13, 1, "brass", "dark")
    cy = {3: (4, 6), 4: (3, 7), 5: (2, 8), 6: (2, 8), 7: (2, 8),
          8: (2, 8), 9: (2, 8), 10: (2, 8), 11: (3, 7), 12: (4, 6)}
    for y, (a, b) in cy.items():
        c.hline(a, b, y, CYAN)
    c.rect(4, 6, 6, 9, "dark")
    for (x, y) in ((2, 5), (7, 5), (2, 9), (7, 9)):
        c.rect(x, y, x + 1, y + 1, GREEN)
    c.rect(4, 7, 6, 8, WHITE)
    _gauge(c, 10, 2, GREEN)
    _lamp(c, 11, 7, GREEN)
    _bar(c, 10, 11, 14, 14, 0.66, GREEN)


def _mol_side(c):
    """侧面（服务通道）：两列 3px 竖直黄铜料筒（暗端盖 + 中箍带）贯穿上下；中央大面机壳；无表无灯无窗。"""
    _shell(c)
    for x0 in (2, 11):
        c.rect(x0, 1, x0 + 2, 2, "dark")
        c.rect(x0, 3, x0 + 2, 12, "brass")
        c.rect(x0, 7, x0 + 2, 8, "dark")
        c.rect(x0, 13, x0 + 2, 14, "dark")


def _mol_top(c):
    """顶面（屋顶机构）：俯视十字转塔发射头——2px 黄铜十字长臂 + 6×6 转塔座 + 2×2 暗色轴孔；四周大面机壳，无窗无表。"""
    _shell(c)
    c.rect(7, 1, 8, 14, "brass")
    c.rect(1, 7, 14, 8, "brass")
    c.rect(5, 5, 10, 10, "brass")
    c.rect(7, 7, 8, 8, "dark")


def _mol_back(c):
    """背面（检修散热）：整扇 12×14 大检修门——暗色门框/门洞 + 10×12 暗卡其门板 + 左侧两组 2×3 暗铰链 + 右侧 4×2 暗拉手；4 色、无黄铜、无发光。"""
    _shell(c)
    c.rect(2, 1, 13, 14, "edge")
    c.rect(3, 2, 12, 13, "frameLo")
    c.rect(2, 3, 3, 5, "dark")
    c.rect(2, 9, 3, 11, "dark")
    c.rect(8, 7, 11, 8, "dark")


def _mol_bottom(c):
    """底面（承重底座）：整面 14×14 暗色底板 + 两条 2px 暗卡其纵向滑轨贯穿上下；3 色最简。"""
    _shell(c)
    c.rect(1, 1, 14, 14, "dark")
    c.rect(4, 1, 5, 14, "frameLo")
    c.rect(10, 1, 11, 14, "frameLo")


# ══════════════════════════════════════════════════════════════════════════
# 3. void_distillation_tower 虚空蒸馏塔（clean 机身：工业藏青灰）
# ══════════════════════════════════════════════════════════════════════════
def _void_front(c):
    """正面（唯一操作面）：8×14 竖向塔剖面窗（顶汽白核 + 黄铜塔板与紫/深紫馏分分层）+ 白针负压表 + 馏分液位管。"""
    _shell(c)
    _panel(c, 1, 1, 8, 14, 1, "brass", "dark")
    c.rect(2, 2, 7, 3, VIO_D)
    c.rect(4, 2, 5, 3, WHITE)
    c.rect(2, 4, 7, 5, VIO)
    c.rect(2, 6, 7, 7, "brass")
    c.rect(2, 8, 7, 9, VIO_D)
    c.rect(2, 10, 7, 11, "brass")
    c.rect(2, 12, 7, 13, VIO)
    _gauge(c, 10, 2, WHITE)
    _panel(c, 10, 8, 14, 14, 1, "brass", "dark")
    c.rect(11, 10, 13, 11, VIO)
    c.rect(11, 12, 13, 13, VIO_D)


def _void_side(c):
    """侧面（服务通道）：中央 4px 暗色抽气立管贯穿上下 + 三道 6×2 黄铜法兰；两侧大面机壳；无表无灯无窗。"""
    _shell(c)
    c.rect(6, 1, 9, 14, "dark")
    for cy in (2, 7, 12):
        c.rect(5, cy, 10, cy + 1, "brass")


def _void_top(c):
    """顶面（屋顶机构）：俯视大圆形塔帽——黄铜圆盖 + 四条 2px 暗色径向槽 + 中央黄铜圆帽与 2×2 暗孔；无窗无表无发光。"""
    _shell(c)
    _disc(c, 8.0, 8.0, 5.8, "brass")
    c.rect(7, 2, 8, 5, "dark")
    c.rect(7, 10, 8, 13, "dark")
    c.rect(2, 7, 5, 8, "dark")
    c.rect(10, 7, 13, 8, "dark")
    _disc(c, 8.0, 8.0, 2.7, "brass")
    c.rect(7, 7, 8, 8, "dark")


def _void_back(c):
    """背面（检修散热）：上部两个 6×6 圆角排烟口（暗框+暗腔+暗芯，无余火）+ 下部 12×7 整幅百叶（2px 暗灰蓝叶片）；5 色、无黄铜、无发光。"""
    _shell(c)
    for ox in (1, 9):
        for yy in range(6):
            for xx in range(6):
                if xx in (0, 5) and yy in (0, 5):
                    continue
                c.px(ox + xx, 1 + yy, "frameLo")
        c.px(ox, 1, "edge")                 # 上切角并入外框，避免孤立 body
        c.px(ox + 5, 1, "edge")
        c.rect(ox + 1, 2, ox + 4, 5, "dark")
        c.rect(ox + 2, 3, ox + 3, 4, "frameLo")
    _panel(c, 2, 8, 13, 14, 1, "frameLo", "dark")
    c.rect(3, 9, 12, 10, "seam")
    c.rect(3, 12, 12, 13, "seam")


def _void_bottom(c):
    """底面（承重底座）：整面 14×14 暗色底板 + 四角 2×2 暗地脚 + 中央 4×4 暗色安装座（2×2 暗孔）；3 色最简。"""
    _shell(c)
    c.rect(1, 1, 14, 14, "dark")
    for (x, y) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(x, y, x + 1, y + 1, "frameLo")
    c.rect(6, 6, 9, 9, "frameLo")
    c.rect(7, 7, 8, 8, "dark")


# ══════════════════════════════════════════════════════════════════════════
# 5. bedrock_foundry 基岩合金熔铸炉（clean 机身：耐火砖灰粉）
# ══════════════════════════════════════════════════════════════════════════
def _foundry_front(c):
    """正面（唯一操作面）：熔流观察窗（黄铜浇口 + 白热→金→橙熔流与熔池）+ 橙针超高温表 + 金灯 + 旋钮。"""
    _shell(c)
    _panel(c, 1, 1, 9, 12, 1, "brass", "dark")
    c.rect(4, 2, 7, 3, "brass")
    c.rect(5, 4, 6, 5, HOT)
    c.rect(5, 6, 6, 7, GOLD)
    c.rect(2, 8, 8, 9, GOLD)
    c.rect(2, 10, 8, 11, ORANGE)
    _gauge(c, 10, 2, ORANGE)
    _lamp(c, 11, 7, GOLD)
    _knob(c, 11, 11, "brass", "dark")


def _foundry_side(c):
    """侧面（服务通道）：三根 2px 蓝色冷却水管纵向贯穿全高 + 两道 4×2 黄铜管箍；无表无灯无水珠。"""
    _shell(c)
    for bx in (2, 7, 12):
        c.rect(bx, 1, bx + 1, 14, BLUE)
    for cy in (4, 10):
        for bx in (1, 6, 11):
            c.rect(bx, cy, bx + 3, cy + 1, "brass")


def _foundry_top(c):
    """顶面（屋顶机构）：俯视大菱形加料斗——黄铜斗沿 + 暗色斗腔 + 中央 2×2 熔喉橙点；四角大面机壳，无窗无表。"""
    _shell(c)
    for y in range(16):
        for x in range(16):
            m = abs(x + 0.5 - 8.0) + abs(y + 0.5 - 8.0)
            if m <= 1.8:
                c.px(x, y, ORANGE)
            elif m <= 4.6:
                c.px(x, y, "dark")
            elif m <= 6.8:
                c.px(x, y, "brass")


def _foundry_back(c):
    """背面（检修散热）：双开大检修门——暗色门洞 + 两扇暗砖红门板 + 中央 2px 暗缝 + 四只 2×3 暗铰链 + 两只 2×3 暗拉手；4 色、无黄铜、无发光。"""
    _shell(c)
    c.rect(2, 1, 13, 14, "edge")
    c.rect(3, 2, 12, 13, "frameLo")
    c.rect(7, 2, 8, 13, "dark")
    for hy in (3, 10):
        c.rect(2, hy, 3, hy + 2, "dark")
        c.rect(12, hy, 13, hy + 2, "dark")
    c.rect(5, 7, 6, 9, "dark")
    c.rect(9, 7, 10, 9, "dark")


def _foundry_bottom(c):
    """底面（承重底座）：整面 14×14 暗色底板 + 四块 4×2 暗砖红承重垫脚（两行两列）；3 色最简。"""
    _shell(c)
    c.rect(1, 1, 14, 14, "dark")
    for (fx, fy) in ((3, 4), (9, 4), (3, 10), (9, 10)):
        c.rect(fx, fy, fx + 3, fy + 1, "frameLo")


# ══════════════════════════════════════════════════════════════════════════
# 设计注册（与 工具/console_designs/ 相同 API，可直接并入）
# ══════════════════════════════════════════════════════════════════════════
DESIGNS = {
    "aggregation_field": {
        "desc": "强场聚合场中控台（R2）：正面=厚重黄铜约束窗（紫等离子环+白核奇点）+场强表/灯/旋钮；侧面=双黄铜母排+暗色绝缘夹；顶面=俯视同心场环线圈；背面=整格双列大百叶；底面=暗色承重底板+双横向滑轨。",
        "front": _agg_front, "side": _agg_side, "top": _agg_top,
        "back": _agg_back, "bottom": _agg_bottom,
    },
    "molecular_reassembler": {
        "desc": "分子重组仪中控台（R2）：正面=竖窗六边分子链（青键+绿原子+白光束核）+稳定度表/灯/条；侧面=两列竖直黄铜料筒；顶面=十字转塔发射头；背面=整扇大检修门（铰链+拉手）；底面=暗色底板+双纵向滑轨。",
        "front": _mol_front, "side": _mol_side, "top": _mol_top,
        "back": _mol_back, "bottom": _mol_bottom,
    },
    "void_distillation_tower": {
        "desc": "虚空蒸馏塔中控台（R2）：正面=竖向塔剖面窗（黄铜塔板+紫/深紫馏分+白汽）+负压表+液位管；侧面=中央暗色立管+三道窄黄铜法兰；顶面=俯视圆形塔帽（径向槽+中心帽）；背面=双圆排烟口+整幅百叶；底面=暗色底板+四角地脚+中央安装座。",
        "front": _void_front, "side": _void_side, "top": _void_top,
        "back": _void_back, "bottom": _void_bottom,
    },
    "bedrock_foundry": {
        "desc": "基岩合金熔铸炉中控台（R2）：正面=熔流观察窗（黄铜浇口+白热金橙熔流）+超高温表/灯/旋钮；侧面=三根蓝色冷却水管+黄铜管箍；顶面=俯视菱形加料斗（中心 2×2 熔喉橙点）；背面=双开大检修门（中缝+铰链+拉手）；底面=暗色底板+四块承重垫脚。",
        "front": _foundry_front, "side": _foundry_side, "top": _foundry_top,
        "back": _foundry_back, "bottom": _foundry_bottom,
    },
}
