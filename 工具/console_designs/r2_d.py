# -*- coding: utf-8 -*-
"""D 组（冶金 4 台 + 机床 2 台；2026-12-31 移除 melting_furnace 后 5 → 4）中控台终端贴图 · R2 五面区分度重画（2026-12-30）。

基于 R1 ``预览/终端贴图重置-20261230/group_d/designs.py``：
本轮用户只做 clean 版本，并反馈 R1「五面看起来都差不多，难区分正反」。
因此 R2 保留 R1 正面（唯一主功能视窗 + 仪表 + 控件），其余四面全部重画，
建立一眼可分的「面语言」：

  front  正面：黄铜压边 8×8 主功能视窗 + 6×6 切角仪表 + 控件，对比最强、
               功能色最多；是五面中唯一有表盘 / 观察窗 / 发光功能色的面。
  back   背面：frameLo 暗色底 + 大百叶散热栅或大检修门（≥约 60% 画面），
               仅 bodyLo / dark / edge（最多 5 色），无表盘/窗/发光/亮色。
  side   侧面：平涂机壳 body + 贯穿上下的纵向管路 / 立柱 / 母排 / 散热鳍，
               无表盘/屏幕/观察窗/灯，最多 1 个小接头；大面积留机壳底色。
  top    顶面：平涂机壳 body + 单一大型俯视机构（排烟罩 / 炉口 / 真空法兰 /
               顶盖 / 电机罩 / 齿轮盖 / 悬臂），无窗无表；4–5 色，最多一点
               内部余烬/炉火小点缀。
  bottom 底面：edge 暗底 + dark 承重梁 / 板 + frameLo 地脚，2–4 色大块平涂，
               最暗最简单，近似剪影，无任何功能图案。

只依赖 console_term_lib；每面在 16×16 Canvas 上独立绘制，3–7 个实色、
4 邻孤立像素 0、通道 ≤238。机壳 token 全部来自 palette（仍兼容
LIB.set_machine_body(mid, BODY.BODY_COLORS[mid][0]) 派生），本轮仅交付与
预览 clean。

接口：DESIGNS = {mid: {"desc", "front", "side", "top", "back", "bottom"}}，
每个 fn(canvas) 可直接用于 LIB.render_face(design, face, "clean", mid=mid)。
"""
import console_term_lib as LIB
from console_term_lib import (
    GREEN, CYAN, ORANGE, GOLD, WHITE, CHLORINE, ARC,
)

# ── 本组功能字面色（均为 console_term_lib 公开常量，通道 ≤238）──────────────
_HOT = ORANGE      # 炽热/熔体/加热体
_GLOW = GOLD       # 高温高亮/熔流/坯件


# ── 通用绘制小工具 ──────────────────────────────────────────────────────────
def _base(c):
    """平涂搪瓷机壳：body 底 + 1px edge 描边（front / side / top 共用）。"""
    c.fill("body")
    c.frame(0, 0, 15, 15, "edge")


def _back_base(c):
    """背面暗色底：frameLo 底 + 1px edge 描边。"""
    c.fill("frameLo")
    c.frame(0, 0, 15, 15, "edge")


def _bottom_base(c):
    """底面最暗底：整面 edge 平涂（不另描边）。"""
    c.fill("edge")


def _window(c, x0, y0, x1, y1, rim="brass", cavity="dark"):
    """观察窗（仅正面）：1px 黄铜压边 + 深色内腔。"""
    c.frame(x0, y0, x1, y1, rim)
    c.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, cavity)
    return (x0 + 1, y0 + 1, x1 - 1, y1 - 1)


def _disc(c, cx, cy, r, col):
    """实心圆盘（像素化，带 0.35 半径补偿）；用于正面坩埚/刀盘与顶面法兰/罩盖。"""
    rr = (r + 0.35) ** 2
    for y in range(16):
        for x in range(16):
            if (x - cx) ** 2 + (y - cy) ** 2 <= rr:
                c.px(x, y, col)


def _chamfer_rect(c, x0, y0, x1, y1, cut, col):
    """切角矩形（八角块）：顶/底 cut 行按 45° 内收；用于顶面炉口/电机罩。"""
    for y in range(y0, y1 + 1):
        d = min(y - y0, y1 - y)
        inset = max(0, cut - d)
        c.hline(x0 + inset, x1 - inset, y, col)


