# -*- coding: utf-8 -*-
"""池终端 R2 风格 clean-only 贴图设计（2026-12-30，预览阶段）。

机器（完整方块 id，不在 46 台 machine_console_* 内）
----------------------------------------------------
* chemistry_pool_terminal   —— 化学反应池终端（主体色 #8fa58c 鼠尾草绿搪瓷）
* electrolysis_pool_terminal —— 电解池终端（主体色 #7d92a8 钢蓝搪瓷）

两台终端当前共用 v4_console_* 通用五面贴图；本文件从零为两台各自绘制
16×16 clean 五面，沿用 R2「强化五面区分度」的五面语法：

* front  = 唯一操作面：唯一的主功能视窗 + 仪表；黄铜亮框；功能色最多、对比最强。
    - 化学池：搅拌反应釜视窗（青绿反应液 + 黄铜搅拌轴/桨 + 琥珀加料珠）+ 温度表 +
      两根竖液位管（反应液青绿 / 产物琥珀）。
    - 电解池：电解槽视窗（青蓝电解液 + 深青沉液 + 气泡 + 两根黄铜电极板）+
      电流表 + H₂ 气体流量条 + 黄铜/炭黑高压警示带。
* side   = 服务通道面：只做贯穿上下的纵向管路 / 母排 / 盘管，无表无窗，大面积露机壳。
    - 化学池：两列 3px 黄铜立管 + 两道横盘管（冷却/加热盘管）+ 1 个深色卡箍。
    - 电解池：两根 2px 黄铜母排 + 中央 4px 立式电解液视管（青蓝液柱）。
* top    = 屋顶机构面：一个大尺度俯视机构，无表无窗，功能色仅 2×2 小点缀。
    - 化学池：居中大圆搅拌电机罩（黄铜环 + 炭黑罩体 + 黄铜十字搅拌轴/安装肋）+ 2×2 青绿轴芯。
    - 电解池：上下两条通长黄铜母排 + 3 组 2×8 深色电极板 + 中央 2×2 青蓝电解液视芯。
* back   = 检修散热面：占画面 ≥60%，低对比暗色，无表无窗无发光，0 功能字面色。
    - 化学池：整格大百叶散热栅（黄铜灰框 + 炭黑暗腔 + 4 组 2px 暗色百叶片）。
    - 电解池：整扇大检修门（门框 + 暗色门板 + 顶部铭牌条 + 两块铰链 + 竖向拉手）。
* bottom = 承重底座面：最暗最简，3 色大块平涂，0 功能字面色。
    - 化学池：暗底 + 上下两道暗色通长底梁 + 中央机壳暗色承重鞍座/深色排液槽 + 四角地脚。
    - 电解池：暗底 + 左右两条暗色承重滑轨 + 中央机壳暗色鞍座/深色排液口 + 四角地脚。

口径
----
* 本轮只交付 / 校验 / 预览 clean（neutral / steel 不出图、不出文件、不上预览）；
  设计仍按 console_term_lib 的 Canvas + palette token / 语义字面色写成，
  函数签名与 R2 一致：DESIGNS = {mid: {desc, front, side, top, back, bottom}}，
  只依赖 console_term_lib，可直接并入 工具/console_designs/。
* 机壳底色不写死：外部 LIB.set_machine_body(mid, BODY_HEX[mid]) +
  LIB.render_face(design, face, "clean", mid=mid) 派生 clean 机壳系。
* 每面 3–7 色、4 邻孤立像素 0、max channel ≤238；无随机噪点 / 抖动 / 做旧。
"""
import math

from console_term_lib import *

# ── 本文件功能字面色（均 ≤238；与两台 clean 派生 palette 色不重合）──────────
TEAL = "#45b8a4"          # 化学池反应液（青绿）
TEAL_D = "#2a7f74"        # 化学池深液 / 漩涡
# 电解池沿用库常量：CYAN / CYAN_D（电解液 / 沉液与气泡）、AMBER（指针 / 警示带）

