# -*- coding: utf-8 -*-
"""A2 组 · 5 台工艺前道中控台终端贴图 R2（2026-12-30，clean-only 五面区分度重画）。

机器：furnace_station / spin_coater / develop_station / etch_station / strip_station

R2 五面语法（每台都必须遵守）
-----------------------------
* front  = 唯一操作面：保留 R1 的「主功能视窗 + 仪表/读数条」组合，黄铜亮框，
           功能色最多、对比最强（正面的功能窗/表盘不在其余四面复现）。
* side   = 服务通道面：只用纵向贯穿上下的管线/钢瓶/料筒（暗壁 + 功能色芯或黄铜管），
           大面积露出机壳底色；无表盘、无屏幕、无观察窗；至多 1 个小接头。
* top    = 屋顶机构面：居中或对称的单个大尺度俯视机构（烟囱/转盘/搅拌槽/集管/排气罩），
           无表盘、无屏幕、无观察窗；最多 5 色，功能色只作 2×2~4×4 小点缀。
* back   = 检修散热面：整面低对比暗色百叶/检修门/整片散热鳍/钢格栅（占画面 ≥60%），
           仅用 edge/frameLo/bodyLo/dark 四色，无表盘、无屏幕、无发光、无功能色。
* bottom = 承重底座面：整体最暗、近似剪影，仅用 edge/bodyLo/dark 三色，
           大块平涂底梁/托盘/格栅/地脚；无表盘、无发光、无功能色。

口径
----
* 本轮只交付/校验/预览 clean（neutral/steel 不产出、不出图、不展示）；
  设计仍完全由 console_term_lib 的 Canvas + palette token / 语义字面色写成，
  函数签名与 R1 相同：DESIGNS = {mid: {desc, front, side, top, back, bottom}}，
  便于以后直接并入 工具/console_designs/。
* 机壳底色不写死：外部 LIB.set_machine_body(mid, BODY.BODY_COLORS[mid][0]) +
  LIB.render_face(design, face, "clean", mid=mid) 派生。
* 每面 3–7 色、4 邻孤立像素 0、max channel ≤238；无随机噪点/抖动/做旧。
"""
import math

from console_term_lib import *

# ── 本组功能字面色（均 ≤238；与 clean 派生 palette 色不重合）─────────────────
VIO_D = "#6a4fb0"        # 光刻胶深紫
PLASMA_D = "#6a4fb0"     # 氯气等离子外缘暗紫


# ══════════════════════════════════════════════════════════════════════════
# 绘图小工具（仅底层 px/rect / math，不依赖 console_term_lib 的旧细节元件）
# ══════════════════════════════════════════════════════════════════════════
def _rings(c, cx, cy, r_out, col_out, r_in, col_in):
    """同心圆环：d<=r_out 外圈 col_out，d<=r_in 内区 col_in。"""
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if d <= r_out:
                if d > r_in:
                    c.px(x, y, col_out)
                else:
                    c.px(x, y, col_in)


def _needle2(c, cx, cy, angle, length, col):
    """2px 粗指针：从 (cx,cy)（像素角点坐标，如 4.5,5.5）指向 angle（0=上，顺时针）。"""
    rad = math.radians(angle)
    steps = max(2, int(length * 3) + 1)
    for i in range(steps + 1):
        t = length * i / steps
        x = int(math.floor(cx + math.sin(rad) * t))
        y = int(math.floor(cy - math.cos(rad) * t))
        c.rect(x, y, x + 1, y + 1, col)