def _gauge(c, x0, y0, needle, pos="N", rim="brass", face="dark"):
    """6×6 切角圆表盘（仅正面）：1px 圈 + 4×4 表底 + 2×2 轮毂 + 方向指针。"""
    for i, (a, b) in enumerate(((1, 4), (0, 5), (0, 5), (0, 5), (0, 5), (1, 4))):
        c.hline(x0 + a, x0 + b, y0 + i, rim)
    c.rect(x0 + 1, y0 + 1, x0 + 4, y0 + 4, face)
    c.rect(x0 + 2, y0 + 2, x0 + 3, y0 + 3, needle)
    if pos == "N":
        c.rect(x0 + 2, y0 + 1, x0 + 3, y0 + 1, needle)
    elif pos == "S":
        c.rect(x0 + 2, y0 + 4, x0 + 3, y0 + 4, needle)
    elif pos == "E":
        c.rect(x0 + 4, y0 + 2, x0 + 4, y0 + 3, needle)
    elif pos == "W":
        c.rect(x0 + 1, y0 + 2, x0 + 1, y0 + 3, needle)
    elif pos == "NE":
        c.rect(x0 + 3, y0 + 1, x0 + 4, y0 + 2, needle)
    elif pos == "SE":
        c.rect(x0 + 3, y0 + 3, x0 + 4, y0 + 4, needle)
    elif pos == "SW":
        c.rect(x0 + 1, y0 + 3, x0 + 2, y0 + 4, needle)
    elif pos == "NW":
        c.rect(x0 + 1, y0 + 1, x0 + 2, y0 + 2, needle)


def _knob6(c, x0, y0, ring="brass", hub="dark", corner_edge=False):
    """6×6 切角旋钮/手轮（仅正面）：2px 厚环 + 2×2 深色轮毂。"""
    for i, (a, b) in enumerate(((1, 4), (0, 5), (0, 5), (0, 5), (0, 5), (1, 4))):
        c.hline(x0 + a, x0 + b, y0 + i, ring)
    c.rect(x0 + 2, y0 + 2, x0 + 3, y0 + 3, hub)
    if corner_edge:
        c.px(x0 + 5, y0 + 5, "edge")


# ═══════════════════════════════════════════════════════════════════════════
# 1. roasting_kiln · 回转窑焙烧矿石
# ═══════════════════════════════════════════════════════════════════════════
def _rk_front(c):
    """正面（唯一操作面）：倾斜回转窑剖面窗（窑壳斜带+火焰+料层+托轮座）+ 窑温表 + 状态灯/风栅。"""
    _base(c)
    _window(c, 1, 2, 8, 12)
    rows = {3: (2, 5), 4: (2, 5), 5: (2, 5), 6: (3, 6),
            7: (3, 6), 8: (4, 7), 9: (4, 7), 10: (4, 7)}
    for y, (xs, xe) in rows.items():
        c.hline(xs, xe, y, "frameHi")
    for y, (xs, xe) in rows.items():
        if xe - xs >= 2:
            c.hline(xs + 1, xe - 1, y, _GLOW if y <= 6 else _HOT)
    c.rect(4, 11, 7, 11, "frameHi")
    _gauge(c, 9, 2, _HOT, "SE")
    c.rect(10, 9, 11, 10, _GLOW)
    c.rect(10, 12, 13, 13, "dark")


def _rk_side(c):
    """侧面（纵向动力面）：中央纵向传动轴/链槽（4px 轴 + 2px 链槽）+ 两道黄铜轴承箍。"""
    _base(c)
    c.rect(6, 1, 9, 14, "frameHi")      # 贯穿上下的纵向传动轴/导轨
    c.rect(7, 2, 8, 13, "dark")         # 2px 纵向链槽
    c.rect(5, 3, 10, 4, "brass")        # 上轴承箍 6×2
    c.rect(5, 11, 10, 12, "brass")      # 下轴承箍 6×2


def _rk_top(c):
    """顶面（俯视单机构）：大圆形排烟罩 + 右向烟道（frameHi 罩/道 + dark 口/槽 + 2×2 GOLD 余烬点缀）。"""
    _base(c)
    _disc(c, 5.5, 7.5, 4.6, "frameHi")
    _disc(c, 5.5, 7.5, 2.7, "dark")
    c.rect(5, 7, 6, 8, _GLOW)
    c.rect(9, 5, 14, 10, "frameHi")
    c.rect(10, 7, 14, 8, "dark")


def _rk_back(c):
    """背面（散热维护面）：整面大横向百叶栅（bodyLo 栅框 + 四道 2px dark 百叶，约占 66%）。"""
    _back_base(c)
    c.frame(2, 1, 13, 14, "bodyLo")
    for y in (2, 5, 8, 11):
        c.rect(3, y, 12, y + 1, "dark")