# 两台终端主体色（clean 适于搪瓷浅灰；46 台 BODY_COLORS 无这两个 key，故显式选色）
BODY_HEX = {
    "chemistry_pool_terminal": "#8fa58c",   # 鼠尾草绿搪瓷（池体青绿反应液 + 石墨/暖瓷体系）
    "electrolysis_pool_terminal": "#7d92a8",  # 钢蓝搪瓷（电解液青蓝 + 电极/整流器冷调）
}


# ══════════════════════════════════════════════════════════════════════════
# 绘图小工具（只用 console_term_lib 的 Canvas 原语与 math，不复用旧细节元件）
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
    """2px 粗指针：从 (cx,cy)（像素中心坐标，如 11.5,4.5）指向 angle（0=上，顺时针）。"""
    rad = math.radians(angle)
    steps = max(2, int(length * 3) + 1)
    for i in range(steps + 1):
        t = length * i / steps
        x = int(math.floor(cx + math.sin(rad) * t))
        y = int(math.floor(cy - math.cos(rad) * t))
        c.rect(x, y, x + 1, y + 1, col)


# ══════════════════════════════════════════════════════════════════════════
# 1. chemistry_pool_terminal —— 化学反应池终端
#    主体色 #8fa58c（鼠尾草绿搪瓷）；功能色 TEAL / TEAL_D / AMBER
# ══════════════════════════════════════════════════════════════════════════
def _chem_front(c):
    """化学池正面：左侧搅拌反应釜观察窗（青绿液 + 黄铜搅拌轴/桨 + 琥珀加料珠），右上温度表，右下两根液位管。"""
    c.flat()
    # 主功能视窗：8×11 黄铜框 + 炭黑腔（内区 x2..7, y2..10）
    c.box(1, 1, 8, 11, "dark", "brass")
    # 反应液：亮青绿 3 行 + 深青绿 3 行液底
    c.rect(2, 5, 7, 7, TEAL)
    c.rect(2, 8, 7, 10, TEAL_D)
    # 漩涡/回流：2px 深色块（右侧上浮回流 2×1，左侧并入液底）
    c.rect(6, 5, 7, 5, TEAL_D)
    c.rect(2, 7, 3, 7, TEAL_D)
    # 黄铜搅拌轴（2×4）+ 横桨（6×1），贯穿液面
    c.rect(4, 2, 5, 5, "brass")
    c.rect(2, 6, 7, 6, "brass")
    # 琥珀加料珠 2×2（加料口下落到釜内）
    c.rect(6, 3, 7, 4, AMBER)
    # 右上：温度表（圆盘 r2.95：黄铜圈 + 炭黑表底 + 2×3 琥珀竖直指针）
    _rings(c, 11.5, 4.5, 2.95, "brass", 1.75, "dark")
    _needle2(c, 11.5, 4.5, 0, 1.2, AMBER)
    # 右下：两根竖液位管（3×8 黄铜框 + 炭黑管腔；反应液 50% / 产物 33%，顶框贴住表盘底沿）
    c.box(9, 7, 11, 14, "dark", "brass")
    c.rect(10, 11, 10, 13, TEAL)
    c.box(12, 7, 14, 14, "dark", "brass")
    c.rect(13, 12, 13, 13, AMBER)


def _chem_side(c):
    """化学池侧面：两列 3px 黄铜立管 + 两道 3px 横盘管（冷却/加热盘管）+ 1 个 5×2 深色卡箍。"""
    c.flat()
    c.pipe_v(3, 1, 14, "brass")           # 左立管 x3..5（高/中/暗三列）
    c.pipe_v(10, 1, 14, "brass")          # 右立管 x10..12
    c.pipe_h(3, 6, 9, "brass")            # 上横盘管 y3..5（只跨两立管之间的空隙）
    c.pipe_h(9, 6, 9, "brass")            # 下横盘管 y9..11
    c.rect(2, 7, 6, 8, "dark")            # 唯一小接头：左立管深色卡箍 5×2


