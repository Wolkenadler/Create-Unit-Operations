# -*- coding: utf-8 -*-
"""group_e2 · R2（clean-only，强化五面区分度）：终局发电 4 台终端 16×16 贴图。

负责机器（machine_id 不含 machine_console_ 前缀）：
  · spatial_compressor  空间压缩工厂（冷轧钢灰机身）
  · thermal_power_unit  火力发电机组（红砖机身）
  · fuel_cell_plant     燃料电池发电机组（暖卡其搪瓷机身）
  · solar_pv_plant      太阳能光伏电站（深蓝光伏玻璃机身）

R2 五面语法（与 预览/终端贴图重置-R2-20261230/设计简报-R2.md 一致）：
  front  唯一操作面：黄铜框主功能视窗/主机构 + 指针表 + 读数条/灯（全机唯一有表盘、
         唯一有深色发光观察窗、功能色最多最亮的一面；由 R1 正面沿用）。
  back   检修散热面：bodyLo/frameLo 偏暗低彩度底 + 大百叶或大检修门（占画面 65–77%）；
         只用机壳暗色/框架/钢色/炭黑，无表盘、无窗、无发光、无亮色标记（4–5 色）。
  side   服务通道面：body 露底 + 贯穿上下的纵向管路/母排/散热鳍/电缆/煤槽（2–3 条），
         无表盘、无屏幕、无观察窗（5–6 色）。
  top    屋顶机构面：body 露底 + 一个大型俯视机构（场发生器 / 砖砌烟囱 / 黄铜排汽帽 /
         光伏阵列）；无表无窗，功能色只作 2×2 点芯或机构本体色（5 色）。
  bottom 承重底座面：edge/dark 暗底 + 大块钢底板/格栅/底梁/底架 + 地脚；最暗最简（3–4 色）。

硬指标：16×16；每面 clean 解析后 3–7 色；4 邻孤立像素 0；max channel ≤238；
       机壳色一律走 palette token（由 LIB.set_machine_body 派生），不写死机壳底色。
       R2 只产出/校验/预览 clean；本文件仍只用 token + 语义字面色，未写死任何
       palette 专属机壳颜色。
"""
import math

from console_term_lib import *

# ── 功能语义字面色（clean 下为机器识别色；不参与机壳派生）────────────────────
_BRICK = "#a5553c"     # 烟囱砖红（火力机组顶面主机构色）
_PV = "#2f6b9e"        # 光伏电池片蓝（顶面阵列）
_AG = "#b0b8c0"        # 镀银栅线 / 散热鳍（= LIB.STEEL_HI）


# ══════════════════════════════════════════════════════════════════════════
# 公共绘制辅助（下划线开头，import * 时不外泄）
# ══════════════════════════════════════════════════════════════════════════
def _base(c):
    """正面/侧面/顶面底：body 平涂 + 1px edge 描边。"""
    c.fill("body")
    c.frame(0, 0, 15, 15, "edge")


def _service_base(c):
    """背面底：bodyLo 偏暗机壳 + 1px edge 描边（低对比、无亮色）。"""
    c.fill("bodyLo")
    c.frame(0, 0, 15, 15, "edge")


def _dark_base(c):
    """底面底：edge 暗色承重底（不再描边，整体最暗）。"""
    c.fill("edge")


def _bolts(c, col="brass"):
    """四角 2×2 螺栓垫块（列 1–2 / 13–14，行 1–2 / 13–14）。"""
    for (x, y) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(x, y, x + 1, y + 1, col)


def _gauge(c, cx, cy, r, angle, rim="brass", face="dark", needle=GOLD):
    """6×6 方形面板指针表（仅正面调用）：黄铜表圈 + 4×4 深色表底 + 2px 粗指针（0°=正上）。

    指针用连续 2×2 方块盖章，斜向指针也不产生孤立暗像素；表心 2×2 轮毂同指针色。
    """
    x0 = int(math.floor(cx - 2.5))
    y0 = int(math.floor(cy - 2.5))
    c.rect(x0, y0, x0 + 5, y0 + 5, rim)
    c.rect(x0 + 1, y0 + 1, x0 + 4, y0 + 4, face)
    rad = math.radians(angle)
    ln = 2.1
    steps = 5
    for i in range(steps + 1):
        t = ln * i / steps
        bx = int(round(cx + math.sin(rad) * t - 0.5))
        by = int(round(cy - math.cos(rad) * t - 0.5))
        c.rect(bx, by, bx + 1, by + 1, needle)