# ══════════════════════════════════════════════════════════════════════════
# 1. furnace_station —— 石英管高温扩散 / 氧化 / 退火炉
#    主体色 #a49c84（暖瓷搪瓷）；功能色：炽橙 ORANGE / 暗橙 ORANGE_D / 琥珀 AMBER
# ══════════════════════════════════════════════════════════════════════════
def _furnace_front(c):
    """R1 正面保留（唯一操作面）：大炉温表 + 升温条 + 竖直炉膛观察窗（炽热石英管 + 3 层料舟）。"""
    c.flat()
    # 左：大炉温表（8×8 圆盘；黄铜圈 + 炭黑表底 + 2px 琥珀指针）
    _rings(c, 4.5, 5.5, 4.4, "brass", 3.2, "dark")
    _needle2(c, 4.5, 5.5, 42, 2.5, AMBER)
    # 左下：升温条（黄铜框 + 暗橙→炽橙阶梯填充）
    c.box(1, 11, 8, 14, "dark", "brass")
    c.rect(2, 12, 3, 13, ORANGE_D)
    c.rect(4, 12, 6, 13, ORANGE)
    # 右：炉膛观察窗（黄铜压边 + 炭黑内腔）
    c.box(9, 1, 14, 14, "dark", "brass")
    # 石英管：上下暗橙管口，中间炽橙管身
    c.rect(10, 3, 13, 3, ORANGE_D)
    c.rect(10, 4, 13, 12, ORANGE)
    c.rect(10, 13, 13, 13, ORANGE_D)
    # 料舟：3 片 2×2 黄铜晶圆托，等距浸在辉光管中
    for wy in (5, 8, 11):
        c.rect(11, wy, 12, wy + 1, "brass")


def _furnace_side(c):
    """R2 侧面（纵向管路）：两根贯穿上下的 3px 黄铜立管（左管 1 个 5×2 暗卡箍），大面积留机壳。"""
    c.flat()
    c.pipe_v(3, 1, 14, "brass")           # 左立管 x3..5（高/中/暗三列）
    c.pipe_v(10, 1, 14, "brass")          # 右立管 x10..12
    c.rect(2, 6, 6, 7, "dark")            # 唯一小接头：左管暗卡箍 5×2


def _furnace_top(c):
    """R2 顶面（单个俯视机构）：居中切角方形黄铜烟囱法兰（10×10；炭黑方形烟道 + 2×2 炽橙烟气芯），四角露机壳。"""
    c.flat()
    c.rect(4, 3, 11, 12, "brass")
    c.rect(3, 4, 12, 11, "brass")         # 与上一块合成切角方形法兰 10×10
    c.rect(5, 5, 10, 10, "dark")          # 炭黑方形烟道 6×6
    c.rect(7, 7, 8, 8, ORANGE)            # 2×2 炽橙烟气芯（唯一功能色点缀）


def _furnace_back(c):
    """R2 背面（检修散热面）：整格重型横百叶——暗框 + 3 组（2px 机壳暗色百叶片 / 2px 炭黑暗槽），共 4 色。"""
    c.flat()
    c.frame(1, 1, 14, 14, "frameLo")
    for y0 in (2, 6, 10):
        c.rect(2, y0, 13, y0 + 1, "bodyLo")      # 百叶片 2px 高
        c.rect(2, y0 + 2, 13, y0 + 3, "dark")    # 暗槽 2px 高


def _furnace_bottom(c):
    """R2 底面（暗色承重底座）：近剪影——暗底 + 2 条 14×2 机壳暗色通长底梁 + 中央 10×2 深槽 + 四角 2×2 地脚。"""
    c.flat()
    c.fill("edge")
    c.rect(1, 4, 14, 5, "bodyLo")         # 上底梁 14×2
    c.rect(1, 10, 14, 11, "bodyLo")       # 下底梁 14×2
    c.rect(3, 7, 12, 8, "dark")           # 中央深槽 10×2
    for (fx, fy) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(fx, fy, fx + 1, fy + 1, "dark")   # 四角 2×2 暗地脚