def _chem_top(c):
    """化学池顶面：居中大圆搅拌电机罩（黄铜环 + 炭黑罩体 + 黄铜十字搅拌轴/安装肋）+ 2×2 青绿轴芯。"""
    c.flat()
    _rings(c, 7.5, 7.5, 5.7, "brass", 4.3, "dark")
    c.rect(7, 3, 8, 12, "brass")          # 竖向 2px 搅拌轴/安装肋
    c.rect(3, 7, 12, 8, "brass")          # 横向 2px 搅拌桨
    c.rect(7, 7, 8, 8, TEAL)              # 2×2 轴芯/液芯（唯一功能色点缀 4px）


def _chem_back(c):
    """化学池背面：整格大百叶散热栅（14×14 黄铜灰框 + 炭黑暗腔 + 4 组 2px 暗色百叶片；3 色）。"""
    c.flat()
    c.rect(1, 1, 14, 14, "frameLo")       # 外框
    c.rect(2, 2, 13, 13, "dark")          # 暗腔
    for y0 in (2, 5, 8, 11):
        c.rect(2, y0, 13, y0 + 1, "edge")  # 百叶片 2px 高（暗色，低对比）


def _chem_bottom(c):
    """化学池底面：暗底 + 上下两道通长暗色底梁 + 中央机壳暗色承重鞍座/深色排液槽 + 四角地脚（3 色）。"""
    c.flat()
    c.fill("edge")
    c.rect(1, 4, 14, 5, "dark")           # 上底梁 14×2
    c.rect(1, 10, 14, 11, "dark")         # 下底梁 14×2
    c.rect(4, 6, 11, 9, "bodyLo")         # 中央承重鞍座 8×4
    c.rect(6, 7, 9, 8, "dark")            # 中央排液/定位槽 4×2
    for (fx, fy) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(fx, fy, fx + 1, fy + 1, "dark")   # 四角 2×2 地脚


# ══════════════════════════════════════════════════════════════════════════
# 2. electrolysis_pool_terminal —— 电解池终端
#    主体色 #7d92a8（钢蓝搪瓷）；功能色 CYAN / CYAN_D / AMBER
# ══════════════════════════════════════════════════════════════════════════
def _elec_front(c):
    """电解池正面：左侧电解槽观察窗（青蓝电解液 + 深青沉液/气泡 + 两根黄铜电极板），右上电流表，右下 H₂ 流量条 + 高压警示带。"""
    c.flat()
    # 主功能视窗：9×12 黄铜框 + 炭黑腔（内区 x2..8, y2..11）
    c.box(1, 1, 9, 12, "dark", "brass")
    # 电解液：亮青蓝 4 行 + 深青沉液 2 行
    c.rect(2, 6, 8, 9, CYAN)
    c.rect(2, 10, 8, 11, CYAN_D)
    # 两根 2px 宽黄铜电极板（从槽顶插入液面下）
    c.rect(3, 2, 4, 7, "brass")
    c.rect(6, 2, 7, 7, "brass")
    # 电解气泡：右下 2×2 + 左下 1×2（液内）+ 右上 1×2（液面上方气相，深青，均 ≥2px 连通）
    c.rect(7, 8, 8, 9, CYAN_D)
    c.rect(2, 8, 2, 9, CYAN_D)
    c.rect(8, 4, 8, 5, CYAN_D)
    # 右上：电流表（圆盘 r2.95：黄铜圈 + 炭黑表底 + 2×3 琥珀竖直指针）
    _rings(c, 12.0, 4.5, 2.95, "brass", 1.25, "dark")
    _needle2(c, 12.0, 4.5, 0, 1.5, AMBER)
    # 右下：H₂ 气体流量条（黄铜框 5×5，内区 3×3：青蓝 2×3 填充 = 2/3，顶框贴住表盘底沿）
    c.box(10, 7, 14, 11, "dark", "brass")
    c.rect(11, 8, 12, 10, CYAN)
    # 底部：高压警示横条（琥珀 / 炭黑 / 琥珀 三行，5×3）
    c.hline(10, 14, 12, AMBER)
    c.hline(10, 14, 13, "dark")
    c.hline(10, 14, 14, AMBER)