# ══════════════════════════════════════════════════════════════════════════
# 1. spatial_compressor 空间压缩工厂
#    front  R1：收腰紫场环夹金块的扭曲观察窗 + 稳定度表/条/双灯（唯一视窗+仪表面）
#    side   纵向场母排导管 ×2（暗槽 + 2px 等离子芯 + 黄铜卡箍）
#    top    大型俯视场发生器（黄铜壳环 / dark 环槽 / 黄铜转子盘 / 2×2 等离子点芯）
#    back   暗色单开钢制检修门（冲压内框 + 3 铰链 + 暗色拉手）
#    bottom 暗色承重锚座（钢底板 + 四角地脚 + 中央方形锚环/锚孔）
# ══════════════════════════════════════════════════════════════════════════
def _spatial_front(c):
    """正面（唯一视窗+仪表面）：空间扭曲观察窗 + 6×6 稳定度表 + 3/4 金稳定条 + 两颗运行灯。"""
    _base(c)
    # 观察窗：黄铜框 1..8 × 1..12，炭黑内腔 2..7 × 2..11
    c.frame(1, 1, 8, 12, "brass")
    c.rect(2, 2, 7, 11, "dark")
    # 畸变场环（VIOLET，2px 厚）：上下满弧 + 两侧竖壁，腰部 y=6..7 向内收 1px（折叠/夹紧）
    c.rect(2, 2, 7, 2, VIOLET)
    c.rect(2, 11, 7, 11, VIOLET)
    c.rect(2, 3, 3, 10, VIOLET)
    c.rect(6, 3, 7, 10, VIOLET)
    c.px(2, 6, "dark"); c.px(2, 7, "dark")
    c.px(7, 6, "dark"); c.px(7, 7, "dark")
    # 压缩轴：上下 PLASMA 压向中心 2×2 GOLD 物资块
    c.rect(4, 4, 5, 5, PLASMA)
    c.rect(4, 6, 5, 7, GOLD)
    c.rect(4, 8, 5, 9, PLASMA)
    # 右上稳定度表（金针）+ 右下稳定条（3/4 金条）
    _gauge(c, 11.5, 4.5, 3.0, 38, rim="brass", face="dark", needle=GOLD)
    c.frame(9, 9, 14, 12, "brass")
    c.rect(10, 10, 13, 11, "dark")
    c.rect(10, 10, 12, 11, GOLD)
    # 底部两颗 2×2 运行灯（场开 / 压缩中）
    c.rect(9, 13, 10, 14, VIOLET)
    c.rect(13, 13, 14, 14, PLASMA)


def _spatial_side(c):
    """侧面（纵向动力导管）：两条贯穿 y=1..14 的场母排导管（3px 暗槽 + 2px 等离子芯）+ 黄铜卡箍。"""
    _base(c)
    for x0 in (3, 10):
        c.rect(x0, 1, x0 + 2, 14, "dark")      # 3px 暗槽（贯穿上下）
        c.rect(x0 + 1, 1, x0 + 2, 14, PLASMA)  # 2px 等离子母排芯
        c.rect(x0 - 1, 3, x0 + 3, 4, "brass")  # 上黄铜卡箍 5×2
        c.rect(x0 - 1, 11, x0 + 3, 12, "brass")  # 下黄铜卡箍 5×2


def _spatial_top(c):
    """顶面（大型俯视场发生器）：黄铜壳环 / dark 环槽 / 黄铜转子盘 / 2×2 等离子点芯 + 四角螺栓。"""
    _base(c)
    cx = cy = 7.5
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if 4.0 < d <= 5.6:
                c.px(x, y, "brass")       # 外黄铜壳环
            elif 2.6 < d <= 4.0:
                c.px(x, y, "dark")        # 环槽
            elif 1.1 < d <= 2.6:
                c.px(x, y, "brass")       # 内转子盘
            elif d <= 1.1:
                c.px(x, y, PLASMA)        # 2×2 等离子点芯
    _bolts(c, "brass")


def _spatial_back(c):
    """背面（暗色单开钢制检修门）：14×14 门框/门扇（≈77%）+ 冲压内框线 + 3 铰链 + 2×4 暗色拉手。"""
    _service_base(c)
    c.rect(1, 1, 14, 14, "frameLo")       # 门框 14×14
    c.rect(2, 2, 13, 13, "bodyLo")        # 门扇 12×12
    c.frame(3, 3, 12, 12, "edge")         # 冲压内框线 1px
    for y0 in (3, 7, 11):                 # 左侧 3 个 2×2 铰链
        c.rect(1, y0, 2, y0 + 1, "frame")
    c.rect(9, 6, 10, 9, "dark")           # 右侧 2×4 暗色拉手