# ══════════════════════════════════════════════════════════════════════════
# 2. spin_coater —— 高速旋涂光刻胶
#    主体色 #928b77（暖灰搪瓷）；功能色：光刻胶紫 VIOLET / 深紫 VIO_D / 琥珀 AMBER
# ══════════════════════════════════════════════════════════════════════════
def _spin_front(c):
    """R1 正面保留（唯一操作面）：旋涂卡盘圆窗（紫晶圆 + 深紫残影条）+ 转速表 + 胶液瓶液位 + 膜厚条。"""
    c.flat()
    # 左：旋涂卡盘观察窗（8×8 圆窗；黄铜圈 + 炭黑腔 + 紫色晶圆片）
    _rings(c, 4.5, 5.5, 4.2, "brass", 2.8, "dark")
    c.rect(3, 4, 6, 7, VIOLET)            # 晶圆/胶膜 4×4
    c.rect(4, 4, 5, 7, VIO_D)             # 2px 宽旋涂残影条
    # 右上：转速表（正方黄铜表框 + 炭黑表底 + 2px 琥珀指针）
    c.box(9, 1, 14, 6, "dark", "brass")
    c.rect(11, 3, 12, 4, AMBER)
    c.rect(12, 2, 13, 3, AMBER)
    # 右下：胶液瓶液位（黄铜盖 + 暗瓶 + 紫色胶液）
    c.rect(10, 8, 13, 9, "brass")         # 瓶盖 4×2
    c.rect(9, 10, 14, 14, "dark")         # 瓶身 6×5
    c.rect(10, 11, 13, 14, VIOLET)        # 胶液 4×4（约 80% 液位）
    # 左下：膜厚条（黄铜框 + 暗底 + 紫色填充 5/7）
    c.box(1, 11, 9, 14, "dark", "brass")
    c.rect(2, 12, 6, 13, VIOLET)


def _spin_side(c):
    """R2 侧面（纵向料筒）：中央一根贯穿上下的立式光刻胶料筒（黄铜上下箍 + 暗壳 + 4px 紫胶 + 2px 深紫液芯）。"""
    c.flat()
    c.rect(5, 1, 10, 2, "brass")          # 上黄铜盖 6×2
    c.rect(5, 3, 10, 13, "dark")          # 暗色料筒外壳 6×11
    c.rect(6, 4, 9, 12, VIOLET)           # 紫胶液 4×9
    c.rect(7, 9, 8, 12, VIO_D)            # 2px 深紫液芯
    c.rect(4, 13, 11, 14, "brass")        # 下黄铜箍 8×2


def _spin_top(c):
    """R2 顶面（单个俯视机构）：居中大旋涂卡盘（实心黄铜圆盘 + 2px 暗十字卡槽分四瓣卡爪 + 4×4 暗轮毂 + 2×2 紫胶点）。"""
    c.flat()
    _rings(c, 7.5, 7.5, 5.8, "brass", 0.0, "brass")   # 实心黄铜卡盘 r=5.8
    c.rect(7, 2, 8, 13, "dark")           # 竖向 2px 卡槽
    c.rect(2, 7, 13, 8, "dark")           # 横向 2px 卡槽（十字分四瓣卡爪）
    c.rect(6, 6, 9, 9, "dark")            # 4×4 暗轮毂
    c.rect(7, 7, 8, 8, VIOLET)            # 2×2 紫胶点（唯一功能色点缀）


def _spin_back(c):
    """R2 背面（检修门）：整面单扇大检修门（暗框 + 机壳暗色门板 + 左侧两块 3×3 暗铰链 + 右侧 4×2 暗拉手），共 4 色。"""
    c.flat()
    c.rect(1, 1, 14, 14, "frameLo")       # 门框
    c.rect(2, 2, 13, 13, "bodyLo")        # 门板 12×12
    c.rect(2, 4, 4, 6, "dark")            # 上铰链 3×3
    c.rect(2, 9, 4, 11, "dark")           # 下铰链 3×3
    c.rect(9, 7, 12, 8, "dark")           # 横向拉手 4×2


def _spin_bottom(c):
    """R2 底面（暗色承重底座）：近剪影——暗底 + 中央 8×8 机壳暗色承重方板 + 4×4 深色轴孔 + 四角 2×2 减震脚。"""
    c.flat()
    c.fill("edge")
    c.rect(4, 4, 11, 11, "bodyLo")        # 中央承重方板 8×8
    c.rect(6, 6, 9, 9, "dark")            # 深色轴孔 4×4
    for (fx, fy) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(fx, fy, fx + 1, fy + 1, "dark")   # 四角 2×2 减震脚