def _rk_bottom(c):
    """底面（承重剪影）：edge 暗底 + 两条纵向 dark 承重底梁 + 两道 frameLo 横向联结梁。"""
    _bottom_base(c)
    c.rect(3, 1, 5, 14, "dark")
    c.rect(10, 1, 12, 14, "dark")
    c.rect(3, 4, 12, 5, "frameLo")
    c.rect(3, 10, 12, 11, "frameLo")


# ═══════════════════════════════════════════════════════════════════════════
# 3. vacuum_arc_furnace · 真空自耗电极电弧熔炼
# ═══════════════════════════════════════════════════════════════════════════
def _vaf_front(c):
    """正面（唯一操作面）：真空电弧窗（自耗电极+ARC 电弧+熔池铜坩埚）+ 真空表 + ARC 状态灯 + 进给拨杆。"""
    _base(c)
    _window(c, 1, 2, 8, 12)
    c.rect(4, 3, 5, 6, "frameHi")
    c.rect(4, 7, 5, 8, ARC)
    c.rect(2, 9, 2, 11, "frameHi")
    c.rect(7, 9, 7, 11, "frameHi")
    c.rect(2, 11, 7, 11, "frameHi")
    c.rect(3, 9, 6, 10, _HOT)
    _gauge(c, 9, 2, ARC, "SW")
    c.rect(10, 9, 11, 10, ARC)
    c.rect(10, 12, 13, 13, "dark")
    c.rect(11, 11, 12, 14, "brass")


def _vaf_side(c):
    """侧面（纵向管路/立柱面）：左 brass 真空抽气立管 + 右 frameHi 电极进给立柱（含 2px dark 滑槽 + 两道 brass 夹箍）。"""
    _base(c)
    c.rect(3, 1, 5, 14, "brass")
    c.rect(10, 1, 13, 14, "frameHi")
    c.rect(11, 2, 12, 13, "dark")
    c.rect(10, 4, 13, 5, "brass")
    c.rect(10, 10, 13, 11, "brass")
    c.rect(2, 7, 6, 8, "dark")


def _vaf_top(c):
    """顶面（俯视单机构）：大圆形真空法兰（frameHi + dark 口 + 四颗 brass 螺栓）+ 纵向 brass 电极进给杆与夹座。"""
    _base(c)
    _disc(c, 7.5, 7.5, 5.8, "frameHi")
    _disc(c, 7.5, 7.5, 3.6, "dark")
    for (x, y) in ((3, 4), (11, 4), (3, 10), (11, 10)):
        c.rect(x, y, x + 1, y + 1, "brass")
    c.rect(7, 1, 8, 13, "brass")
    c.rect(6, 2, 9, 3, "brass")


def _vaf_back(c):
    """背面（检修门面）：整扇大检修门（bodyLo 门板）+ 左铰链/右锁扣（dark）+ 中央 frameLo 圆形冲压盖与 2×2 dark 中心螺栓。"""
    _back_base(c)
    c.rect(2, 1, 13, 14, "bodyLo")
    c.frame(2, 1, 13, 14, "edge")
    c.rect(3, 2, 4, 3, "dark")
    c.rect(3, 12, 4, 13, "dark")
    c.rect(11, 6, 12, 9, "dark")
    _disc(c, 7.5, 7.5, 3.0, "frameLo")
    c.rect(7, 7, 8, 8, "dark")


def _vaf_bottom(c):
    """底面（承重剪影）：edge 暗底 + 大圆形 dark 承重底座 + 四角 frameLo 2×2 地脚 + 中央 frameLo 2×2 排液口。"""
    _bottom_base(c)
    _disc(c, 7.5, 7.5, 5.8, "dark")
    for (x, y) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(x, y, x + 1, y + 1, "frameLo")
    c.rect(7, 7, 8, 8, "frameLo")