def _spatial_bottom(c):
    """底面（暗色承重锚座）：edge 暗底 + dark 钢底板 12×12 + 四角 frameLo 地脚 + 中央 bodyLo 方形锚环 / 2×2 锚孔。"""
    _dark_base(c)
    c.rect(2, 2, 13, 13, "dark")
    for (x, y) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(x, y, x + 1, y + 1, "frameLo")
    c.rect(5, 5, 10, 10, "bodyLo")        # 2px 厚方形锚环
    c.rect(7, 7, 8, 8, "dark")            # 2×2 锚孔


# ══════════════════════════════════════════════════════════════════════════
# 2. thermal_power_unit 火力发电机组
#    front  R1：锅炉火窗（三色火焰 + 2px 炉排 + 余烬）+ 蒸汽压力表/出力条
#    side   纵向给煤槽（dark + 黄铜箍）与纵向蒸汽立管（黄铜 + 2px 高光法兰）
#    top    大型砖砌烟囱俯视（砖红大环 + dark 烟道口 + 2×2 余火点芯）
#    back   暗色双开大检修门（14×14≈77% + 2px 中央门缝 + 4 铰链 + 2 个 2×4 拉手）
#    bottom 暗色灰坑炉排（2px 网格，3 色）
# ══════════════════════════════════════════════════════════════════════════
def _thermal_front(c):
    """正面（唯一视窗+仪表面）：锅炉火窗 + 6×6 蒸汽压力表（红针）+ 3/4 橙出力条。"""
    _base(c)
    # 火窗：黄铜框 1..8 × 1..13，内腔 dark 2..7 × 2..12
    c.frame(1, 1, 8, 13, "brass")
    c.rect(2, 2, 7, 12, "dark")
    # 火焰（逐行 6px 内景；O=ORANGE，G=GOLD，R=RED，B=brass）：
    # 火舌起于窗顶 y=2；炉排占 y=10..11 两行（2px 结构线）；y=12 为炉底余烬
    fire = [
        "..OO..",   # y=2  火舌
        ".OOOO.",   # y=3
        ".OGGO.",   # y=4  金心
        "OOGGOO",   # y=5
        "OGGGGO",   # y=6  旺火
        "RGGGGR",   # y=7
        "ROGGOR",   # y=8
        "ROOOOR",   # y=9
        "BBBBBB",   # y=10 2px 黄铜炉排上沿
        "BBBBBB",   # y=11 2px 黄铜炉排下沿
        "RROOOO",   # y=12 炉排下余烬（红/橙）
    ]
    fmap = {".": "dark", "O": ORANGE, "G": GOLD, "R": RED, "B": "brass"}
    for dy, row in enumerate(fire):
        for dx, ch in enumerate(row):
            c.px(2 + dx, 2 + dy, fmap[ch])
    # 右上：蒸汽压力表（红针，高读数）；右下：出力条（3/4 橙条）
    _gauge(c, 11.5, 4.5, 3.0, 62, rim="brass", face="dark", needle=RED)
    c.frame(9, 9, 14, 12, "brass")
    c.rect(10, 10, 13, 11, "dark")
    c.rect(10, 10, 12, 11, ORANGE)


def _thermal_side(c):
    """侧面（纵向管线）：左侧 3px dark 给煤竖槽（2 道黄铜箍）+ 右侧 3px 黄铜蒸汽立管（2 道 2px 高光法兰）。"""
    _base(c)
    # 左：纵向给煤槽（x=2..4，贯穿 y=1..14）+ 黄铜箍 5×2 ×2
    c.rect(2, 1, 4, 14, "dark")
    c.rect(1, 4, 5, 5, "brass")
    c.rect(1, 10, 5, 11, "brass")
    # 右：纵向蒸汽立管（x=10..12，贯穿 y=1..14）+ 高光法兰 5×2 ×2
    c.rect(10, 1, 12, 14, "brass")
    c.rect(9, 3, 13, 4, "brassHi")
    c.rect(9, 11, 13, 12, "brassHi")