# ══════════════════════════════════════════════════════════════════════════
# 3. develop_station —— 显影液溶解光刻胶
#    主体色 #5a5d53（橄榄灰搪瓷）；功能色：显影绿 GREEN / 深绿 GREEN_D / 晶圆白 WHITE
# ══════════════════════════════════════════════════════════════════════════
def _develop_front(c):
    """R1 正面保留（唯一操作面）：绿色显影槽窗（竖浸晶圆 + 气泡）+ 浓度屏“C” + 时间条。"""
    c.flat()
    # 左：显影槽观察窗（黄铜压边 + 炭黑内腔）
    c.box(1, 1, 9, 10, "dark", "brass")
    # 槽液：亮绿 4 行 + 槽底深绿 1 行
    c.rect(2, 5, 8, 8, GREEN)
    c.rect(2, 9, 8, 9, GREEN_D)
    # 晶圆：2px 宽竖片，上端露出液面
    c.rect(4, 3, 5, 8, WHITE)
    # 气泡：右侧两枚 2×2，隔一行上升
    c.rect(7, 5, 8, 6, WHITE)
    c.rect(7, 8, 8, 9, WHITE)
    # 右上：浓度屏（黄铜框 5×7，炭黑屏，绿色 3×5 字形“C”=浓度）
    c.box(10, 1, 14, 7, "dark", "brass")
    for gy, row in enumerate(("111", "100", "100", "100", "111")):
        for gx, bit in enumerate(row):
            if bit == "1":
                c.px(11 + gx, 2 + gy, GREEN)
    # 右下：时间条（黄铜框 + 暗底 + 绿色填充 2/3）
    c.box(10, 9, 14, 12, "dark", "brass")
    c.rect(11, 10, 12, 11, GREEN)


def _develop_side(c):
    """R2 侧面（纵向管路）：两根贯穿上下的 4px 立式显影液玻璃管（黄铜上下帽 + 暗管壁 + 2px 绿液/深绿沉液）。"""
    c.flat()
    for x0 in (2, 10):
        c.rect(x0, 1, x0 + 3, 2, "brass")        # 上黄铜帽 4×2
        c.rect(x0, 3, x0 + 3, 12, "dark")        # 暗管壁 4×10
        c.rect(x0 + 1, 4, x0 + 2, 10, GREEN)     # 2px 绿液 7 行
        c.rect(x0 + 1, 11, x0 + 2, 12, GREEN_D)  # 2px 深绿沉液
        c.rect(x0, 13, x0 + 3, 14, "brass")      # 下黄铜帽 4×2


def _develop_top(c):
    """R2 顶面（单个俯视机构）：居中大圆搅拌槽（黄铜环 + 暗槽腔 + 2px 黄铜横桨 + 4×4 暗轮毂 + 2×2 绿色视液点）。"""
    c.flat()
    _rings(c, 7.5, 7.5, 5.9, "brass", 4.7, "dark")
    c.rect(4, 7, 11, 8, "brass")          # 黄铜搅拌横桨 8×2（两端与黄铜环留 1px 暗隙）
    c.rect(6, 6, 9, 9, "dark")            # 4×4 暗轮毂
    c.rect(7, 7, 8, 8, GREEN)             # 2×2 绿色视液点（唯一功能色点缀）


def _develop_back(c):
    """R2 背面（整片散热鳍）：竖向散热鳍片组——暗框 + 12 条 2px 暗槽/机壳暗色竖鳍交替，共 4 色。"""
    c.flat()
    c.frame(1, 1, 14, 14, "frameLo")
    for x0 in (2, 6, 10):
        c.rect(x0, 2, x0 + 1, 13, "dark")        # 暗槽 2px 宽
        c.rect(x0 + 2, 2, x0 + 3, 13, "bodyLo")  # 机壳暗色竖鳍 2px 宽


def _develop_bottom(c):
    """R2 底面（暗色排液托盘）：近剪影——暗底 + 12×10 机壳暗色托盘 + 3 条 2×6 深色竖排液槽 + 四角 2×2 地脚。"""
    c.flat()
    c.fill("edge")
    c.rect(2, 3, 13, 12, "bodyLo")        # 承重托盘 12×10
    for sx in (4, 7, 10):
        c.rect(sx, 5, sx + 1, 10, "dark") # 三条竖排液槽（各 2×6）
    for (fx, fy) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(fx, fy, fx + 1, fy + 1, "dark")   # 四角 2×2 地脚