# ═══════════════════════════════════════════════════════════════════════════
# 4. sintering_furnace · 真空/气氛高温烧结
# ═══════════════════════════════════════════════════════════════════════════
def _sf_front(c):
    """正面（唯一操作面）：烧结腔窗（上下 ORANGE 发热体带 + 两层 GOLD 坯件）+ 真空/温度表 + 温控曲线屏。"""
    _base(c)
    _window(c, 1, 2, 8, 12)
    c.rect(2, 3, 7, 4, _HOT)
    c.rect(3, 5, 6, 6, _GLOW)
    c.rect(3, 8, 6, 9, _GLOW)
    c.rect(2, 10, 7, 11, _HOT)
    _gauge(c, 9, 2, _HOT, "NE")
    c.rect(9, 9, 14, 13, "brass")
    c.rect(10, 10, 13, 12, "screen")
    for (x, y) in ((10, 12), (11, 12), (11, 11), (12, 11), (12, 10), (13, 10)):
        c.px(x, y, _GLOW)


def _sf_side(c):
    """侧面（纵向母排面）：三根 2px brass 纵向母排贯穿上下 + 每根两道 2×2 dark 绝缘块。"""
    _base(c)
    for x in (3, 7, 11):
        c.rect(x, 1, x + 1, 14, "brass")
        c.rect(x, 4, x + 1, 5, "dark")
        c.rect(x, 10, x + 1, 11, "dark")


def _sf_top(c):
    """顶面（俯视单机构）：大八角炉顶盖/吊装法兰（brass 外圈 + frameHi 内盖 + frameLo 2×2 中心凹台）。"""
    _base(c)
    _chamfer_rect(c, 2, 2, 13, 13, 2, "brass")
    _chamfer_rect(c, 3, 3, 12, 12, 2, "frameHi")
    c.rect(7, 7, 8, 8, "frameLo")


def _sf_back(c):
    """背面（百叶门面）：大号双列百叶门（bodyLo 门板 + edge 边 + 两列各三道 3×2 dark 百叶）。"""
    _back_base(c)
    c.rect(2, 1, 13, 14, "bodyLo")
    c.frame(2, 1, 13, 14, "edge")
    for y in (2, 6, 10):
        c.rect(4, y, 6, y + 1, "dark")
        c.rect(9, y, 11, y + 1, "dark")


def _sf_bottom(c):
    """底面（承重剪影）：edge 暗底 + frameLo 12×12 大方底板 + 中央 8×8 dark 承重台 + frameLo 2×2 中心垫脚。"""
    _bottom_base(c)
    c.rect(2, 2, 13, 13, "frameLo")
    c.rect(4, 4, 11, 11, "dark")
    c.rect(7, 7, 8, 8, "frameLo")


# ═══════════════════════════════════════════════════════════════════════════
# 5. leaching_vat · 酸碱溶液浸出矿浆搅拌
# ═══════════════════════════════════════════════════════════════════════════
def _lv_front(c):
    """正面（唯一操作面）：浸出槽窗（搅拌轴 + 双层桨叶 + CHLORINE 矿浆 + WHITE 气泡）+ pH 表 + 液位计。"""
    _base(c)
    _window(c, 1, 2, 8, 12)
    c.rect(2, 5, 7, 11, CHLORINE)
    c.rect(4, 3, 5, 11, "frameHi")
    c.rect(2, 6, 7, 6, "frameHi")
    c.rect(2, 9, 7, 9, "frameHi")
    c.rect(2, 7, 3, 8, WHITE)
    c.rect(6, 10, 7, 11, WHITE)
    _gauge(c, 9, 2, CHLORINE, "NE")
    c.frame(10, 9, 13, 13, "brass")
    c.rect(11, 10, 12, 12, "dark")
    c.rect(11, 11, 12, 12, CHLORINE)


def _lv_side(c):
    """侧面（纵向储罐/立管面）：左立式储酸罐（brass 顶盖 + frameHi 罐体 + 两道 dark 箍带）+ 右 brass 加酸立管与 dark 管箍。"""
    _base(c)
    c.rect(3, 2, 7, 13, "frameHi")
    c.rect(3, 2, 7, 3, "brass")
    c.rect(3, 7, 7, 8, "dark")
    c.rect(3, 12, 7, 13, "dark")
    c.rect(11, 1, 13, 14, "brass")
    c.rect(10, 6, 14, 7, "dark")


def _lv_top(c):
    """顶面（俯视单机构）：大圆角方形搅拌电机罩（frameHi）+ dark 散热风道环 + frameHi 4×4 内盖 + brass 2×2 搅拌轴头。"""
    _base(c)
    _chamfer_rect(c, 2, 2, 13, 13, 1, "frameHi")
    _disc(c, 7.5, 7.5, 3.6, "dark")
    _disc(c, 7.5, 7.5, 1.9, "frameHi")
    c.rect(7, 7, 8, 8, "brass")