def _thermal_top(c):
    """顶面（大型砖砌烟囱俯视）：砖红大环（r≤6.15）+ dark 烟道口 + 2×2 橙余火点芯；单独一个机构。"""
    _base(c)
    cx = cy = 7.5
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if 3.6 < d <= 6.15:
                c.px(x, y, _BRICK)    # 砖砌囱身大环
            elif 1.1 < d <= 3.6:
                c.px(x, y, "dark")    # 烟道口
            elif d <= 1.1:
                c.px(x, y, ORANGE)    # 2×2 余火点芯（功能色仅此一点）


def _thermal_back(c):
    """背面（暗色双开大检修门）：14×14 双门扇（≈77%）+ 2px 中央门缝 + 4 个 2×2 铰链 + 2 个 2×4 深色拉手。"""
    _service_base(c)
    c.rect(1, 1, 14, 14, "frameLo")        # 两扇门板 14×14
    c.rect(7, 1, 8, 14, "edge")            # 2px 中央门缝
    for (x, y) in ((1, 3), (13, 3), (1, 10), (13, 10)):
        c.rect(x, y, x + 1, y + 1, "bodyLo")   # 4 个 2×2 铰链
    c.rect(5, 6, 6, 9, "dark")             # 左拉手 2×4
    c.rect(9, 6, 10, 9, "dark")            # 右拉手 2×4


def _thermal_bottom(c):
    """底面（暗色灰坑炉排）：edge 暗底 + dark 灰坑 12×12 + 2px frameLo 炉排网格（两竖两横）；3 色。"""
    _dark_base(c)
    c.rect(2, 2, 13, 13, "dark")
    for x0 in (5, 9):
        c.rect(x0, 2, x0 + 1, 13, "frameLo")
    for y0 in (5, 9):
        c.rect(2, y0, 13, y0 + 1, "frameLo")


# ══════════════════════════════════════════════════════════════════════════
# 3. fuel_cell_plant 燃料电池发电机组
#    front  R1：电堆窗（双极板叠层 + 蓝水路 + 青水珠）+ 电压表 + H₂/O₂ 进气面板
#    side   纵向双路气管：左 GREEN H₂ 竖管 / 右 BLUE O₂ 竖管（各 3px，贯穿上下）+ 黄铜法兰 ×4
#    top    大型黄铜排汽/水冷帽（黄铜圆帽 + 两条 8×2 dark 排汽槽 + 2×2 CYAN 水芯点）
#    back   暗色竖向大百叶（bodyLo 竖叶 / dark 竖槽，14×12≈66%）+ 底部排液管座
#    bottom 暗色 H 形承重底架（dark 暗底 + 两条纵向 edge 枕梁 + 中横梁 + 四角 frameLo 地脚，3 色）
# ══════════════════════════════════════════════════════════════════════════
def _fuel_front(c):
    """正面（唯一视窗+仪表面）：电堆观察窗 + 6×6 电压表（绿针）+ H₂/O₂ 进气口面板。"""
    _base(c)
    # 电堆窗：黄铜框 1..8 × 1..13，dark 内腔 2..7 × 2..12
    c.frame(1, 1, 8, 13, "brass")
    c.rect(2, 2, 7, 12, "dark")
    # 双极板叠层（2px 黄铜 ×3：y=2..3 / 6..7 / 10..11）
    for y0 in (2, 6, 10):
        c.rect(2, y0, 7, y0 + 1, "brass")
    # 两道水路（BLUE，2px 高），各嵌一颗 2×2 CYAN 水珠（错位排列）
    c.rect(2, 4, 7, 5, BLUE)
    c.rect(4, 4, 5, 5, CYAN)
    c.rect(2, 8, 7, 9, BLUE)
    c.rect(3, 8, 4, 9, CYAN)
    # 右上电压表（绿针）；右下 H₂/O₂ 进气口面板（上绿 4×2 / 中 dark 隔带 / 下蓝 4×2）
    _gauge(c, 11.5, 4.5, 3.0, 42, rim="brass", face="dark", needle=GREEN)
    c.frame(9, 8, 14, 14, "brass")
    c.rect(10, 9, 13, 13, "dark")
    c.rect(10, 9, 13, 10, GREEN)
    c.rect(10, 12, 13, 13, BLUE)


def _fuel_side(c):
    """侧面（纵向双路气管）：左 3px GREEN H₂ 竖管 / 右 3px BLUE O₂ 竖管，贯穿 y=1..14 + 4 道 5×2 黄铜法兰。"""
    _base(c)
    c.rect(3, 1, 5, 14, GREEN)      # 左：H₂ 竖管 3px
    c.rect(10, 1, 12, 14, BLUE)     # 右：O₂ 竖管 3px
    for x0 in (2, 9):
        c.rect(x0, 3, x0 + 4, 4, "brass")    # 上黄铜法兰 5×2
        c.rect(x0, 10, x0 + 4, 11, "brass")  # 下黄铜法兰 5×2