# ══════════════════════════════════════════════════════════════════════════
# 4. etch_station —— 氯气等离子选择性刻蚀
#    主体色 #4f5862（冷钢灰搪瓷）；功能色：等离子紫 PLASMA / 暗紫 PLASMA_D / 氯气 CHLORINE
# ══════════════════════════════════════════════════════════════════════════
def _etch_front(c):
    """R1 正面保留（唯一操作面）：等离子腔窗（电极 + 紫辉光 + 晶圆 + 氯气丝）+ RF 表 + 氯气流量计 + 功率条。"""
    c.flat()
    # 左：等离子腔观察窗（黄铜压边 + 炭黑内腔）
    c.box(1, 1, 9, 9, "dark", "brass")
    c.rect(2, 2, 8, 3, "body")            # 上电极 7×2
    c.rect(2, 7, 8, 8, "body")            # 下电极 7×2
    c.rect(2, 4, 8, 4, PLASMA_D)          # 等离子上缘暗紫
    c.rect(2, 5, 8, 6, PLASMA)            # 等离子辉光 7×2
    c.rect(4, 5, 6, 6, "brass")           # 晶圆 3×2
    c.rect(2, 5, 3, 6, CHLORINE)          # 氯气活性丝（左）2×2
    c.rect(7, 5, 8, 6, CHLORINE)          # 氯气活性丝（右）2×2
    # 右上：RF 功率表（5×6 黄铜框 + 炭黑底 + 紫色 2px 斜指针）
    c.box(10, 1, 14, 6, "dark", "brass")
    c.rect(11, 4, 12, 5, PLASMA)
    c.rect(12, 2, 13, 3, PLASMA)
    # 右下：氯气浮子流量计（上下黄铜帽 + 暗管 + 氯气柱 + 黄铜浮子）
    c.rect(10, 7, 14, 8, "brass")
    c.rect(10, 13, 14, 14, "brass")
    c.rect(11, 9, 13, 12, "dark")
    c.rect(11, 9, 13, 9, CHLORINE)
    c.rect(11, 10, 13, 10, "brass")       # 浮子
    c.rect(11, 11, 13, 12, CHLORINE)
    # 左下：功率条（黄铜框 + 暗底 + 紫色填充 5/7）
    c.box(1, 11, 9, 14, "dark", "brass")
    c.rect(2, 12, 6, 13, PLASMA)


def _etch_side(c):
    """R2 侧面（纵向钢瓶）：中央一根贯穿上下的立式氯气钢瓶（黄铜顶帽/底箍 + 暗瓶身 + 6×2 氯气标识带）。"""
    c.flat()
    c.rect(5, 1, 10, 2, "brass")          # 黄铜顶帽 6×2
    c.rect(4, 3, 11, 12, "dark")          # 暗色瓶身 8×10
    c.rect(5, 7, 10, 8, CHLORINE)         # 氯气黄绿标识带 6×2（唯一功能色）
    c.rect(4, 13, 11, 14, "brass")        # 黄铜底箍 8×2


def _etch_top(c):
    """R2 顶面（单个俯视机构）：居中 H 形黄铜供气集管（左右 3×10 立管 + 3px 横管 + 中央 4×5 暗阀体 + 2×2 氯气视芯）。"""
    c.flat()
    c.rect(2, 3, 4, 12, "brass")          # 左立管 3×10
    c.rect(11, 3, 13, 12, "brass")        # 右立管 3×10
    c.rect(4, 7, 11, 9, "brass")          # 横向总管 8×3（连接左右立管）
    c.rect(6, 6, 9, 10, "dark")           # 中央阀体 4×5
    c.rect(7, 7, 8, 8, CHLORINE)          # 2×2 氯气视芯（唯一功能色点缀）