def _lv_back(c):
    """背面（竖向百叶面）：整面竖向百叶栅（bodyLo 栅框 + 三道 2×10 dark 竖百叶）+ 底部 2px dark 集液排液槽，约占 66%。"""
    _back_base(c)
    c.frame(2, 1, 13, 12, "bodyLo")
    for x in (3, 7, 11):
        c.rect(x, 2, x + 1, 11, "dark")
    c.rect(2, 13, 13, 14, "dark")


def _lv_bottom(c):
    """底面（承重剪影）：edge 暗底 + dark 12×12 大托盘 + frameLo 2px 十字加强筋 + 四角 frameLo 2×2 地脚。"""
    _bottom_base(c)
    c.rect(2, 2, 13, 13, "dark")
    c.rect(7, 2, 8, 13, "frameLo")
    c.rect(2, 7, 13, 8, "frameLo")
    for (x, y) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        c.rect(x, y, x + 1, y + 1, "frameLo")


# ═══════════════════════════════════════════════════════════════════════════
# 6. lathe · 卡盘车削轴套类零件
# ═══════════════════════════════════════════════════════════════════════════
def _lt_front(c):
    """正面（唯一操作面）：卡盘+工件+车刀窗（WHITE 切屑）+ 主轴转速表 + 黄铜进给手轮。"""
    _base(c)
    _window(c, 1, 2, 8, 12)
    c.rect(2, 4, 4, 9, "frameHi")
    c.rect(3, 6, 4, 7, "brass")
    c.rect(5, 5, 7, 6, "frameHi")
    c.rect(6, 7, 7, 8, "brass")
    c.rect(5, 9, 7, 10, "dark")
    c.rect(4, 7, 5, 8, WHITE)
    _gauge(c, 9, 2, GREEN, "NE")
    _knob6(c, 9, 9, "brass", "dark", corner_edge=True)


def _lt_side(c):
    """侧面（纵向管路面）：中央 brass 冷却液立管贯穿上下 + 两道 frameHi 大管箍 + 中段一个 dark 2×2 小阀接头。"""
    _base(c)
    c.rect(6, 1, 8, 14, "brass")
    c.rect(4, 4, 10, 5, "frameHi")
    c.rect(4, 10, 10, 11, "frameHi")
    c.rect(9, 7, 10, 8, "dark")


def _lt_top(c):
    """顶面（俯视单机构）：大齿轮箱顶盖（brass 大齿盘 r=5.2 + 四向 2×2 轮齿 + dark 圆内腔 + frameHi 2×2 轮毂）。"""
    _base(c)
    _disc(c, 7.5, 7.5, 5.2, "brass")
    c.rect(7, 1, 8, 2, "brass")
    c.rect(7, 13, 8, 14, "brass")
    c.rect(1, 7, 2, 8, "brass")
    c.rect(13, 7, 14, 8, "brass")
    _disc(c, 7.5, 7.5, 3.0, "dark")
    c.rect(7, 7, 8, 8, "frameHi")


def _lt_back(c):
    """背面（百叶检修门面）：大号百叶检修门（bodyLo 门板 + 三道 6×2 dark 百叶 + frameLo 铰链/锁扣）。"""
    _back_base(c)
    c.rect(2, 1, 13, 14, "bodyLo")
    c.frame(2, 1, 13, 14, "edge")
    for y in (4, 7, 10):
        c.rect(4, y, 9, y + 1, "dark")
    for y in (2, 12):
        c.rect(3, y, 4, y + 1, "frameLo")
    c.rect(11, 6, 12, 9, "frameLo")


def _lt_bottom(c):
    """底面（承重剪影）：edge 暗底 + 两条横向 dark 床身底梁 + 四角 frameLo 3×2 地脚垫块。"""
    _bottom_base(c)
    c.rect(1, 3, 14, 5, "dark")
    c.rect(1, 10, 14, 12, "dark")
    for (x, y) in ((2, 1), (11, 1), (2, 13), (11, 13)):
        c.rect(x, y, x + 2, y + 1, "frameLo")