def _fuel_top(c):
    """顶面（大型黄铜排汽/水冷帽）：黄铜圆帽 r≤6.15 + 两条 8×2 dark 排汽槽 + 2×2 CYAN 水芯点 + 四角螺栓。"""
    _base(c)
    cx = cy = 7.5
    for y in range(16):
        for x in range(16):
            if math.hypot(x - cx, y - cy) <= 6.15:
                c.px(x, y, "brass")
    c.rect(4, 4, 11, 5, "dark")      # 上排汽槽 8×2
    c.rect(4, 9, 11, 10, "dark")     # 下排汽槽 8×2
    c.rect(7, 7, 8, 8, CYAN)         # 2×2 水芯点
    _bolts(c, "brass")


def _fuel_back(c):
    """背面（暗色竖向大百叶 + 底部排液接口）：14×12 百叶框（≈66%）+ 3 条 2px bodyLo 竖叶 / dark 竖槽 + 底边管座。"""
    _service_base(c)
    c.frame(1, 1, 14, 12, "frameLo")     # 百叶框 14×12
    c.rect(2, 2, 13, 11, "dark")         # 暗槽底
    for x0 in (2, 6, 10):                # 3 条 2px bodyLo 竖叶
        c.rect(x0, 2, x0 + 1, 11, "bodyLo")
    # 底部排液接口：2×2 dark 管口 + 两侧 2×2 frameLo 管箍（均在机身底带上）
    c.rect(5, 13, 6, 14, "frameLo")
    c.rect(7, 13, 8, 14, "dark")
    c.rect(9, 13, 10, 14, "frameLo")


def _fuel_bottom(c):
    """底面（暗色 H 形承重底架，task-15 返修）：dark 暗底 + 两条纵向 edge 钢枕梁（x=3..4 / 11..12，y=2..13）
    + 中部 edge 横梁（y=7..8，x=3..12）+ 四角 2×2 frameLo 地脚垫；仅 3 色，无同心环、无发光/窗/表。"""
    c.fill("dark")                        # 最暗机型底板（不描边）
    # 两条纵向钢枕梁（2px 宽，贯穿 y=2..13）
    c.rect(3, 2, 4, 13, "edge")
    c.rect(11, 2, 12, 13, "edge")
    # 中部横梁（2px 高，连接两纵梁）
    c.rect(3, 7, 12, 8, "edge")
    # 四角 2×2 地脚垫
    for (x, y) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(x, y, x + 1, y + 1, "frameLo")


# ══════════════════════════════════════════════════════════════════════════
# 4. solar_pv_plant 太阳能光伏电站
#    front  R1：光伏曲线屏（金太阳 + 2px 绿出力阶梯曲线）+ 辐照表 + 出力条
#    side   纵向散热鳍列（dark 槽 + 2 条 2px 镀银竖鳍）+ 纵向 RED 直流电缆 + 黄铜线卡
#    top    大型俯视光伏阵列（黄铜框 + 10×10 蓝电池片 + 2px 镀银栅线 → 2×3 共 6 片）
#    back   暗色横向大百叶（bodyLo 横叶 / dark 横槽，14×12≈66%）
#    bottom 暗色承重底梁 + 地脚（两道 3px 横梁 + 4 个 2px 滑槽 + 四角地脚，4 色）
# ══════════════════════════════════════════════════════════════════════════
def _solar_front(c):
    """正面（唯一视窗+仪表面）：光伏曲线屏 + 6×6 辐照表（琥珀针）+ 3/4 绿出力条。"""
    _base(c)
    # 曲线屏：黄铜框 1..14 × 1..7，炭黑屏 2..13 × 2..6
    c.frame(1, 1, 14, 7, "brass")
    c.rect(2, 2, 13, 6, "dark")
    # 屏内左上：金色太阳 3×3
    c.rect(3, 2, 5, 4, GOLD)
    # 屏内：绿色出力曲线（每列 2px 厚，阶梯上升；x=6..13）
    for x, yt in ((6, 5), (7, 5), (8, 4), (9, 4), (10, 3), (11, 3), (12, 2), (13, 2)):
        c.rect(x, yt, x, yt + 1, GREEN)
    # 左下：辐照表（琥珀针）；右下：出力条（3/4 绿条）
    _gauge(c, 4.5, 11.5, 3.0, 58, rim="brass", face="dark", needle=AMBER)
    c.frame(9, 9, 14, 13, "brass")
    c.rect(10, 10, 13, 12, "dark")
    c.rect(10, 10, 12, 12, GREEN)