def _etch_back(c):
    """R2 背面（双开检修门）：整面双扇门——暗框 + 机壳暗色门板 + 中央 2px 门缝 + 四块 2×3 暗铰链 + 4×2 中央暗门闩，共 4 色。"""
    c.flat()
    c.rect(1, 1, 14, 14, "frameLo")       # 门框
    c.rect(2, 2, 13, 13, "bodyLo")        # 双扇门板 12×12
    c.rect(7, 2, 8, 13, "frameLo")        # 中央 2px 门缝
    for (hx, hy) in ((2, 4), (2, 9), (12, 4), (12, 9)):
        c.rect(hx, hy, hx + 1, hy + 2, "dark")   # 四块 2×3 暗铰链
    c.rect(6, 7, 9, 8, "dark")            # 中央门闩 4×2


def _etch_bottom(c):
    """R2 底面（暗色纵向滑架）：近剪影——暗底 + 左右两条 3×12 机壳暗色纵梁 + 两道 6×2 深色横撑。"""
    c.flat()
    c.fill("edge")
    c.rect(2, 2, 4, 13, "bodyLo")         # 左纵梁 3×12
    c.rect(11, 2, 13, 13, "bodyLo")       # 右纵梁 3×12
    c.rect(5, 5, 10, 6, "dark")           # 上横撑 6×2
    c.rect(5, 9, 10, 10, "dark")          # 下横撑 6×2


# ══════════════════════════════════════════════════════════════════════════
# 5. strip_station —— 氧等离子灰化去胶
#    主体色 #98917c（暖灰搪瓷）；功能色：氧等离子橙 ORANGE / 暗橙 ORANGE_D / 氧气蓝 BLUE
# ══════════════════════════════════════════════════════════════════════════
def _strip_front(c):
    """R1 正面保留（唯一操作面）：横向桶式灰化腔窗（橙辉光 + 3 片竖立晶圆）+ O₂ 浮子流量计 + 功率表。"""
    c.flat()
    # 上：横向桶式等离子腔观察窗（14×8）
    c.box(1, 1, 14, 8, "dark", "brass")
    c.rect(2, 3, 13, 6, ORANGE)           # 橙色辉光带
    # 上/下缘暗橙只在晶圆间隙（2px 成组，避开 1px 列孤立）
    for x0 in (5, 9):
        c.rect(x0, 3, x0 + 1, 3, ORANGE_D)
        c.rect(x0, 6, x0 + 1, 6, ORANGE_D)
    # 3 片竖立晶圆（2px 宽 × 4 行高，黄铜色，等距排列）
    for wx in (3, 7, 11):
        c.rect(wx, 3, wx + 1, 6, "brass")
    # 左下：O₂ 浮子流量计（黄铜上下帽 + 暗管 + 黄铜浮子 + 蓝色氧柱）
    c.rect(1, 9, 5, 9, "brass")
    c.rect(1, 14, 5, 14, "brass")
    c.rect(2, 10, 4, 13, "dark")
    c.rect(2, 11, 4, 11, "brass")         # 浮子
    c.rect(2, 12, 4, 13, BLUE)            # 氧气柱
    # 右下：功率表（6×6 黄铜方表框 + 炭黑表底 + 2px 橙色指针）
    c.box(9, 9, 14, 14, "dark", "brass")
    c.rect(11, 11, 12, 12, ORANGE)
    c.rect(12, 10, 13, 11, ORANGE)


def _strip_side(c):
    """R2 侧面（纵向管路）：两根贯穿上下的 3px 立式氧气管（暗管壁 + 1px 连续蓝色氧芯），共 4 色、大面积留机壳。"""
    c.flat()
    for x0 in (3, 10):
        c.rect(x0, 1, x0 + 2, 14, "dark")       # 3px 暗管壁
        c.rect(x0 + 1, 2, x0 + 1, 13, BLUE)     # 1px 连续蓝色氧芯（贯穿上下）