# ═══════════════════════════════════════════════════════════════════════════
# 7. machine_tool · 卧式铣刀铣削平面/台阶/沟槽
# ═══════════════════════════════════════════════════════════════════════════
def _mt_front(c):
    """正面（唯一操作面）：卧式铣刀窗（横向刀杆+brass 铣刀盘+frameHi 工件与沟槽+WHITE 切屑）+ 进给刻度表 + 丝杠手轮。"""
    _base(c)
    _window(c, 1, 2, 8, 12)
    c.rect(2, 3, 7, 4, "frameHi")
    c.rect(2, 9, 7, 10, "frameHi")
    c.rect(5, 9, 6, 9, "dark")
    c.rect(2, 11, 7, 11, "dark")
    _disc(c, 4.5, 5.5, 2.0, "brass")
    c.rect(4, 3, 5, 4, "brass")
    c.rect(4, 7, 5, 8, "brass")
    c.rect(4, 5, 5, 6, "frameHi")
    c.rect(6, 7, 7, 8, WHITE)
    _gauge(c, 9, 2, GREEN, "NE")
    _knob6(c, 9, 9, "brass", "dark", corner_edge=True)


def _mt_side(c):
    """侧面（纵向散热鳍面）：大纵向散热鳍柱（frameHi 10×10 + 两道 2×6 dark 鳍槽 + 上下 frameLo 2px 端箍）。"""
    _base(c)
    c.rect(3, 3, 12, 12, "frameHi")
    c.rect(5, 5, 6, 10, "dark")
    c.rect(9, 5, 10, 10, "dark")
    c.rect(3, 3, 12, 4, "frameLo")
    c.rect(3, 11, 12, 12, "frameLo")


def _mt_top(c):
    """顶面（俯视单机构）：大水平悬臂（frameHi 横贯全宽）+ 2px dark 悬臂槽 + 左端 brass 主轴轴承座与 frameHi 轴头。"""
    _base(c)
    c.rect(1, 5, 14, 10, "frameHi")
    c.rect(10, 7, 14, 8, "dark")
    _disc(c, 5.5, 7.5, 3.9, "brass")
    _disc(c, 5.5, 7.5, 2.2, "dark")
    c.rect(5, 7, 6, 8, "frameHi")


def _mt_back(c):
    """背面（横向百叶检修门面）：大号检修门（bodyLo + edge 边）+ 四道 7×2 dark 横向百叶 + frameLo 铰链/右侧门闩。"""
    _back_base(c)
    c.rect(2, 1, 13, 14, "bodyLo")
    c.frame(2, 1, 13, 14, "edge")
    for y in (3, 6, 9, 12):
        c.rect(4, y, 10, y + 1, "dark")
    c.rect(11, 6, 12, 9, "frameLo")
    c.rect(2, 5, 3, 6, "frameLo")
    c.rect(2, 9, 3, 10, "frameLo")


def _mt_bottom(c):
    """底面（承重剪影）：edge 暗底 + 4px 宽 dark 十字主承重梁 + 四角 frameLo 3×3 地脚。"""
    _bottom_base(c)
    c.rect(6, 1, 9, 14, "dark")
    c.rect(1, 6, 14, 9, "dark")
    for (x, y) in ((1, 1), (12, 1), (1, 12), (12, 12)):
        c.rect(x, y, x + 2, y + 2, "frameLo")


# ── 导出 ───────────────────────────────────────────────────────────────────
DESIGNS = {
    "roasting_kiln": {
        "desc": "倾斜回转窑焙烧矿石，氧化/还原转化为下一工序原料。",
        "front": _rk_front, "side": _rk_side, "top": _rk_top,
        "back": _rk_back, "bottom": _rk_bottom,
    },
    "vacuum_arc_furnace": {
        "desc": "真空下自耗电极电弧熔炼活泼/难熔金属。",
        "front": _vaf_front, "side": _vaf_side, "top": _vaf_top,
        "back": _vaf_back, "bottom": _vaf_bottom,
    },
    "sintering_furnace": {
        "desc": "真空/气氛下高温烧结粉末坯件致密化。",
        "front": _sf_front, "side": _sf_side, "top": _sf_top,
        "back": _sf_back, "bottom": _sf_bottom,
    },
    "leaching_vat": {
        "desc": "酸/碱溶液浸出矿浆，把目标金属转入液相。",
        "front": _lv_front, "side": _lv_side, "top": _lv_top,
        "back": _lv_back, "bottom": _lv_bottom,
    },
    "lathe": {
        "desc": "主轴夹持旋转工件，车刀车削轴/套类零件。",
        "front": _lt_front, "side": _lt_side, "top": _lt_top,
        "back": _lt_back, "bottom": _lt_bottom,
    },
    "machine_tool": {
        "desc": "卧式铣刀旋转铣削平面、台阶与沟槽。",
        "front": _mt_front, "side": _mt_side, "top": _mt_top,
        "back": _mt_back, "bottom": _mt_bottom,
    },
}