def _elec_side(c):
    """电解池侧面：两根 2px 宽纵向黄铜母排 + 中央 4px 立式电解液视管（黄铜框 + 炭黑管腔 + 青蓝液柱/深青沉液）。"""
    c.flat()
    c.rect(2, 1, 3, 14, "brass")          # 左母排 2×14
    c.rect(12, 1, 13, 14, "brass")        # 右母排 2×14
    c.box(6, 1, 9, 14, "dark", "brass")   # 中央立式电解液视管 4×14
    c.rect(7, 6, 8, 11, CYAN)             # 青蓝电解液 2×6
    c.rect(7, 12, 8, 13, CYAN_D)          # 深青沉液 2×2


def _elec_top(c):
    """电解池顶面：上下两条 14×2 黄铜母排 + 3 组 2×8 炭黑电极板 + 中央 2×2 青蓝电解液视芯。"""
    c.flat()
    c.rect(1, 2, 14, 3, "brass")          # 上母排 14×2
    c.rect(1, 12, 14, 13, "brass")        # 下母排 14×2
    for x0 in (2, 6, 10):
        c.rect(x0, 4, x0 + 1, 11, "dark")  # 3 组 2×8 电极板
    c.rect(8, 7, 9, 8, CYAN)              # 2×2 电解液视芯（唯一功能色点缀 4px）


def _elec_back(c):
    """电解池背面：整扇大检修门（14×14 门框 + 12×12 暗门板 + 顶部 12×2 铭牌条 + 上下铰链 + 竖向拉手；4 色）。"""
    c.flat()
    c.rect(1, 1, 14, 14, "frameLo")       # 门框
    c.rect(2, 2, 13, 13, "edge")          # 暗门板
    c.rect(2, 2, 13, 3, "bodyLo")         # 顶部铭牌条 12×2
    c.rect(2, 5, 3, 7, "dark")            # 上铰链 2×3
    c.rect(2, 9, 3, 11, "dark")           # 下铰链 2×3
    c.rect(10, 5, 11, 10, "dark")         # 竖向拉手 2×6


def _elec_bottom(c):
    """电解池底面：暗底 + 左右两条暗色承重滑轨 + 中央机壳暗色鞍座/深色排液口 + 四角地脚（3 色）。"""
    c.flat()
    c.fill("edge")
    c.rect(2, 2, 4, 13, "dark")           # 左承重滑轨 3×12
    c.rect(11, 2, 13, 13, "dark")         # 右承重滑轨 3×12
    c.rect(5, 6, 10, 9, "bodyLo")         # 中央承重鞍座 6×4
    c.rect(7, 7, 8, 8, "dark")            # 中央排液口 2×2
    for (fx, fy) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.rect(fx, fy, fx + 1, fy + 1, "dark")   # 四角 2×2 地脚


# ══════════════════════════════════════════════════════════════════════════
# 导出（API 与 R2 各分组 designs.py 保持一致）
# ══════════════════════════════════════════════════════════════════════════
DESIGNS = {
    "chemistry_pool_terminal": {
        "desc": "化学反应池终端（front 搅拌反应釜窗 + 温度表 + 双液位管；side 双立管横盘管；top 圆搅拌电机罩；back 大百叶；bottom 双底梁鞍座）",
        "front": _chem_front,
        "side": _chem_side,
        "top": _chem_top,
        "back": _chem_back,
        "bottom": _chem_bottom,
    },
    "electrolysis_pool_terminal": {
        "desc": "电解池终端（front 电解槽窗 + 电流表 + H₂ 流量条 + 高压警示带；side 双母排 + 电解液视管；top 母排电极阵；back 大检修门；bottom 双滑轨鞍座）",
        "front": _elec_front,
        "side": _elec_side,
        "top": _elec_top,
        "back": _elec_back,
        "bottom": _elec_bottom,
    },
}