def _strip_top(c):
    """R2 顶面（单个俯视机构）：居中大圆形黄铜排气罩（暗风道 + 四叶 2px 黄铜风车扇叶 + 2×2 炽橙轮毂）。"""
    c.flat()
    _rings(c, 7.5, 7.5, 5.9, "brass", 4.7, "dark")
    c.rect(6, 4, 7, 6, "brass")           # 上叶 2×3
    c.rect(9, 6, 11, 7, "brass")          # 右叶 3×2
    c.rect(8, 9, 9, 11, "brass")          # 下叶 2×3
    c.rect(4, 8, 6, 9, "brass")           # 左叶 3×2
    c.rect(7, 7, 8, 8, ORANGE)            # 2×2 炽橙轮毂（唯一功能色点缀）


def _strip_back(c):
    """R2 背面（整面钢格栅）：暗框 + 12×12 炭黑底 + 2px 机壳暗色井字格条（分 9 个暗色格孔），共 4 色。"""
    c.flat()
    c.frame(1, 1, 14, 14, "frameLo")
    c.rect(2, 2, 13, 13, "dark")
    c.rect(5, 2, 6, 13, "bodyLo")         # 左竖格条 2px
    c.rect(9, 2, 10, 13, "bodyLo")        # 右竖格条 2px
    c.rect(2, 5, 13, 6, "bodyLo")         # 上横格条 2px
    c.rect(2, 9, 13, 10, "bodyLo")        # 下横格条 2px


def _strip_bottom(c):
    """R2 底面（暗色圆斗底座）：近剪影——暗底 + 圆环状机壳暗色承重环 + 中央 4×4 以上深色灰斗口 + 四角 2×2 地脚。"""
    c.flat()
    c.fill("edge")
    _rings(c, 7.5, 7.5, 5.4, "bodyLo", 4.0, "dark")
    for (fx, fy) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(fx, fy, fx + 1, fy + 1, "dark")   # 四角 2×2 地脚


# ══════════════════════════════════════════════════════════════════════════
# 导出（API 与 R1 保持一致）
# ══════════════════════════════════════════════════════════════════════════
DESIGNS = {
    "furnace_station": {
        "desc": "石英管高温扩散/氧化/退火炉（front 大炉温表 + 炽热炉膛窗；side 双黄铜立管；top 圆烟囱口；back 重型横百叶；bottom 暗色滑轨底架）",
        "front": _furnace_front,
        "side": _furnace_side,
        "top": _furnace_top,
        "back": _furnace_back,
        "bottom": _furnace_bottom,
    },
    "spin_coater": {
        "desc": "高速旋涂光刻胶（front 旋涂卡盘窗 + 转速表 + 胶液瓶 + 膜厚条；side 立式胶液料筒；top 四瓣旋涂卡盘；back 单扇检修门；bottom 暗色方座底盘）",
        "front": _spin_front,
        "side": _spin_side,
        "top": _spin_top,
        "back": _spin_back,
        "bottom": _spin_bottom,
    },
    "develop_station": {
        "desc": "显影液溶解光刻胶（front 绿色显影槽窗 + 浓度屏 + 时间条；side 双立式显影液玻璃管；top 圆形搅拌槽；back 竖向散热鳍片；bottom 暗色排液托盘）",
        "front": _develop_front,
        "side": _develop_side,
        "top": _develop_top,
        "back": _develop_back,
        "bottom": _develop_bottom,
    },
    "etch_station": {
        "desc": "氯气等离子选择性刻蚀（front 紫色等离子腔窗 + RF 表 + 氯气流量计 + 功率条；side 立式氯气钢瓶；top H 形供气集管；back 双开检修门；bottom 暗色纵向滑架）",
        "front": _etch_front,
        "side": _etch_side,
        "top": _etch_top,
        "back": _etch_back,
        "bottom": _etch_bottom,
    },
    "strip_station": {
        "desc": "氧等离子灰化去胶（front 橙红桶式灰化腔窗 + O₂ 流量计 + 功率表；side 双立式氧气管；top 圆形排气罩风扇；back 整面钢格栅；bottom 暗色圆斗底座）",
        "front": _strip_front,
        "side": _strip_side,
        "top": _strip_top,
        "back": _strip_back,
        "bottom": _strip_bottom,
    },
}