def _solar_side(c):
    """侧面（纵向散热鳍 + 纵向电缆）：左侧 dark 鳍槽内 2 条 2px 镀银竖鳍（x=2..3 / 5..6，贯穿上下）+ 右侧 2px RED 竖缆 + 2 道 4×2 黄铜线卡。"""
    _base(c)
    c.rect(2, 1, 6, 14, "dark")           # 散热鳍暗槽 5×14
    c.rect(2, 1, 3, 14, _AG)              # 竖鳍 1：2px 宽，贯穿 y=1..14
    c.rect(5, 1, 6, 14, _AG)              # 竖鳍 2：2px 宽，贯穿 y=1..14
    # 右侧纵向红色直流电缆（2px，贯穿 y=1..14）+ 两道黄铜线卡 4×2
    c.rect(10, 1, 11, 14, RED)
    c.rect(9, 4, 12, 5, "brass")
    c.rect(9, 10, 12, 11, "brass")


def _solar_top(c):
    """顶面（大型俯视光伏阵列）：12×12 黄铜边框 + 10×10 蓝电池板 + 2px 镀银栅线（中竖 + 两横）→ 2 列 × 3 行共 6 片。"""
    _base(c)
    c.frame(2, 2, 13, 13, "brass")        # 黄铜边框 12×12（四边各留 1px body）
    c.rect(3, 3, 12, 12, _PV)             # 10×10 电池板底
    c.rect(7, 3, 8, 12, _AG)              # 中竖 2px 栅线
    c.rect(3, 5, 12, 6, _AG)              # 横栅线 2px
    c.rect(3, 9, 12, 10, _AG)             # 横栅线 2px


def _solar_back(c):
    """背面（暗色横向大百叶散热栅）：14×12 百叶框（≈66%）+ 3 条 2px bodyLo 横叶 / dark 横槽；上下留 bodyLo 机身带。"""
    _service_base(c)
    c.frame(1, 2, 14, 13, "frameLo")      # 百叶框 14×12
    c.rect(2, 3, 13, 12, "dark")          # 暗槽底
    for y0 in (3, 7, 11):                 # 3 条 2px bodyLo 横叶
        c.rect(2, y0, 13, y0 + 1, "bodyLo")


def _solar_bottom(c):
    """底面（暗色承重底梁 + 地脚）：edge 暗底 + 两道 3px frameLo 横向底梁 + 4 个 2px dark 滑槽 + 四角 2×2 bodyLo 地脚；4 色。"""
    _dark_base(c)
    for y0 in (4, 9):
        c.rect(2, y0, 13, y0 + 2, "frameLo")
        c.rect(4, y0, 5, y0 + 1, "dark")
        c.rect(10, y0, 11, y0 + 1, "dark")
    for (x, y) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(x, y, x + 1, y + 1, "bodyLo")


# ══════════════════════════════════════════════════════════════════════════
DESIGNS = {
    "spatial_compressor": {
        "desc": "空间压缩工厂中控台：折叠局部空间，把物资压入压缩奇点。",
        "front": _spatial_front,
        "side": _spatial_side,
        "top": _spatial_top,
        "back": _spatial_back,
        "bottom": _spatial_bottom,
    },
    "thermal_power_unit": {
        "desc": "火力发电机组中控台：燃煤锅炉产生蒸汽驱动汽轮发电机组发电。",
        "front": _thermal_front,
        "side": _thermal_side,
        "top": _thermal_top,
        "back": _thermal_back,
        "bottom": _thermal_bottom,
    },
    "fuel_cell_plant": {
        "desc": "燃料电池发电机组中控台：氢氧燃料电池电堆把化学能直接转为电能和水。",
        "front": _fuel_front,
        "side": _fuel_side,
        "top": _fuel_top,
        "back": _fuel_back,
        "bottom": _fuel_bottom,
    },
    "solar_pv_plant": {
        "desc": "太阳能光伏电站中控台：光伏阵列把太阳光转为直流电，经逆变器并网。",
        "front": _solar_front,
        "side": _solar_side,
        "top": _solar_top,
        "back": _solar_back,
        "bottom": _solar_bottom,
    },
}
